"""Configuration via Pydantic settings."""

from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings

from mcpserve_py import __version__


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = {"env_prefix": "MCPSERVE_", "env_file": ".env"}

    data_dir: Path = Path("data")
    db_path: Path = Path("data/mcpserve.db")
    log_level: str = "INFO"
    server_name: str = "mcpserve-py"
    server_version: str = __version__

    def ensure_dirs(self) -> None:
        """Create data directories if they don't exist."""
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
