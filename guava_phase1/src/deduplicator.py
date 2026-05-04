"""
src/deduplicator.py
───────────────────
Removes exact duplicates (MD5) and near-duplicates (pHash) from the image index.

Strategy:
  1. Compute MD5 for every image (parallelised).
     → Among images with the same MD5, keep the one with the largest file size
       (as a proxy for higher quality). All others are discarded.
  2. Compute pHash for the surviving images (parallelised).
     → Build a BK-tree over all hashes.
     → For each cluster of images within Hamming distance ≤ threshold,
       keep the one with the largest file size. Discard the rest.
  3. Log all discarded paths to separate log files.

Note on BK-tree vs brute-force:
  With tens of thousands of images, an O(n²) brute-force comparison is too slow
  on CPU. We use a BK-tree (Burkhard-Keller tree) which prunes branches where
  the Hamming distance to the node already exceeds the threshold, giving
  approximate O(n log n) search. We implement a lightweight BK-tree here rather
  than adding a heavy dependency.
"""

import hashlib
import logging
import os
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import imagehash
from PIL import Image
from tqdm import tqdm

from src.dataset_scanner import ImageRecord

logger = logging.getLogger(__name__)


# ── MD5 hashing ─────────────────────────────────────────────────────────────

def _compute_md5(abs_path: Path) -> Tuple[Path, Optional[str]]:
    """Compute MD5 of a file. Returns (path, hash_str) or (path, None) on error."""
    try:
        h = hashlib.md5()
        with open(abs_path, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                h.update(chunk)
        return abs_path, h.hexdigest()
    except (OSError, IOError) as exc:
        logger.debug(f"MD5 failed for {abs_path}: {exc}")
        return abs_path, None


def remove_exact_duplicates(
    records: List[ImageRecord],
    num_workers: int,
    show_progress: bool,
    log_path: Path,
) -> List[ImageRecord]:
    """
    Remove exact duplicates using MD5.

    Among a group of identical files, keeps the one with the largest
    ``original_size_bytes`` (ties broken by lexicographic path order).

    Parameters
    ----------
    records : list[ImageRecord]
        Full image index.
    num_workers : int
        Number of parallel workers.
    show_progress : bool
        Whether to display tqdm bars.
    log_path : Path
        File to write discarded paths to.

    Returns
    -------
    list[ImageRecord]
        De-duplicated image index.
    """
    logger.info(f"Computing MD5 hashes for {len(records):,} images with {num_workers} workers…")

    path_to_record: Dict[Path, ImageRecord] = {r.abs_path: r for r in records}
    hash_map: Dict[str, Path] = {}         # md5_hex → kept path
    corrupt_paths: List[Path] = []
    discarded: List[Path] = []

    with ProcessPoolExecutor(max_workers=num_workers) as executor:
        futures = {executor.submit(_compute_md5, r.abs_path): r for r in records}
        for future in tqdm(
            as_completed(futures),
            total=len(records),
            desc="  MD5 hashing",
            disable=not show_progress,
        ):
            path, md5 = future.result()
            if md5 is None:
                corrupt_paths.append(path)
                continue

            if md5 in hash_map:
                existing_path = hash_map[md5]
                existing_rec = path_to_record[existing_path]
                new_rec = path_to_record[path]
                # Keep the larger file; if equal size, keep alphabetically first
                if (new_rec.original_size_bytes > existing_rec.original_size_bytes or
                        (new_rec.original_size_bytes == existing_rec.original_size_bytes
                         and str(path) < str(existing_path))):
                    discarded.append(existing_path)
                    hash_map[md5] = path
                else:
                    discarded.append(path)
            else:
                hash_map[md5] = path

    # Write log
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with open(log_path, "w", encoding="utf-8") as f:
        f.write(f"# Exact duplicates discarded: {len(discarded)}\n")
        for p in sorted(discarded):
            f.write(str(p) + "\n")

    kept_paths = set(hash_map.values())
    surviving = [r for r in records if r.abs_path in kept_paths]

    logger.info(
        f"Exact dedup: {len(records):,} → {len(surviving):,} images. "
        f"Removed {len(discarded):,} exact duplicates, "
        f"{len(corrupt_paths):,} unreadable (skipped)."
    )
    return surviving


# ── pHash near-duplicate detection ──────────────────────────────────────────

def _compute_phash(abs_path: Path, hash_size: int) -> Tuple[Path, Optional[str]]:
    """Compute pHash of an image. Returns (path, hash_hex) or (path, None) on error."""
    try:
        img = Image.open(abs_path).convert("RGB")
        h = imagehash.phash(img, hash_size=hash_size)
        return abs_path, str(h)
    except Exception as exc:
        logger.debug(f"pHash failed for {abs_path}: {exc}")
        return abs_path, None


class _BKTree:
    """
    Lightweight BK-tree for Hamming distance queries over hex pHash strings.
    Fully iterative (no recursion) — safe for 40k+ nodes on Windows where
    Python's default recursion limit is 1000.
    """

    def __init__(self):
        # Each node stored as [hash_int, path, {dist: child_index}]
        self._nodes: List = []   # list of [hash_int, path, children_dict]

    @staticmethod
    def _hamming(a: int, b: int) -> int:
        return bin(a ^ b).count("1")

    def add(self, hash_hex: str, path: Path) -> None:
        hash_int = int(hash_hex, 16)
        new_node = [hash_int, path, {}]

        if not self._nodes:
            self._nodes.append(new_node)
            return

        # Iterative insertion
        idx = 0
        while True:
            node = self._nodes[idx]
            d = self._hamming(node[0], hash_int)
            if d in node[2]:
                idx = node[2][d]
            else:
                new_idx = len(self._nodes)
                self._nodes.append(new_node)
                node[2][d] = new_idx
                break

    def query(self, hash_hex: str, threshold: int) -> List[Path]:
        """Return all paths within Hamming distance ≤ threshold. Iterative."""
        if not self._nodes:
            return []

        hash_int = int(hash_hex, 16)
        results: List[Path] = []
        stack = [0]  # start from root index

        while stack:
            idx = stack.pop()
            node = self._nodes[idx]
            node_hash, node_path, children = node
            d = self._hamming(node_hash, hash_int)
            if d <= threshold:
                results.append(node_path)
            for child_dist, child_idx in children.items():
                if abs(child_dist - d) <= threshold:
                    stack.append(child_idx)

        return results


def remove_near_duplicates(
    records: List[ImageRecord],
    hash_size: int,
    hamming_threshold: int,
    num_workers: int,
    show_progress: bool,
    log_path: Path,
) -> List[ImageRecord]:
    """
    Remove near-duplicates using pHash + BK-tree.

    Among a cluster of near-duplicate images, keeps the one with the largest
    ``original_size_bytes``.

    Parameters
    ----------
    records : list[ImageRecord]
        Image index (after exact dedup).
    hash_size : int
        pHash grid size (8 → 64-bit hash).
    hamming_threshold : int
        Images with Hamming distance ≤ this are considered near-duplicates.
    num_workers : int
        Number of parallel workers.
    show_progress : bool
        Whether to display tqdm bars.
    log_path : Path
        File to write discarded paths to.

    Returns
    -------
    list[ImageRecord]
        De-duplicated image index.
    """
    logger.info(f"Computing pHash for {len(records):,} images (hash_size={hash_size})…")

    path_to_record: Dict[Path, ImageRecord] = {r.abs_path: r for r in records}
    path_to_hash: Dict[Path, str] = {}

    with ProcessPoolExecutor(max_workers=num_workers) as executor:
        futures = {
            executor.submit(_compute_phash, r.abs_path, hash_size): r
            for r in records
        }
        for future in tqdm(
            as_completed(futures),
            total=len(records),
            desc="  pHash hashing",
            disable=not show_progress,
        ):
            path, ph = future.result()
            if ph is not None:
                path_to_hash[path] = ph

    logger.info(f"Building BK-tree over {len(path_to_hash):,} hashes…")
    tree = _BKTree()
    for path, ph in path_to_hash.items():
        tree.add(ph, path)

    # Union-Find to cluster near-duplicates
    parent: Dict[Path, Path] = {p: p for p in path_to_hash}

    def find(x: Path) -> Path:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(x: Path, y: Path) -> None:
        parent[find(x)] = find(y)

    logger.info(f"Clustering near-duplicates (threshold={hamming_threshold})…")
    for path, ph in tqdm(
        path_to_hash.items(),
        desc="  Near-dup clustering",
        disable=not show_progress,
    ):
        neighbours = tree.query(ph, hamming_threshold)
        for nb in neighbours:
            if nb != path:
                union(path, nb)

    # For each cluster, keep the image with the largest file size
    clusters: Dict[Path, List[Path]] = defaultdict(list)
    for path in path_to_hash:
        clusters[find(path)].append(path)

    discarded: List[Path] = []
    kept_paths: set = set()

    for cluster_paths in clusters.values():
        if len(cluster_paths) == 1:
            kept_paths.add(cluster_paths[0])
            continue
        # Keep largest; ties broken by lex order
        best = max(
            cluster_paths,
            key=lambda p: (path_to_record[p].original_size_bytes, str(p))
        )
        kept_paths.add(best)
        for p in cluster_paths:
            if p != best:
                discarded.append(p)

    # Also keep records whose pHash failed (they weren't hashed, keep them)
    hashed_paths = set(path_to_hash.keys())
    for r in records:
        if r.abs_path not in hashed_paths:
            kept_paths.add(r.abs_path)

    # Write log
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with open(log_path, "w", encoding="utf-8") as f:
        f.write(f"# Near-duplicates discarded (Hamming ≤ {hamming_threshold}): {len(discarded)}\n")
        for p in sorted(discarded):
            f.write(str(p) + "\n")

    surviving = [r for r in records if r.abs_path in kept_paths]
    logger.info(
        f"Near-dup dedup: {len(records):,} → {len(surviving):,} images. "
        f"Removed {len(discarded):,} near-duplicates."
    )
    return surviving