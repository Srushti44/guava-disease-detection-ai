import pandas as pd
from app.config import REGION_VARIETY_PATH

class VarietyLookup:
    def __init__(self):
        self.data = {}
        self._load_data()

    def _load_data(self):
        if not REGION_VARIETY_PATH.exists():
            print(f"Warning: {REGION_VARIETY_PATH} not found.")
            return

        try:
            df = pd.read_csv(REGION_VARIETY_PATH)
            self.data = dict(zip(df['district'].str.lower(), df['variety']))
        except Exception as e:
            print(f"Error loading variety data: {e}")

    def get_variety(self, district: str) -> str:
        if not district:
            return self.data.get("default", "Sardar (Lucknow 49)")
            
        return self.data.get(district.lower(), self.data.get("default", "Sardar (Lucknow 49)"))

variety_service = VarietyLookup()
