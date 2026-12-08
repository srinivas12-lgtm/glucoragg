import os
from abc import ABC, abstractmethod
from typing import Optional
import pandas as pd
import numpy as np

class BaseCGMDatasetAdapter(ABC):
    """
    Standard interface for research clinical datasets.
    Standardizes output format to:
    DataFrame with columns: ['timestamp', 'glucose', 'patient_id']
    """
    @abstractmethod
    def load(self, file_path: str) -> pd.DataFrame:
        pass

    @abstractmethod
    def is_available(self, directory_path: str) -> bool:
        pass


class OhioT1DMAdapter(BaseCGMDatasetAdapter):
    """
    Adapter for OhioT1DM Dataset (Ohio University Type 1 Diabetes Dataset).
    Format typically consists of XML/CSV files per subject containing 5-minute CGM values.
    Note: Requires research license agreement. This adapter processes files when present.
    """
    def is_available(self, directory_path: str) -> bool:
        if not os.path.exists(directory_path):
            return False
        files = os.listdir(directory_path)
        return any(f.endswith(".xml") or "ohio" in f.lower() for f in files)

    def load(self, file_path: str) -> pd.DataFrame:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"OhioT1DM dataset file not found at {file_path}. Please place verified licensed XML/CSV files here.")
        
        # Load CSV or XML representation
        if file_path.endswith(".csv"):
            df = pd.read_csv(file_path)
            # standard column mapping
            df = df.rename(columns={"5minute_cgm": "glucose", "time": "timestamp", "cgm": "glucose"})
            df["timestamp"] = pd.to_datetime(df["timestamp"])
            return df[["timestamp", "glucose"]]
        else:
            # Parse XML format
            import xml.etree.ElementTree as ET
            tree = ET.parse(file_path)
            root = tree.getroot()
            records = []
            for pt in root.findall(".//glucose_level/event"):
                records.append({
                    "timestamp": pt.get("ts"),
                    "glucose": float(pt.get("value"))
                })
            df = pd.DataFrame(records)
            df["timestamp"] = pd.to_datetime(df["timestamp"])
            return df


class ShanghaiDMAdapter(BaseCGMDatasetAdapter):
    """
    Adapter for Shanghai Diabetes Dataset.
    Format is typically Excel/CSV records of continuous glucose monitoring traces.
    """
    def is_available(self, directory_path: str) -> bool:
        if not os.path.exists(directory_path):
            return False
        files = os.listdir(directory_path)
        return any(f.endswith(".xlsx") or f.endswith(".csv") and "shanghai" in f.lower() for f in files)

    def load(self, file_path: str) -> pd.DataFrame:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"ShanghaiDM dataset file not found at {file_path}.")
        
        if file_path.endswith(".xlsx"):
            df = pd.read_excel(file_path)
        else:
            df = pd.read_csv(file_path)
        
        # Standardize columns
        df.columns = [c.strip().lower() for c in df.columns]
        glucose_col = [c for c in df.columns if "glucose" in c or "cgm" in c or "bg" in c][0]
        time_col = [c for c in df.columns if "time" in c or "date" in c][0]
        
        df = df.rename(columns={glucose_col: "glucose", time_col: "timestamp"})
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        return df[["timestamp", "glucose"]].sort_values("timestamp")
