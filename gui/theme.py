"""Centralized Semantic Design System & Theme Token Manager for ShellPDF."""

from __future__ import annotations

from typing import Final

import customtkinter as ctk

# Semantic Color Role Definitions: (Light Mode, Dark Mode)
COLOR_BG_MAIN: Final[tuple[str, str]] = ("#F4F6F8", "#181A1F")
COLOR_BG_CARD: Final[tuple[str, str]] = ("#FFFFFF", "#222631")
COLOR_BG_CARD_ALT: Final[tuple[str, str]] = ("#ECEFF3", "#2B303E")
COLOR_BORDER: Final[tuple[str, str]] = ("#D6DCE5", "#2E3442")

COLOR_TEXT_PRIMARY: Final[tuple[str, str]] = ("#1F2937", "#F3F4F6")
COLOR_TEXT_SECONDARY: Final[tuple[str, str]] = ("#64748B", "#A8B0BF")
COLOR_TEXT_MUTED: Final[tuple[str, str]] = ("#94A3B8", "#64748B")

COLOR_ACCENT: Final[tuple[str, str]] = ("#2563EB", "#3D59A1")
COLOR_ACCENT_HOVER: Final[tuple[str, str]] = ("#1D4ED8", "#41A6B5")

COLOR_SUCCESS: Final[tuple[str, str]] = ("#16A34A", "#9ECE6A")
COLOR_SUCCESS_HOVER: Final[tuple[str, str]] = ("#15803D", "#7AA2F7")

COLOR_DANGER: Final[tuple[str, str]] = ("#DC2626", "#F7768E")
COLOR_DANGER_HOVER: Final[tuple[str, str]] = ("#B91C1C", "#E06C75")

COLOR_WARNING: Final[tuple[str, str]] = ("#D97706", "#E0AF68")
COLOR_INFO: Final[tuple[str, str]] = ("#0284C7", "#7AA2F7")


class ThemeManager:
    """Manages global application theme mode and palette synchronization."""

    @staticmethod
    def apply_theme(mode: str) -> None:
        """Apply theme mode globally across all CustomTkinter components.

        Args:
            mode: 'system', 'dark', or 'light'
        """
        valid_mode = mode.capitalize() if mode.lower() in ("system", "dark", "light") else "System"
        ctk.set_appearance_mode(valid_mode)
