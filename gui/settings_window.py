"""Modern Settings & User Preferences Window for ShellPDF."""

from __future__ import annotations

from typing import TYPE_CHECKING, Callable, Optional

import customtkinter as ctk

from core.logger import get_logger

if TYPE_CHECKING:
    from gui.controller import AppController

logger = get_logger(__name__)

COLOR_BG = ("#F3F4F6", "#1A1B26")
COLOR_CARD_BG = ("#FFFFFF", "#24283B")
COLOR_CARD_ALT = ("#E5E7EB", "#1F2335")
COLOR_TEXT_MAIN = ("#111827", "#C0CAF5")
COLOR_PRIMARY = ("#2563EB", "#3D59A1")
COLOR_PRIMARY_HOVER = ("#1D4ED8", "#41A6B5")
COLOR_SUCCESS = ("#16A34A", "#9ECE6A")
COLOR_DANGER = ("#DC2626", "#F7768E")


class SettingsWindow(ctk.CTkToplevel):
    """Modern Settings modal for configuring theme, engines, and output options."""

    def __init__(
        self,
        master: ctk.CTk,
        controller: AppController,
        on_save_callback: Optional[Callable[[], None]] = None,
    ) -> None:
        super().__init__(master)

        self.controller: AppController = controller
        self.on_save_callback: Optional[Callable[[], None]] = on_save_callback

        self.title("ShellPDF Preferences")
        self.geometry("540x480")
        self.resizable(False, False)
        self.configure(fg_color=COLOR_BG)

        self.transient(master)
        self.grab_set()

        self._build_ui()

    def _build_ui(self) -> None:
        container = ctk.CTkFrame(self, fg_color=COLOR_CARD_BG, corner_radius=8)
        container.pack(fill="both", expand=True, padx=15, pady=15)

        lbl_header = ctk.CTkLabel(
            container,
            text="Application Settings & Preferences",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=COLOR_TEXT_MAIN,
        )
        lbl_header.pack(anchor="w", padx=15, pady=(15, 10))

        # Settings Options Grid
        form_frame = ctk.CTkFrame(container, fg_color=COLOR_CARD_ALT, corner_radius=6)
        form_frame.pack(fill="both", expand=True, padx=15, pady=(0, 15))
        form_frame.grid_columnconfigure(0, weight=1)
        form_frame.grid_columnconfigure(1, weight=2)

        # 1. Appearance Theme Mode
        ctk.CTkLabel(
            form_frame,
            text="Appearance Theme:",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=COLOR_TEXT_MAIN,
            anchor="w",
        ).grid(row=0, column=0, padx=15, pady=12, sticky="w")

        self.opt_theme = ctk.CTkOptionMenu(
            form_frame,
            values=["System", "Dark", "Light"],
            fg_color=COLOR_PRIMARY,
            button_color=COLOR_PRIMARY,
            button_hover_color=COLOR_PRIMARY_HOVER,
        )
        current_theme = (
            self.controller.context.settings.theme.capitalize()
            if self.controller.context and self.controller.context.settings
            else "System"
        )
        self.opt_theme.set(current_theme)
        self.opt_theme.grid(row=0, column=1, padx=15, pady=12, sticky="ew")

        # 2. Overwrite Existing PDF Option
        ctk.CTkLabel(
            form_frame,
            text="Existing PDF Files:",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=COLOR_TEXT_MAIN,
            anchor="w",
        ).grid(row=1, column=0, padx=15, pady=12, sticky="w")

        self.chk_overwrite = ctk.CTkCheckBox(
            form_frame,
            text="Overwrite existing PDF files",
            font=ctk.CTkFont(size=12),
            text_color=COLOR_TEXT_MAIN,
            fg_color=COLOR_PRIMARY,
            hover_color=COLOR_PRIMARY_HOVER,
        )
        if self.controller.context and self.controller.context.settings:
            if self.controller.context.settings.overwrite_existing_pdf:
                self.chk_overwrite.select()
            else:
                self.chk_overwrite.deselect()

        self.chk_overwrite.grid(row=1, column=1, padx=15, pady=12, sticky="w")

        # 3. Auto-Open Output Folder Option
        ctk.CTkLabel(
            form_frame,
            text="Completion Action:",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=COLOR_TEXT_MAIN,
            anchor="w",
        ).grid(row=2, column=0, padx=15, pady=12, sticky="w")

        self.chk_auto_open = ctk.CTkCheckBox(
            form_frame,
            text="Auto-open output folder upon completion",
            font=ctk.CTkFont(size=12),
            text_color=COLOR_TEXT_MAIN,
            fg_color=COLOR_PRIMARY,
            hover_color=COLOR_PRIMARY_HOVER,
        )
        if self.controller.context and self.controller.context.settings:
            if self.controller.context.settings.open_pdf_after_conversion:
                self.chk_auto_open.select()
            else:
                self.chk_auto_open.deselect()

        self.chk_auto_open.grid(row=2, column=1, padx=15, pady=12, sticky="w")

        # 4. Max Worker Threads
        ctk.CTkLabel(
            form_frame,
            text="Max Worker Threads:",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=COLOR_TEXT_MAIN,
            anchor="w",
        ).grid(row=3, column=0, padx=15, pady=12, sticky="w")

        self.opt_workers = ctk.CTkOptionMenu(
            form_frame,
            values=["1", "2", "4", "8"],
            fg_color=COLOR_PRIMARY,
            button_color=COLOR_PRIMARY,
            button_hover_color=COLOR_PRIMARY_HOVER,
        )
        self.opt_workers.set(str(self.controller.queue_manager.max_workers))
        self.opt_workers.grid(row=3, column=1, padx=15, pady=12, sticky="ew")

        # Buttons Row
        btn_box = ctk.CTkFrame(container, fg_color="transparent")
        btn_box.pack(fill="x", padx=15, pady=(0, 15))

        btn_save = ctk.CTkButton(
            btn_box,
            text="Save Preferences",
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=COLOR_SUCCESS,
            hover_color=COLOR_PRIMARY,
            text_color="#FFFFFF",
            command=self._save_settings,
            width=130,
        )
        btn_save.pack(side="right", padx=5)

        btn_cancel = ctk.CTkButton(
            btn_box,
            text="Cancel",
            font=ctk.CTkFont(size=12),
            fg_color=COLOR_CARD_ALT,
            hover_color=COLOR_DANGER,
            command=self.destroy,
            width=90,
        )
        btn_cancel.pack(side="right", padx=5)

    def _save_settings(self) -> None:
        new_theme = self.opt_theme.get().lower()
        new_overwrite = bool(self.chk_overwrite.get())
        new_auto_open = bool(self.chk_auto_open.get())
        new_workers = int(self.opt_workers.get())

        # 1. Update in-memory settings
        if self.controller.context and self.controller.context.settings:
            self.controller.context.settings.theme = new_theme
            self.controller.context.settings.overwrite_existing_pdf = new_overwrite
            self.controller.context.settings.open_pdf_after_conversion = new_auto_open

            # 2. Persist settings to JSON disk storage
            try:
                from core.settings import SettingsManager

                sm = SettingsManager()
                sm.save(self.controller.context.settings)
                logger.info(f"Persisted settings to disk: theme={new_theme}")
            except Exception as exc:
                logger.error(f"Failed to persist settings: {exc}")

        # 3. Instantly apply CustomTkinter appearance mode globally
        ctk.set_appearance_mode(new_theme.capitalize())

        self.controller.queue_manager.overwrite = new_overwrite
        self.controller.queue_manager.skip_existing = not new_overwrite
        self.controller.queue_manager.max_workers = new_workers

        logger.info(
            f"Saved preferences: Theme={new_theme}, Overwrite={new_overwrite}, AutoOpen={new_auto_open}, Workers={new_workers}"
        )

        if self.on_save_callback:
            self.on_save_callback()

        self.destroy()
