"""Modern Windows Desktop CustomTkinter GUI Window for ShellPDF."""

from __future__ import annotations

import math
import sys
import tkinter as tk
from pathlib import Path
from typing import TYPE_CHECKING, Final, Optional, Union

import customtkinter as ctk

from core.constants import AppConstants
from core.history import HistoryItem
from core.logger import get_logger
from core.utils import WindowsUtils
from gui.about_window import AboutDialog
from gui.components.toast import ToastNotification
from gui.controller import AppController
from gui.settings_window import SettingsWindow
from gui.theme import (
    COLOR_ACCENT,
    COLOR_ACCENT_HOVER,
    COLOR_BG_CARD,
    COLOR_BG_CARD_ALT,
    COLOR_BG_MAIN,
    COLOR_BORDER,
    COLOR_DANGER,
    COLOR_DANGER_HOVER,
    COLOR_INFO,
    COLOR_SUCCESS,
    COLOR_SUCCESS_HOVER,
    COLOR_TEXT_MUTED,
    COLOR_TEXT_PRIMARY,
    COLOR_TEXT_SECONDARY,
    COLOR_WARNING,
    ThemeManager,
)
from office.queue_models import ProgressInfo, QueueItem, QueueItemStatus, QueueSummary

if TYPE_CHECKING:
    from app.application import ApplicationContext

try:
    import darkdetect

    HAS_DARKDETECT = True
except ImportError:
    darkdetect = None  # type: ignore[assignment]
    HAS_DARKDETECT = False

logger = get_logger(__name__)


class QueueRowWidget(ctk.CTkFrame):
    """Row widget representing a single item in the file queue table view."""

    def __init__(
        self,
        master: ctk.CTkScrollableFrame,
        item: QueueItem,
        **kwargs: any,
    ) -> None:
        super().__init__(
            master,
            fg_color=COLOR_BG_CARD_ALT,
            corner_radius=4,
            height=32,
            **kwargs,
        )
        self.item_id: str = item.id

        self.grid_columnconfigure(0, weight=4)  # Filename
        self.grid_columnconfigure(1, weight=1)  # Format Ext
        self.grid_columnconfigure(2, weight=4)  # Target Output
        self.grid_columnconfigure(3, weight=1)  # Status Badge

        # Source File Name (Truncated gracefully)
        source_name = item.source_path.name
        display_name = source_name if len(source_name) <= 45 else f"{source_name[:22]}...{source_name[-20:]}"

        self.lbl_name = ctk.CTkLabel(
            self,
            text=display_name,
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=COLOR_TEXT_PRIMARY,
            anchor="w",
        )
        self.lbl_name.grid(row=0, column=0, padx=12, pady=5, sticky="ew")

        # Format Extension Badge
        ext_text = item.source_path.suffix.upper()
        self.lbl_ext = ctk.CTkLabel(
            self,
            text=ext_text,
            font=ctk.CTkFont(size=10, weight="bold"),
            fg_color=COLOR_ACCENT,
            text_color="#FFFFFF",
            corner_radius=3,
            width=48,
            height=20,
        )
        self.lbl_ext.grid(row=0, column=1, padx=4, pady=5)

        # Target Output PDF Name
        target_name = item.target_path.name
        display_target = target_name if len(target_name) <= 45 else f"{target_name[:22]}...{target_name[-20:]}"

        self.lbl_target = ctk.CTkLabel(
            self,
            text=display_target,
            font=ctk.CTkFont(size=11),
            text_color=COLOR_TEXT_SECONDARY,
            anchor="w",
        )
        self.lbl_target.grid(row=0, column=2, padx=12, pady=5, sticky="ew")

        # Status Badge
        self.lbl_status = ctk.CTkLabel(
            self,
            text=item.status.value,
            font=ctk.CTkFont(size=10, weight="bold"),
            fg_color=self._get_status_color(item.status),
            text_color="#FFFFFF",
            corner_radius=3,
            width=80,
            height=20,
        )
        self.lbl_status.grid(row=0, column=3, padx=12, pady=5)

    def update_item(self, item: QueueItem) -> None:
        """Update row status badge and text."""
        self.lbl_status.configure(
            text=item.status.value,
            fg_color=self._get_status_color(item.status),
        )

    def _get_status_color(self, status: QueueItemStatus) -> Union[str, tuple[str, str]]:
        if status == QueueItemStatus.COMPLETED:
            return COLOR_SUCCESS
        elif status == QueueItemStatus.FAILED:
            return COLOR_DANGER
        elif status == QueueItemStatus.IN_PROGRESS:
            return COLOR_ACCENT
        elif status == QueueItemStatus.SKIPPED:
            return COLOR_WARNING
        elif status == QueueItemStatus.CANCELLED:
            return COLOR_TEXT_MUTED
        return ("#94A3B8", "#3B4261")


