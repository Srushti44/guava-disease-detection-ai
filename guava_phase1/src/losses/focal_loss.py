"""
src/losses/focal_loss.py
────────────────────────
Production-grade Focal Loss for multi-class classification.

Theory:
  Standard cross-entropy treats all samples equally. For class-imbalanced
  plant disease datasets, this causes the model to be dominated by easy
  majority-class examples (Healthy, Anthracnose) and underlearn minority
  classes (Algal Spot, Citrus Canker, Spiraling Whitefly).

  Focal Loss (Lin et al., 2017) adds a modulating factor (1 - p_t)^gamma
  that down-weights easy examples and focuses training on hard examples.

  FL(p_t) = -alpha_t * (1 - p_t)^gamma * log(p_t)

  where:
    p_t   = model's estimated probability for the correct class
    gamma = focusing parameter (2.0 is standard; higher = more focus on hard)
    alpha = per-class weight tensor (our class_weights.json values)

  When gamma=0 and alpha=1, Focal Loss reduces to standard cross-entropy.

Implementation notes:
  - We use log_softmax + nll_loss internally for numerical stability.
  - alpha is the class_weights tensor loaded from class_weights.json.
  - This implementation is fully compatible with PyTorch AMP (mixed precision).
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import Optional


class FocalLoss(nn.Module):
    """
    Multi-class Focal Loss with per-class alpha weighting.

    Parameters
    ----------
    alpha : torch.Tensor, shape [num_classes]
        Per-class weight tensor. Load from class_weights.json.
        Pass None to use uniform weights (equivalent to gamma-only focal loss).
    gamma : float
        Focusing parameter. 0 = standard cross-entropy. Default 2.0.
    reduction : str
        'mean' | 'sum' | 'none'. Default 'mean'.
    """

    def __init__(
        self,
        alpha: Optional[torch.Tensor] = None,
        gamma: float = 2.0,
        reduction: str = "mean",
    ):
        super().__init__()
        if alpha is not None:
            # Normalise alpha so it doesn't scale the overall loss magnitude
            self.register_buffer("alpha", alpha / alpha.sum() * len(alpha))
        else:
            self.alpha = None
        self.gamma = gamma
        self.reduction = reduction

    def forward(self, logits: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
        """
        Parameters
        ----------
        logits : torch.Tensor, shape [N, C]
            Raw unnormalised class scores from the model.
        targets : torch.Tensor, shape [N]
            Ground-truth class indices (long).

        Returns
        -------
        torch.Tensor
            Scalar loss value (if reduction='mean' or 'sum').
        """
        # log_softmax for numerical stability
        log_probs = F.log_softmax(logits, dim=1)           # [N, C]
        probs     = torch.exp(log_probs)                    # [N, C]

        # Gather log-prob and prob for the true class
        log_pt = log_probs.gather(1, targets.unsqueeze(1)).squeeze(1)   # [N]
        pt     = probs.gather(1, targets.unsqueeze(1)).squeeze(1)       # [N]

        # Focal modulating factor
        focal_weight = (1.0 - pt) ** self.gamma                         # [N]

        # Per-class alpha weight
        if self.alpha is not None:
            alpha_t = self.alpha.gather(0, targets)                     # [N]
        else:
            alpha_t = torch.ones_like(pt)

        # Focal loss per sample
        loss = -alpha_t * focal_weight * log_pt                         # [N]

        if self.reduction == "mean":
            return loss.mean()
        elif self.reduction == "sum":
            return loss.sum()
        else:
            return loss


def build_focal_loss(
    class_weights: dict,
    label_to_id: dict,
    gamma: float,
    device: torch.device,
) -> FocalLoss:
    """
    Build a FocalLoss instance from class_weights.json data.

    Parameters
    ----------
    class_weights : dict
        {label_str: float} loaded from class_weights.json.
    label_to_id : dict
        {label_str: int} mapping from dataset (alphabetically sorted).
    gamma : float
        Focusing parameter.
    device : torch.device
        Target device.

    Returns
    -------
    FocalLoss
    """
    num_classes = len(label_to_id)
    alpha = torch.ones(num_classes, dtype=torch.float32)
    for label, weight in class_weights.items():
        if label in label_to_id:
            alpha[label_to_id[label]] = float(weight)
        else:
            # Try remapped label
            pass

    return FocalLoss(alpha=alpha.to(device), gamma=gamma, reduction="mean")