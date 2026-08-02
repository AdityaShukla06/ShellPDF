"""Professional About Dialog Modal Window for ShellPDF."""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING, Optional

import customtkinter as ctk

from app.metadata import APP_METADATA
from core.constants import AppConstants
from core.utils import SystemUtils

if TYPE_CHECKING:
    from gui.controller import AppController


class AboutDialog(ctk.CTkToplevel):
    """Modern About Dialog displaying version, copyright, and system diagnostics."""

    def __init__(self, master: ctk.CTk, controller: AppController) -> None:
        super().__init__(master)

        self.controller: AppController = controller
        self.title("About ShellPDF")
        self.geometry("520x520")
        self.resizable(False, False)
        self.configure(fg_color="#1A1B26")

        self.transient(master)
        self.grab_set()

        self.grid_columnconfigure(0, weight=1)

        # Header Logo & Title
        header_frame = ctk.CTkFrame(self, fg_color="#24283B", corner_radius=8)
        header_frame.pack(fill="x", padx=15, pady=15)

        lbl_app_name = ctk.CTkLabel(
            header_frame,
            text=APP_METADATA.name,
            font=ctk.CTkFont(size=24, weight="bold"),
            text_color="#C0CAF5",
        )
        lbl_app_name.pack(pady=(12, 2))

        lbl_version = ctk.CTkLabel(
            header_frame,
            text=f"Version {APP_METADATA.version} (Build 2026)",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#7AA2F7",
        )
        lbl_version.pack(pady=(0, 4))

        lbl_desc = ctk.CTkLabel(
            header_frame,
            text=APP_METADATA.description,
            font=ctk.CTkFont(size=11),
            text_color="#565F89",
            wraplength=460,
        )
        lbl_desc.pack(pady=(0, 12))

        # Diagnostics Panel
        diag_frame = ctk.CTkFrame(self, fg_color="#24283B", corner_radius=8)
        diag_frame.pack(fill="both", expand=True, padx=15, pady=(0, 15))

        lbl_diag_title = ctk.CTkLabel(
            diag_frame,
            text="System Diagnostics & Engine Availability",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#9ECE6A",
        )
        lbl_diag_title.pack(anchor="w", padx=15, pady=(12, 8))

        engines = self.controller.get_engines_status()
        diag_info = [
            ("Python Runtime:", SystemUtils.get_python_version()),
            ("Operating System:", f"{sys.platform} (Win32={SystemUtils.is_windows()})"),
            ("Microsoft Office COM:", "Installed & Active" if engines["ms_office"] else "Not Detected / Unavailable"),
            ("LibreOffice CLI:", "Installed & Active" if engines["libreoffice"] else "Not Detected"),
            ("AppData Directory:", str(AppConstants.USER_APPDATA_DIR)),
            ("Author & Copyright:", f"{APP_METADATA.author}\n{APP_METADATA.copyright}"),
        ]

        txt_diag = ctk.CTkTextbox(
            diag_frame,
            font=ctk.CTkFont(family="Consolas", size=11),
            fg_color="#1F2335",
            text_color="#C0CAF5",
            corner_radius=6,
        )
        txt_diag.pack(fill="both", expand=True, padx=15, pady=(0, 12))

        for label, val in diag_info:
            txt_diag.insert("end", f"{label:<22} {val}\n")

        txt_diag.configure(state="disabled")

        # Close Button
        btn_close = ctk.CTkButton(
            self,
            text="Close",
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color="#3D59A1",
            hover_color="#41A6B5",
            command=self.destroy,
            width=100,
        )
        btn_close.pack(pady=(0, 15))