class MainWindow(ctk.CTk):
    """Main Application Window for ShellPDF using CustomTkinter UI."""

    def __init__(
        self,
        title: str = AppConstants.DEFAULT_WINDOW_TITLE,
        width: int = 960,
        height: int = 720,
        context: Optional[ApplicationContext] = None,
    ) -> None:
        # Enable High DPI Awareness on Windows
        WindowsUtils.enable_high_dpi_awareness()

        super().__init__()

        self.context: Optional[ApplicationContext] = context

        # Restore Theme mode from context settings
        theme_mode = "system"
        if self.context and self.context.settings and self.context.settings.theme:
            theme_mode = self.context.settings.theme

        ThemeManager.apply_theme(theme_mode)
        ctk.set_default_color_theme("blue")

        self.title(title)
        self.geometry(f"{width}x{height}")
        self.minsize(840, 600)
        self.configure(fg_color=COLOR_BG_MAIN)

        # Application Icon
        icon_path = AppConstants.BASE_DIR / "icons" / "app.ico"
        if icon_path.exists():
            try:
                self.iconbitmap(str(icon_path))
            except Exception as exc:
                logger.debug(f"Could not set window iconbitmap: {exc}")

        # MVC Controller
        self.controller: AppController = AppController(context=context)
        self.row_widgets: dict[str, QueueRowWidget] = {}
        self._log_collapsed: bool = True

        # Configure Grid Layout
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=0)  # Compact Header
        self.grid_rowconfigure(1, weight=3)  # Main Queue & History Tabs
        self.grid_rowconfigure(2, weight=0)  # Progress & Compact Metrics Status Bar
        self.grid_rowconfigure(3, weight=0)  # Action Control Bar
        self.grid_rowconfigure(4, weight=0)  # Collapsible Log Terminal

        self._build_header()
        self._build_tabs_section()
        self._build_progress_dashboard()
        self._build_action_bar()
        self._build_log_terminal()

        # Bind Controller Callbacks
        self.controller.on_progress_ui = self._on_progress_update
        self.controller.on_item_complete_ui = self._on_item_complete
        self.controller.on_complete_ui = self._on_queue_complete
        self.controller.attach_log_stream(self._on_log_message)

    def load_initial_files(self, files: list[Path]) -> None:
        """Load files into queue and immediately refresh GUI table view."""
        if files:
            self.controller.add_files(files)
            self._sync_queue_table()

    def bring_to_front(self) -> None:
        """De-iconify window and bring to front of desktop."""
        try:
            self.deiconify()
            self.lift()
            self.focus_force()
        except Exception:
            pass

    # UI Layout Construction
    def _build_header(self) -> None:
        header_frame = ctk.CTkFrame(self, fg_color=COLOR_BG_CARD, corner_radius=6)
        header_frame.grid(row=0, column=0, padx=12, pady=(12, 4), sticky="ew")
        header_frame.grid_columnconfigure(0, weight=1)
        header_frame.grid_columnconfigure(1, weight=0)

        # Title & Subtitle Box
        title_box = ctk.CTkFrame(header_frame, fg_color="transparent")
        title_box.grid(row=0, column=0, padx=12, pady=8, sticky="w")

        lbl_title = ctk.CTkLabel(
            title_box,
            text=AppConstants.APP_NAME,
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=COLOR_TEXT_PRIMARY,
        )
        lbl_title.pack(anchor="w")

        lbl_subtitle = ctk.CTkLabel(
            title_box,
            text="Windows Office to PDF Converter",
            font=ctk.CTkFont(size=11),
            text_color=COLOR_TEXT_SECONDARY,
        )
        lbl_subtitle.pack(anchor="w")

        # Right Header Actions: Engine Status Badges, Add Files, Add Folder, Settings, About
        right_box = ctk.CTkFrame(header_frame, fg_color="transparent")
        right_box.grid(row=0, column=1, padx=12, pady=8, sticky="e")

        engines = self.controller.get_engines_status()
        office_status = "MS Office: Active" if engines["ms_office"] else "MS Office: N/A"
        libre_status = "LibreOffice: Active" if engines["libreoffice"] else "LibreOffice: N/A"

        lbl_badge_office = ctk.CTkLabel(
            right_box,
            text=office_status,
            font=ctk.CTkFont(size=10, weight="bold"),
            fg_color=COLOR_SUCCESS if engines["ms_office"] else COLOR_BG_CARD_ALT,
            text_color="#FFFFFF" if engines["ms_office"] else COLOR_TEXT_MUTED,
            corner_radius=4,
            padx=6,
            pady=2,
        )
        lbl_badge_office.pack(side="left", padx=3)

        lbl_badge_libre = ctk.CTkLabel(
            right_box,
            text=libre_status,
            font=ctk.CTkFont(size=10, weight="bold"),
            fg_color=COLOR_SUCCESS if engines["libreoffice"] else COLOR_BG_CARD_ALT,
            text_color="#FFFFFF" if engines["libreoffice"] else COLOR_TEXT_MUTED,
            corner_radius=4,
            padx=6,
            pady=2,
        )
        lbl_badge_libre.pack(side="left", padx=3)

        # Secondary Actions: Add Files & Add Folder
        btn_add_files = ctk.CTkButton(
            right_box,
            text="+ Add Files",
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=COLOR_ACCENT,
            hover_color=COLOR_ACCENT_HOVER,
            text_color="#FFFFFF",
            command=self._ui_add_files,
            width=90,
            height=26,
        )
        btn_add_files.pack(side="left", padx=4)

        btn_add_dir = ctk.CTkButton(
            right_box,
            text="+ Add Folder",
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=COLOR_BG_CARD_ALT,
            hover_color=COLOR_ACCENT,
            text_color=COLOR_TEXT_PRIMARY,
            command=self._ui_add_directory,
            width=95,
            height=26,
        )
        btn_add_dir.pack(side="left", padx=4)

        # Settings & About Buttons
        btn_settings = ctk.CTkButton(
            right_box,
            text="Settings",
            font=ctk.CTkFont(size=11),
            fg_color=COLOR_BG_CARD_ALT,
            hover_color=COLOR_ACCENT,
            text_color=COLOR_TEXT_PRIMARY,
            command=self._ui_open_settings,
            width=65,
            height=26,
        )
        btn_settings.pack(side="left", padx=3)

        btn_about = ctk.CTkButton(
            right_box,
            text="About",
            font=ctk.CTkFont(size=11),
            fg_color=COLOR_BG_CARD_ALT,
            hover_color=COLOR_ACCENT,
            text_color=COLOR_TEXT_PRIMARY,
            command=self._ui_open_about,
            width=55,
            height=26,
        )
        btn_about.pack(side="left", padx=3)

    def _build_tabs_section(self) -> None:
        self.tabview = ctk.CTkTabview(
            self,
            fg_color=COLOR_BG_CARD,
            segmented_button_fg_color=COLOR_BG_CARD_ALT,
            segmented_button_selected_color=COLOR_ACCENT,
            segmented_button_selected_hover_color=COLOR_ACCENT_HOVER,
            corner_radius=6,
        )
        self.tabview.grid(row=1, column=0, padx=12, pady=4, sticky="nsew")

        # Tab 1: Conversion Queue
        self.tab_queue = self.tabview.add("Conversion Queue")
        self.tab_queue.grid_columnconfigure(0, weight=1)
        self.tab_queue.grid_rowconfigure(1, weight=1)

        # Header Row for Queue Table
        header_row = ctk.CTkFrame(self.tab_queue, fg_color=COLOR_BG_CARD_ALT, corner_radius=4, height=26)
        header_row.grid(row=0, column=0, padx=8, pady=(4, 2), sticky="ew")
        header_row.grid_columnconfigure(0, weight=4)
        header_row.grid_columnconfigure(1, weight=1)
        header_row.grid_columnconfigure(2, weight=4)
        header_row.grid_columnconfigure(3, weight=1)

        ctk.CTkLabel(header_row, text="Source Document", font=ctk.CTkFont(size=11, weight="bold"), text_color=COLOR_TEXT_SECONDARY, anchor="w").grid(row=0, column=0, padx=12, pady=3, sticky="w")
        ctk.CTkLabel(header_row, text="Format", font=ctk.CTkFont(size=11, weight="bold"), text_color=COLOR_TEXT_SECONDARY).grid(row=0, column=1, padx=4, pady=3)
        ctk.CTkLabel(header_row, text="Target Output PDF", font=ctk.CTkFont(size=11, weight="bold"), text_color=COLOR_TEXT_SECONDARY, anchor="w").grid(row=0, column=2, padx=12, pady=3, sticky="w")
        ctk.CTkLabel(header_row, text="Status", font=ctk.CTkFont(size=11, weight="bold"), text_color=COLOR_TEXT_SECONDARY).grid(row=0, column=3, padx=12, pady=3)

        # Scrollable Queue Table
        self.scroll_queue = ctk.CTkScrollableFrame(
            self.tab_queue,
            fg_color="transparent",
            corner_radius=0,
        )
        self.scroll_queue.grid(row=1, column=0, padx=8, pady=(0, 4), sticky="nsew")
        self.scroll_queue.grid_columnconfigure(0, weight=1)

        # Tab 2: Recent Conversions
        self.tab_history = self.tabview.add("Recent Conversions")
        self.tab_history.grid_columnconfigure(0, weight=1)
        self.tab_history.grid_rowconfigure(0, weight=1)

        self.scroll_history = ctk.CTkScrollableFrame(
            self.tab_history,
            fg_color="transparent",
            corner_radius=0,
        )
        self.scroll_history.grid(row=0, column=0, padx=8, pady=4, sticky="nsew")
        self.scroll_history.grid_columnconfigure(0, weight=1)
        self._refresh_history_tab()

    def _refresh_history_tab(self) -> None:
        for child in self.scroll_history.winfo_children():
            child.destroy()

        history_items = self.controller.history_manager.history
        if not history_items:
            lbl_empty = ctk.CTkLabel(
                self.scroll_history,
                text="No recent conversions recorded.",
                font=ctk.CTkFont(size=11),
                text_color=COLOR_TEXT_SECONDARY,
            )
            lbl_empty.pack(pady=20)
            return

        for h in history_items[:20]:
            card = ctk.CTkFrame(self.scroll_history, fg_color=COLOR_BG_CARD_ALT, corner_radius=4)
            card.pack(fill="x", expand=True, pady=2)
            card.grid_columnconfigure(0, weight=3)
            card.grid_columnconfigure(1, weight=1)
            card.grid_columnconfigure(2, weight=1)

            lbl_n = ctk.CTkLabel(card, text=h.source_name, font=ctk.CTkFont(size=11, weight="bold"), text_color=COLOR_TEXT_PRIMARY, anchor="w")
            lbl_n.grid(row=0, column=0, padx=10, pady=5, sticky="w")

            lbl_e = ctk.CTkLabel(card, text=h.engine_used or "Engine N/A", font=ctk.CTkFont(size=10), text_color=COLOR_TEXT_SECONDARY)
            lbl_e.grid(row=0, column=1, padx=4, pady=5)

            status_color = COLOR_SUCCESS if h.status == "COMPLETED" else COLOR_DANGER
            lbl_s = ctk.CTkLabel(card, text=h.status, font=ctk.CTkFont(size=10, weight="bold"), fg_color=status_color, text_color="#FFFFFF", corner_radius=3, width=75)
            lbl_s.grid(row=0, column=2, padx=10, pady=5)

    def _build_progress_dashboard(self) -> None:
        dash_frame = ctk.CTkFrame(self, fg_color=COLOR_BG_CARD, corner_radius=6)
        dash_frame.grid(row=2, column=0, padx=12, pady=4, sticky="ew")
        dash_frame.grid_columnconfigure(0, weight=1)

        # Active Status Header
        self.lbl_current_file = ctk.CTkLabel(
            dash_frame,
            text="Ready to convert documents.",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=COLOR_TEXT_PRIMARY,
            anchor="w",
        )
        self.lbl_current_file.grid(row=0, column=0, padx=12, pady=(6, 2), sticky="w")

        # Progress Bar
        self.progress_bar = ctk.CTkProgressBar(
            dash_frame,
            orientation="horizontal",
            mode="determinate",
            progress_color=COLOR_ACCENT,
            fg_color=COLOR_BG_CARD_ALT,
            height=10,
        )
        self.progress_bar.set(0.0)
        self.progress_bar.grid(row=1, column=0, padx=12, pady=2, sticky="ew")

        # Compact Status Bar Metrics (Completed | Remaining | Progress | ETA)
        self.lbl_status_bar = ctk.CTkLabel(
            dash_frame,
            text="Completed: 0 / 0    |    Remaining: 0    |    Progress: 0.0%    |    ETA: 00:00:00",
            font=ctk.CTkFont(family="Consolas", size=10, weight="bold"),
            text_color=COLOR_TEXT_SECONDARY,
            anchor="w",
        )
        self.lbl_status_bar.grid(row=2, column=0, padx=12, pady=(2, 6), sticky="w")

    def _build_action_bar(self) -> None:
        action_frame = ctk.CTkFrame(self, fg_color=COLOR_BG_CARD, corner_radius=6)
        action_frame.grid(row=3, column=0, padx=12, pady=4, sticky="ew")
        action_frame.grid_columnconfigure(0, weight=1)
        action_frame.grid_columnconfigure(1, weight=0)

        # Left Actions (Primary: Start Conversion, Secondary: Cancel, Retry, Clear)
        left_box = ctk.CTkFrame(action_frame, fg_color="transparent")
        left_box.grid(row=0, column=0, padx=8, pady=5, sticky="w")

        # Primary Action
        self.btn_start = ctk.CTkButton(
            left_box,
            text="Start Conversion",
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=COLOR_SUCCESS,
            hover_color=COLOR_SUCCESS_HOVER,
            text_color="#FFFFFF",
            command=self._ui_start_conversion,
            width=135,
            height=28,
        )
        self.btn_start.pack(side="left", padx=4)

        # Secondary Actions
        self.btn_cancel = ctk.CTkButton(
            left_box,
            text="Cancel",
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=COLOR_DANGER,
            hover_color=COLOR_DANGER_HOVER,
            text_color="#FFFFFF",
            command=self._ui_cancel_conversion,
            state="disabled",
            width=80,
            height=28,
        )
        self.btn_cancel.pack(side="left", padx=4)

        # Tertiary Actions
        self.btn_retry = ctk.CTkButton(
            left_box,
            text="Retry Failed",
            font=ctk.CTkFont(size=11),
            fg_color=COLOR_BG_CARD_ALT,
            hover_color=COLOR_ACCENT,
            text_color=COLOR_TEXT_PRIMARY,
            command=self._ui_retry_failed,
            width=90,
            height=28,
        )
        self.btn_retry.pack(side="left", padx=4)

        self.btn_clear = ctk.CTkButton(
            left_box,
            text="Clear Queue",
            font=ctk.CTkFont(size=11),
            fg_color=COLOR_BG_CARD_ALT,
            hover_color=COLOR_DANGER,
            text_color=COLOR_TEXT_PRIMARY,
            command=self._ui_clear_queue,
            width=90,
            height=28,
        )
        self.btn_clear.pack(side="left", padx=4)

        # Right Action: Open Output Folder
        right_box = ctk.CTkFrame(action_frame, fg_color="transparent")
        right_box.grid(row=0, column=1, padx=8, pady=5, sticky="e")

        self.btn_open_folder = ctk.CTkButton(
            right_box,
            text="Open Output Folder",
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=COLOR_ACCENT,
            hover_color=COLOR_ACCENT_HOVER,
            text_color="#FFFFFF",
            command=self._ui_open_output_folder,
            width=140,
            height=28,
        )
        self.btn_open_folder.pack(side="right", padx=4)

    def _build_log_terminal(self) -> None:
        self.log_frame = ctk.CTkFrame(self, fg_color=COLOR_BG_CARD, corner_radius=6)
        self.log_frame.grid(row=4, column=0, padx=12, pady=(2, 12), sticky="ew")
        self.log_frame.grid_columnconfigure(0, weight=1)

        # Header Bar with Collapsible Toggle Button
        log_header = ctk.CTkFrame(self.log_frame, fg_color="transparent")
        log_header.grid(row=0, column=0, padx=10, pady=4, sticky="ew")
        log_header.grid_columnconfigure(0, weight=1)
        log_header.grid_columnconfigure(1, weight=0)

        self.btn_toggle_log = ctk.CTkButton(
            log_header,
            text="▶ Show Application Log",
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color="transparent",
            hover_color=COLOR_BG_CARD_ALT,
            text_color=COLOR_TEXT_SECONDARY,
            anchor="w",
            command=self._toggle_log_terminal,
            width=160,
            height=22,
        )
        self.btn_toggle_log.grid(row=0, column=0, sticky="w")

        btn_copy_errors = ctk.CTkButton(
            log_header,
            text="Copy Errors",
            font=ctk.CTkFont(size=10),
            fg_color=COLOR_BG_CARD_ALT,
            hover_color=COLOR_ACCENT,
            text_color=COLOR_TEXT_PRIMARY,
            command=self._ui_copy_errors,
            width=90,
            height=22,
        )
        btn_copy_errors.grid(row=0, column=1, sticky="e")

        # Terminal Textbox (Default Collapsed)
        self.txt_log = ctk.CTkTextbox(
            self.log_frame,
            font=ctk.CTkFont(family="Consolas", size=10),
            fg_color=COLOR_BG_CARD_ALT,
            text_color=COLOR_TEXT_PRIMARY,
            corner_radius=4,
            height=90,
        )

    def _toggle_log_terminal(self) -> None:
        """Toggle log terminal window collapse/expand state."""
        if self._log_collapsed:
            self.txt_log.grid(row=1, column=0, padx=10, pady=(0, 6), sticky="ew")
            self.btn_toggle_log.configure(text="▼ Hide Application Log")
            self._log_collapsed = False
        else:
            self.txt_log.grid_forget()
            self.btn_toggle_log.configure(text="▶ Show Application Log")
            self._log_collapsed = True

    # Controller UI Event Listeners & Callbacks
    def _sync_queue_table(self) -> None:
        for child in self.scroll_queue.winfo_children():
            child.destroy()
        self.row_widgets.clear()

        queue_items = self.controller.queue_manager.items
        for item in queue_items:
            row = QueueRowWidget(self.scroll_queue, item=item)
            row.pack(fill="x", expand=True, pady=2)
            self.row_widgets[item.id] = row

    def _on_progress_update(self, info: ProgressInfo) -> None:
        if not self.winfo_exists():
            return

        self.lbl_current_file.configure(text=f"Converting: {info.current_file_name}")
        self.progress_bar.set(info.percentage / 100.0)

        eta_str = self._format_eta(info.eta_seconds)
        status_text = (
            f"Completed: {info.completed_files} / {info.total_files}    |    "
            f"Remaining: {info.remaining_files}    |    "
            f"Progress: {info.percentage:.1f}%    |    "
            f"ETA: {eta_str}"
        )
        self.lbl_status_bar.configure(text=status_text)

        if info.current_item_id in self.row_widgets:
            item = self.controller.queue_manager.get_item(info.current_item_id)
            if item:
                self.row_widgets[info.current_item_id].update_item(item)

    def _on_item_complete(self, item: QueueItem) -> None:
        if not self.winfo_exists():
            return
        if item.id in self.row_widgets:
            self.row_widgets[item.id].update_item(item)

    def _on_queue_complete(self, summary: QueueSummary) -> None:
        if not self.winfo_exists():
            return

        self.btn_start.configure(state="normal")
        self.btn_cancel.configure(state="disabled")
        self.lbl_current_file.configure(text="Conversion batch complete.")
        self.progress_bar.set(1.0)
        self._refresh_history_tab()

        status_text = (
            f"Completed: {summary.completed_items} / {summary.total_items}    |    "
            f"Failed: {summary.failed_items}    |    "
            f"Skipped: {summary.skipped_items}    |    "
            f"Total Time: {summary.elapsed_time_seconds:.1f}s"
        )
        self.lbl_status_bar.configure(text=status_text)

        # Show Toast Notification
        toast_msg = f"Processed {summary.total_items} files ({summary.completed_items} succeeded, {summary.failed_items} failed)."
        toast = ToastNotification(
            master=self,
            title="Batch Conversion Complete",
            message=toast_msg,
            on_action=self._ui_open_output_folder if summary.completed_items > 0 else None,
        )
        toast.show()

    def _on_log_message(self, message: str) -> None:
        if not self.winfo_exists():
            return
        try:
            self.txt_log.insert("end", message + "\n")
            self.txt_log.see("end")
        except Exception:
            pass

    def _format_eta(self, seconds: float) -> str:
        if math.isinf(seconds) or math.isnan(seconds) or seconds < 0:
            return "00:00:00"
        total = int(seconds)
        h = total // 3600
        m = (total % 3600) // 60
        s = total % 60
        return f"{h:02d}:{m:02d}:{s:02d}"

    # Action Handlers
    def _ui_add_files(self) -> None:
        files = tk.filedialog.askopenfilenames(
            title="Select Documents to Convert",
            filetypes=[
                ("Supported Office Documents", "*.doc;*.docx;*.docm;*.ppt;*.pptx;*.pps;*.ppsx;*.xls;*.xlsx;*.xlsm;*.odt;*.ods;*.odp;*.rtf"),
                ("Word Documents", "*.doc;*.docx;*.docm;*.odt;*.rtf"),
                ("PowerPoint Presentations", "*.ppt;*.pptx;*.pps;*.ppsx;*.odp"),
                ("Excel Spreadsheets", "*.xls;*.xlsx;*.xlsm;*.ods"),
                ("All Files", "*.*"),
            ],
        )
        if files:
            path_objs = [Path(f) for f in files]
            self.controller.add_files(path_objs)
            self._sync_queue_table()

    def _ui_add_directory(self) -> None:
        folder = tk.filedialog.askdirectory(title="Select Folder Containing Documents")
        if folder:
            self.controller.add_directory(Path(folder))
            self._sync_queue_table()

    def _ui_start_conversion(self) -> None:
        if not self.controller.queue_manager.items:
            return
        self.btn_start.configure(state="disabled")
        self.btn_cancel.configure(state="normal")
        self.controller.start_conversion()

    def _ui_cancel_conversion(self) -> None:
        self.controller.cancel_conversion()
        self.btn_cancel.configure(state="disabled")
        self.lbl_current_file.configure(text="Cancelling conversion queue...")

    def _ui_retry_failed(self) -> None:
        self.controller.retry_failed()
        self._sync_queue_table()

    def _ui_clear_queue(self) -> None:
        self.controller.clear_queue()
        self._sync_queue_table()
        self.progress_bar.set(0.0)
        self.lbl_current_file.configure(text="Ready to convert documents.")
        self.lbl_status_bar.configure(
            text="Completed: 0 / 0    |    Remaining: 0    |    Progress: 0.0%    |    ETA: 00:00:00"
        )

    def _ui_open_output_folder(self) -> None:
        self.controller.open_output_folder()

    def _ui_open_settings(self) -> None:
        dlg = SettingsWindow(master=self, controller=self.controller, on_save_callback=self._on_settings_saved)

    def _on_settings_saved(self) -> None:
        # Re-apply theme mode from saved settings
        theme_mode = "system"
        if self.context and self.context.settings and self.context.settings.theme:
            theme_mode = self.context.settings.theme
        ThemeManager.apply_theme(theme_mode)

    def _ui_open_about(self) -> None:
        dlg = AboutDialog(master=self, controller=self.controller)

    def _ui_copy_errors(self) -> None:
        self.controller.copy_errors_to_clipboard()

    def run(self) -> int:
        """Launch CustomTkinter main loop."""
        self.mainloop()
        return AppConstants.EXIT_SUCCESS
