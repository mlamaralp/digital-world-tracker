import os
from pydantic import BaseModel, field_validator


class DigitalConfig(BaseModel):
    """
    Pydantic configuration model for DigitalData.
    Validates that the data directory exists or creates it automatically.
    """
    download_dir: str = "data"

    @field_validator("download_dir")
    @classmethod
    def ensure_dir_exists(cls, v: str) -> str:
        os.makedirs(v, exist_ok=True)
        return v
