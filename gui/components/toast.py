"""CustomTkinter Toast Notification Overlay Widget."""

from __future__ import annotations

from typing import Callable, Optional

import customtkinter as ctk

from gui.theme import (
    COLOR_ACCENT,
    COLOR_ACCENT_HOVER,
    COLOR_BG_CARD,
    COLOR_BORDER,
    COLOR_SUCCESS,
    COLOR_TEXT_PRIMARY,
)


class ToastNotification(ctk.CTkFrame):
    """Slide-in modern Toast Notification banner overlay."""

    def __init__(
        self,
        master: ctk.CTk,
        title: str,
        message: str,
        duration_ms: int = 4000,
        on_action: Optional[Callable[[], None]] = None,
        action_text: str = "Open Folder",
    ) -> None:
        super().__init__(
            master,
            fg_color=COLOR_BG_CARD,
            border_color=COLOR_BORDER,
            border_width=1,
            corner_radius=6,
        )

        self.master_win: ctk.CTk = master
        self.duration_ms: int = duration_ms
        self.on_action: Optional[Callable[[], None]] = on_action

        self.grid_columnconfigure(0, weight=1)

        # Title & Message Box
        lbl_title = ctk.CTkLabel(
            self,
            text=title,
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=COLOR_SUCCESS,
            anchor="w",
        )
        lbl_title.pack(anchor="w", padx=12, pady=(8, 2))

        lbl_msg = ctk.CTkLabel(
            self,
            text=message,
            font=ctk.CTkFont(size=11),
            text_color=COLOR_TEXT_PRIMARY,
            anchor="w",
        )
        lbl_msg.pack(anchor="w", padx=12, pady=(0, 8))

        # Optional Action Button
        if on_action:
            btn_act = ctk.CTkButton(
                self,
                text=action_text,
                font=ctk.CTkFont(size=10, weight="bold"),
                fg_color=COLOR_ACCENT,
                hover_color=COLOR_ACCENT_HOVER,
                text_color="#FFFFFF",
                command=self._handle_action,
                height=24,
                width=90,
            )
            btn_act.pack(anchor="e", padx=12, pady=(0, 8))

    def show(self) -> None:
        """Display toast notification in bottom right corner of parent window."""
        self.place(relx=0.98, rely=0.95, anchor="se")
        self.lift()
        self.master_win.after(self.duration_ms, self._dismiss)

    def _handle_action(self) -> None:
        if self.on_action:
            self.on_action()
        self._dismiss()

    def _dismiss(self) -> None:
        try:
            self.place_forget()
            self.destroy()
        except Exception:
            pass
