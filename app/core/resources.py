import sys
from pathlib import Path


def resource_path(relative_path: str) -> Path:
    """Resolve bundled resources in development and PyInstaller builds."""
    base_path = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2]))
    return base_path / relative_path
