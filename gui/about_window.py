"""Professional About Dialog Modal Window for ShellPDF."""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING, Optional

import customtkinter as ctk

from app.metadata import APP_METADATA
from core.constants import AppConstants
from core.utils import SystemUtils
from gui.theme import (
    COLOR_ACCENT,
    COLOR_ACCENT_HOVER,
    COLOR_BG_CARD,
    COLOR_BG_CARD_ALT,
    COLOR_BG_MAIN,
    COLOR_SUCCESS,
    COLOR_TEXT_MUTED,
    COLOR_TEXT_PRIMARY,
    COLOR_TEXT_SECONDARY,
)

if TYPE_CHECKING:
    from gui.controller import AppController


class AboutDialog(ctk.CTkToplevel):
    """Modern About Dialog displaying version, copyright, and system diagnostics."""

    def __init__(self, master: ctk.CTk, controller: AppController) -> None:
        super().__init__(master)

        self.controller: AppController = controller
        self.title("About ShellPDF")
        self.geometry("480x420")
        self.resizable(False, False)
        self.configure(fg_color=COLOR_BG_MAIN)

        self.transient(master)
        self.grab_set()

        self._build_ui()

    def _build_ui(self) -> None:
        # Header Box
        header_frame = ctk.CTkFrame(self, fg_color=COLOR_BG_CARD, corner_radius=8)
        header_frame.pack(fill="x", padx=15, pady=(15, 10))

        lbl_app_name = ctk.CTkLabel(
            header_frame,
            text=APP_METADATA.name,
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=COLOR_TEXT_PRIMARY,
        )
        lbl_app_name.pack(pady=(12, 2))

        lbl_version = ctk.CTkLabel(
            header_frame,
            text=f"Version {APP_METADATA.version} | {APP_METADATA.copyright}",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=COLOR_ACCENT,
        )
        lbl_version.pack(pady=(0, 4))

        lbl_desc = ctk.CTkLabel(
            header_frame,
            text=APP_METADATA.description,
            font=ctk.CTkFont(size=11),
            text_color=COLOR_TEXT_SECONDARY,
            wraplength=430,
        )
        lbl_desc.pack(pady=(0, 10))

        # Diagnostics Box
        diag_frame = ctk.CTkFrame(self, fg_color=COLOR_BG_CARD, corner_radius=8)
        diag_frame.pack(fill="both", expand=True, padx=15, pady=(0, 10))

        lbl_diag_title = ctk.CTkLabel(
            diag_frame,
            text="System Diagnostics",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=COLOR_SUCCESS,
        )
        lbl_diag_title.pack(anchor="w", padx=12, pady=(10, 6))

        engines = self.controller.get_engines_status()
        diag_info = [
            ("Python Runtime:", SystemUtils.get_python_version()),
            ("Operating System:", sys.platform),
            ("MS Office COM:", "Active" if engines["ms_office"] else "Not Available"),
            ("LibreOffice CLI:", "Active" if engines["libreoffice"] else "Not Available"),
            ("License:", "MIT License (Copyright (c) 2026 Aditya)"),
        ]

        txt_diag = ctk.CTkTextbox(
            diag_frame,
            font=ctk.CTkFont(family="Consolas", size=10),
            fg_color=COLOR_BG_CARD_ALT,
            text_color=COLOR_TEXT_PRIMARY,
            corner_radius=4,
        )
        txt_diag.pack(fill="both", expand=True, padx=12, pady=(0, 10))

        for label, val in diag_info:
            txt_diag.insert("end", f"{label:<20} {val}\n")

        txt_diag.configure(state="disabled")

        # Close Button
        btn_close = ctk.CTkButton(
            self,
            text="Close",
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=COLOR_ACCENT,
            hover_color=COLOR_ACCENT_HOVER,
            text_color="#FFFFFF",
            command=self.destroy,
            width=90,
            height=28,
        )
        btn_close.pack(pady=(0, 12))
