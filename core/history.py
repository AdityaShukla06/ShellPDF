"""Recent conversions history tracking and persistence manager."""

from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Final, Optional

from core.constants import AppConstants
from core.logger import get_logger
from core.utils import PathUtils

logger = get_logger(__name__)


@dataclass
class HistoryItem:
    """Represents a single recorded conversion event."""

    id: str
    source_name: str
    source_path: str
    output_path: str
    status: str
    engine_used: str
    execution_time_seconds: float
    file_size_bytes: int
    timestamp: float

    def to_dict(self) -> dict[str, Any]:
        """Serialize item to dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> HistoryItem:
        """Instantiate HistoryItem from dictionary."""
        valid_keys = {f.name for f in cls.__dataclass_fields__.values()}  # type: ignore[attr-defined]
        filtered = {k: v for k, v in data.items() if k in valid_keys}
        return cls(**filtered)


class ConversionHistoryManager:
    """Manages persistent history log of recent conversions."""

    MAX_HISTORY_ITEMS: Final[int] = 50

    def __init__(self, history_path: Optional[Path] = None) -> None:
        self.history_path: Path = (
            history_path or (AppConstants.USER_APPDATA_DIR / "history.json")
        )
        self._history: list[HistoryItem] = []

    @property
    def history(self) -> list[HistoryItem]:
        """Get copy of all recorded history items."""
        return list(self._history)

    def load(self) -> list[HistoryItem]:
        """Load history from JSON file."""
        if self.history_path.exists():
            try:
                with open(self.history_path, "r", encoding="utf-8") as file:
                    data = json.load(file)
                    if isinstance(data, list):
                        self._history = [HistoryItem.from_dict(d) for d in data]
                logger.info(f"Loaded {len(self._history)} history items from '{self.history_path}'")
            except Exception as exc:
                logger.warning(f"Failed to read history file: {exc}")
                self._history = []
        else:
            self._history = []

        return self._history

    def save(self) -> None:
        """Save history to JSON file."""
        try:
            self.history_path.parent.mkdir(parents=True, exist_ok=True)
            data = [item.to_dict() for item in self._history[: self.MAX_HISTORY_ITEMS]]
            with open(self.history_path, "w", encoding="utf-8") as file:
                json.dump(data, file, indent=4)
        except Exception as exc:
            logger.error(f"Failed to save history file '{self.history_path}': {exc}")

    def add_entry(
        self,
        source_path: Path,
        output_path: Optional[Path],
        status: str,
        engine_used: str = "",
        execution_time_seconds: float = 0.0,
        file_size_bytes: int = 0,
    ) -> HistoryItem:
        """Record a conversion event in the history log."""
        import uuid

        item = HistoryItem(
            id=str(uuid.uuid4()),
            source_name=source_path.name,
            source_path=str(source_path),
            output_path=str(output_path) if output_path else "",
            status=status,
            engine_used=engine_used,
            execution_time_seconds=execution_time_seconds,
            file_size_bytes=file_size_bytes,
            timestamp=time.time(),
        )

        self._history.insert(0, item)
        self._history = self._history[: self.MAX_HISTORY_ITEMS]
        self.save()
        return item

    def clear_history(self) -> None:
        """Clear all history items."""
        self._history.clear()
        self.save()
        logger.info("Cleared conversion history.")
