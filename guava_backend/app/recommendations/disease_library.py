import pandas as pd
from app.config import DISEASE_LIBRARY_PATH
from typing import Dict, Optional

class DiseaseLibrary:
    def __init__(self):
        self.library = {}
        self._load_library()

    def _load_library(self):
        if not DISEASE_LIBRARY_PATH.exists():
            print(f"Warning: {DISEASE_LIBRARY_PATH} not found.")
            return

        try:
            df = pd.read_csv(DISEASE_LIBRARY_PATH)
            # Use disease name as key
            self.library = df.set_index('disease').to_dict('index')
        except Exception as e:
            print(f"Error loading disease library: {e}")

    def get_info(self, disease_name: str) -> Optional[Dict]:
        return self.library.get(disease_name)
    
    # ...existing code...

def get_disease_info(disease_name: str):
    return disease_library_service.get_info(disease_name)

# ...existing code...

disease_library_service = DiseaseLibrary()
