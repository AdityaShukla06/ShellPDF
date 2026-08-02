"""Modern CustomTkinter GUI Window for ShellPDF.

Features:
- Dark mode theme & System theme sync (darkdetect)
- High DPI Awareness (Per-Monitor V2)
- Window Icon (app.ico)
- File queue table & Recent Conversions history tab
- Real-time progress bar & current converting filename
- Completed files, remaining files, percentage, and ETA metrics
- Settings Preferences modal (⚙) & Professional About dialog (ℹ)
- Slide-in Toast notifications upon completion
- Auto-open output folder option
- Start, Cancel, Retry Failed, Clear Queue action controls
- Open Output Folder button
- Log terminal window with Copy Errors helper
- Responsive layout & strict MVC controller separation
"""

from __future__ import annotations

import math
import sys
import tkinter as tk
from pathlib import Path
from typing import TYPE_CHECKING, Final, Optional

import customtkinter as ctk

from core.constants import AppConstants
from core.history import HistoryItem
from core.logger import get_logger
from core.utils import WindowsUtils
from gui.about_window import AboutDialog
from gui.components.toast import ToastNotification
from gui.controller import AppController
from gui.settings_window import SettingsWindow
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

# Modern Dark Theme Palette
COLOR_BG_DARK: Final[str] = "#1A1B26"
COLOR_CARD_BG: Final[str] = "#24283B"
COLOR_CARD_ALT: Final[str] = "#1F2335"
COLOR_PRIMARY: Final[str] = "#3D59A1"
COLOR_PRIMARY_HOVER: Final[str] = "#41A6B5"
COLOR_SUCCESS: Final[str] = "#9ECE6A"
COLOR_DANGER: Final[str] = "#F7768E"
COLOR_WARNING: Final[str] = "#E0AF68"
COLOR_TEXT_MAIN: Final[str] = "#C0CAF5"
COLOR_TEXT_MUTED: Final[str] = "#565F89"


class QueueRowWidget(ctk.CTkFrame):
    """Row widget representing a single item in the file queue scrollable view."""

    def __init__(
        self,
        master: ctk.CTkScrollableFrame,
        item: QueueItem,
        **kwargs: any,
    ) -> None:
        super().__init__(master, fg_color=COLOR_CARD_ALT, corner_radius=6, **kwargs)
        self.item_id: str = item.id

        self.grid_columnconfigure(0, weight=3)  # Filename
        self.grid_columnconfigure(1, weight=1)  # Ext
        self.grid_columnconfigure(2, weight=3)  # Target PDF
        self.grid_columnconfigure(3, weight=1)  # Status Badge

        # File Name
        self.lbl_name = ctk.CTkLabel(
            self,
            text=item.source_path.name,
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=COLOR_TEXT_MAIN,
            anchor="w",
        )
        self.lbl_name.grid(row=0, column=0, padx=10, pady=6, sticky="ew")

        # Extension Badge
        ext_text = item.source_path.suffix.upper()
        self.lbl_ext = ctk.CTkLabel(
            self,
            text=ext_text,
            font=ctk.CTkFont(size=10, weight="bold"),
            fg_color=COLOR_PRIMARY,
            text_color="#FFFFFF",
            corner_radius=4,
            width=50,
        )
        self.lbl_ext.grid(row=0, column=1, padx=5, pady=6)

        # Target Path
        self.lbl_target = ctk.CTkLabel(
            self,
            text=item.target_path.name,
            font=ctk.CTkFont(size=11),
            text_color=COLOR_TEXT_MUTED,
            anchor="w",
        )
        self.lbl_target.grid(row=0, column=2, padx=10, pady=6, sticky="ew")

        # Status Badge
        self.lbl_status = ctk.CTkLabel(
            self,
            text=item.status.value,
            font=ctk.CTkFont(size=10, weight="bold"),
            fg_color=self._get_status_color(item.status),
            text_color="#FFFFFF",
            corner_radius=4,
            width=85,
        )
        self.lbl_status.grid(row=0, column=3, padx=10, pady=6)

    def update_item(self, item: QueueItem) -> None:
        """Update row status badge and text."""
        self.lbl_status.configure(
            text=item.status.value,
            fg_color=self._get_status_color(item.status),
        )

    def _get_status_color(self, status: QueueItemStatus) -> str:
        if status == QueueItemStatus.COMPLETED:
            return COLOR_SUCCESS
        elif status == QueueItemStatus.FAILED:
            return COLOR_DANGER
        elif status == QueueItemStatus.IN_PROGRESS:
            return COLOR_PRIMARY
        elif status == QueueItemStatus.SKIPPED:
            return COLOR_WARNING
        elif status == QueueItemStatus.CANCELLED:
            return COLOR_TEXT_MUTED
        return "#3B4261"


class MainWindow(ctk.CTk):
    """Main Application Window for ShellPDF using CustomTkinter UI."""

    def __init__(
        self,
        title: str = AppConstants.DEFAULT_WINDOW_TITLE,
        width: int = 960,
        height: int = 740,
        context: Optional[ApplicationContext] = None,
    ) -> None:
        # Enable High DPI Awareness on Windows
        WindowsUtils.enable_high_dpi_awareness()

        super().__init__()

        # Configure Theme with darkdetect sync
        theme_mode = "Dark"
        if HAS_DARKDETECT and darkdetect:
            detected = darkdetect.theme()
            if detected:
                theme_mode = detected

        ctk.set_appearance_mode(theme_mode)
        ctk.set_default_color_theme("blue")

        self.title(title)
        self.geometry(f"{width}x{height}")
        self.minsize(840, 620)
        self.configure(fg_color=COLOR_BG_DARK)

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

        # Configure Grid Layout (5 Rows)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=0)  # Header
        self.grid_rowconfigure(1, weight=3)  # Main Tabview (Queue & History)
        self.grid_rowconfigure(2, weight=0)  # Progress & Dashboard
        self.grid_rowconfigure(3, weight=0)  # Action Bar
        self.grid_rowconfigure(4, weight=2)  # Log Terminal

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

    # UI Construction
    def _build_header(self) -> None:
        header_frame = ctk.CTkFrame(self, fg_color=COLOR_CARD_BG, corner_radius=8)
        header_frame.grid(row=0, column=0, padx=15, pady=(15, 6), sticky="ew")
        header_frame.grid_columnconfigure(0, weight=1)
        header_frame.grid_columnconfigure(1, weight=0)

        # App Title & Subtitle
        title_box = ctk.CTkFrame(header_frame, fg_color="transparent")
        title_box.grid(row=0, column=0, padx=15, pady=10, sticky="w")

        lbl_title = ctk.CTkLabel(
            title_box,
            text=AppConstants.APP_NAME,
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color=COLOR_TEXT_MAIN,
        )
        lbl_title.pack(anchor="w")

        lbl_subtitle = ctk.CTkLabel(
            title_box,
            text="High-Performance Office to PDF Converter",
            font=ctk.CTkFont(size=11),
            text_color=COLOR_TEXT_MUTED,
        )
        lbl_subtitle.pack(anchor="w")

        # Engine Status Badges & Quick Action Buttons
        actions_box = ctk.CTkFrame(header_frame, fg_color="transparent")
        actions_box.grid(row=0, column=1, padx=15, pady=10, sticky="e")

        engines = self.controller.get_engines_status()
        office_status_text = "MS Office: Active" if engines["ms_office"] else "MS Office: N/A"
        libre_status_text = "LibreOffice: Active" if engines["libreoffice"] else "LibreOffice: N/A"

        lbl_badge1 = ctk.CTkLabel(
            actions_box,
            text=office_status_text,
            font=ctk.CTkFont(size=10, weight="bold"),
            fg_color=COLOR_SUCCESS if engines["ms_office"] else COLOR_CARD_ALT,
            text_color="#FFFFFF",
            corner_radius=6,
            padx=8,
            pady=4,
        )
        lbl_badge1.pack(side="left", padx=4)

        lbl_badge2 = ctk.CTkLabel(
            actions_box,
            text=libre_status_text,
            font=ctk.CTkFont(size=10, weight="bold"),
            fg_color=COLOR_SUCCESS if engines["libreoffice"] else COLOR_CARD_ALT,
            text_color="#FFFFFF",
            corner_radius=6,
            padx=8,
            pady=4,
        )
        lbl_badge2.pack(side="left", padx=4)

        btn_add_files = ctk.CTkButton(
            actions_box,
            text="+ Add Files",
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=COLOR_PRIMARY,
            hover_color=COLOR_PRIMARY_HOVER,
            command=self._ui_add_files,
            width=100,
        )
        btn_add_files.pack(side="left", padx=4)

        btn_add_dir = ctk.CTkButton(
            actions_box,
            text="+ Add Folder",
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=COLOR_CARD_ALT,
            hover_color=COLOR_PRIMARY,
            command=self._ui_add_directory,
            width=100,
        )
        btn_add_dir.pack(side="left", padx=4)

        # Settings & About Buttons
        btn_settings = ctk.CTkButton(
            actions_box,
            text="Settings",
            font=ctk.CTkFont(size=12),
            fg_color=COLOR_CARD_ALT,
            hover_color=COLOR_PRIMARY,
            command=self._ui_open_settings,
            width=70,
        )
        btn_settings.pack(side="left", padx=3)

        btn_about = ctk.CTkButton(
            actions_box,
            text="About",
            font=ctk.CTkFont(size=12),
            fg_color=COLOR_CARD_ALT,
            hover_color=COLOR_PRIMARY,
            command=self._ui_open_about,
            width=60,
        )
        btn_about.pack(side="left", padx=3)

    def _build_tabs_section(self) -> None:
        self.tabview = ctk.CTkTabview(
            self,
            fg_color=COLOR_CARD_BG,
            segmented_button_fg_color=COLOR_CARD_ALT,
            segmented_button_selected_color=COLOR_PRIMARY,
            segmented_button_selected_hover_color=COLOR_PRIMARY_HOVER,
            corner_radius=8,
        )
        self.tabview.grid(row=1, column=0, padx=15, pady=4, sticky="nsew")

        # Tab 1: Conversion Queue
        self.tab_queue = self.tabview.add("Conversion Queue")
        self.tab_queue.grid_columnconfigure(0, weight=1)
        self.tab_queue.grid_rowconfigure(1, weight=1)

        # Header Row for Queue Table
        header_row = ctk.CTkFrame(self.tab_queue, fg_color=COLOR_CARD_ALT, corner_radius=6, height=28)
        header_row.grid(row=0, column=0, padx=10, pady=(6, 4), sticky="ew")
        header_row.grid_columnconfigure(0, weight=3)
        header_row.grid_columnconfigure(1, weight=1)
        header_row.grid_columnconfigure(2, weight=3)
        header_row.grid_columnconfigure(3, weight=1)

        ctk.CTkLabel(header_row, text="Source Document", font=ctk.CTkFont(size=11, weight="bold"), text_color=COLOR_TEXT_MUTED, anchor="w").grid(row=0, column=0, padx=10, pady=4, sticky="w")
        ctk.CTkLabel(header_row, text="Format", font=ctk.CTkFont(size=11, weight="bold"), text_color=COLOR_TEXT_MUTED).grid(row=0, column=1, padx=5, pady=4)
        ctk.CTkLabel(header_row, text="Target Output PDF", font=ctk.CTkFont(size=11, weight="bold"), text_color=COLOR_TEXT_MUTED, anchor="w").grid(row=0, column=2, padx=10, pady=4, sticky="w")
        ctk.CTkLabel(header_row, text="Status", font=ctk.CTkFont(size=11, weight="bold"), text_color=COLOR_TEXT_MUTED).grid(row=0, column=3, padx=10, pady=4)

        # Scrollable File Queue View
        self.scroll_queue = ctk.CTkScrollableFrame(
            self.tab_queue,
            fg_color="transparent",
            corner_radius=0,
        )
        self.scroll_queue.grid(row=1, column=0, padx=10, pady=(0, 6), sticky="nsew")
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
        self.scroll_history.grid(row=0, column=0, padx=10, pady=6, sticky="nsew")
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
                font=ctk.CTkFont(size=12),
                text_color=COLOR_TEXT_MUTED,
            )
            lbl_empty.pack(pady=30)
            return

        for h in history_items[:20]:
            card = ctk.CTkFrame(self.scroll_history, fg_color=COLOR_CARD_ALT, corner_radius=6)
            card.pack(fill="x", expand=True, pady=3)
            card.grid_columnconfigure(0, weight=3)
            card.grid_columnconfigure(1, weight=1)
            card.grid_columnconfigure(2, weight=1)

            lbl_n = ctk.CTkLabel(card, text=h.source_name, font=ctk.CTkFont(size=11, weight="bold"), text_color=COLOR_TEXT_MAIN, anchor="w")
            lbl_n.grid(row=0, column=0, padx=10, pady=6, sticky="w")

            lbl_e = ctk.CTkLabel(card, text=h.engine_used or "Engine N/A", font=ctk.CTkFont(size=10), text_color=COLOR_TEXT_MUTED)
            lbl_e.grid(row=0, column=1, padx=5, pady=6)

            status_color = COLOR_SUCCESS if h.status == "COMPLETED" else COLOR_DANGER
            lbl_s = ctk.CTkLabel(card, text=h.status, font=ctk.CTkFont(size=10, weight="bold"), fg_color=status_color, text_color="#FFFFFF", corner_radius=4, width=80)
            lbl_s.grid(row=0, column=2, padx=10, pady=6)

    def _build_progress_dashboard(self) -> None:
        dash_frame = ctk.CTkFrame(self, fg_color=COLOR_CARD_BG, corner_radius=8)
        dash_frame.grid(row=2, column=0, padx=15, pady=4, sticky="ew")
        dash_frame.grid_columnconfigure(0, weight=1)

        # Row 1: Current Converting Filename
        self.lbl_current_file = ctk.CTkLabel(
            dash_frame,
            text="Ready to convert documents.",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=COLOR_TEXT_MAIN,
            anchor="w",
        )
        self.lbl_current_file.grid(row=0, column=0, padx=15, pady=(8, 4), sticky="w")

        # Row 2: Progress Bar
        self.progress_bar = ctk.CTkProgressBar(
            dash_frame,
            orientation="horizontal",
            mode="determinate",
            progress_color=COLOR_PRIMARY,
            fg_color=COLOR_CARD_ALT,
            height=12,
        )
        self.progress_bar.set(0.0)
        self.progress_bar.grid(row=1, column=0, padx=15, pady=4, sticky="ew")

        # Row 3: Metrics Grid (Completed, Remaining, Percentage, ETA)
        metrics_box = ctk.CTkFrame(dash_frame, fg_color="transparent")
        metrics_box.grid(row=2, column=0, padx=15, pady=(4, 8), sticky="ew")
        for i in range(4):
            metrics_box.grid_columnconfigure(i, weight=1)

        self.lbl_completed = self._create_metric_card(metrics_box, "Completed", "0 / 0", 0)
        self.lbl_remaining = self._create_metric_card(metrics_box, "Remaining", "0", 1)
        self.lbl_percentage = self._create_metric_card(metrics_box, "Progress", "0.0%", 2)
        self.lbl_eta = self._create_metric_card(metrics_box, "Estimated Time (ETA)", "00:00:00", 3)

    def _create_metric_card(self, parent: ctk.CTkFrame, title: str, default_val: str, col: int) -> ctk.CTkLabel:
        card = ctk.CTkFrame(parent, fg_color=COLOR_CARD_ALT, corner_radius=6)
        card.grid(row=0, column=col, padx=4, pady=2, sticky="ew")

        lbl_t = ctk.CTkLabel(card, text=title, font=ctk.CTkFont(size=10), text_color=COLOR_TEXT_MUTED)
        lbl_t.pack(pady=(4, 0))

        lbl_val = ctk.CTkLabel(card, text=default_val, font=ctk.CTkFont(size=13, weight="bold"), text_color=COLOR_TEXT_MAIN)
        lbl_val.pack(pady=(0, 4))
        return lbl_val

    def _build_action_bar(self) -> None:
        action_frame = ctk.CTkFrame(self, fg_color=COLOR_CARD_BG, corner_radius=8)
        action_frame.grid(row=3, column=0, padx=15, pady=4, sticky="ew")
        action_frame.grid_columnconfigure(0, weight=1)
        action_frame.grid_columnconfigure(1, weight=0)

        # Left Actions
        left_box = ctk.CTkFrame(action_frame, fg_color="transparent")
        left_box.grid(row=0, column=0, padx=10, pady=6, sticky="w")

        self.btn_start = ctk.CTkButton(
            left_box,
            text="Start Conversion",
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=COLOR_SUCCESS,
            hover_color="#7AA2F7",
            text_color="#15161E",
            command=self._ui_start_conversion,
            width=140,
        )
        self.btn_start.pack(side="left", padx=4)

        self.btn_cancel = ctk.CTkButton(
            left_box,
            text="Cancel",
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=COLOR_DANGER,
            hover_color="#F7768E",
            command=self._ui_cancel_conversion,
            state="disabled",
            width=90,
        )
        self.btn_cancel.pack(side="left", padx=4)

        self.btn_retry = ctk.CTkButton(
            left_box,
            text="Retry Failed",
            font=ctk.CTkFont(size=12),
            fg_color=COLOR_CARD_ALT,
            hover_color=COLOR_PRIMARY,
            command=self._ui_retry_failed,
            width=100,
        )
        self.btn_retry.pack(side="left", padx=4)

        self.btn_clear = ctk.CTkButton(
            left_box,
            text="Clear Queue",
            font=ctk.CTkFont(size=12),
            fg_color=COLOR_CARD_ALT,
            hover_color=COLOR_DANGER,
            command=self._ui_clear_queue,
            width=100,
        )
        self.btn_clear.pack(side="left", padx=4)

        # Right Action: Open Output Folder
        right_box = ctk.CTkFrame(action_frame, fg_color="transparent")
        right_box.grid(row=0, column=1, padx=10, pady=6, sticky="e")

        self.btn_open_folder = ctk.CTkButton(
            right_box,
            text="Open Output Folder",
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=COLOR_PRIMARY,
            hover_color=COLOR_PRIMARY_HOVER,
            command=self._ui_open_output_folder,
            width=150,
        )
        self.btn_open_folder.pack(side="right", padx=4)

    def _build_log_terminal(self) -> None:
        log_frame = ctk.CTkFrame(self, fg_color=COLOR_CARD_BG, corner_radius=8)
        log_frame.grid(row=4, column=0, padx=15, pady=(4, 15), sticky="nsew")
        log_frame.grid_columnconfigure(0, weight=1)
        log_frame.grid_rowconfigure(1, weight=1)

        # Header Row with Copy Errors button
        log_header = ctk.CTkFrame(log_frame, fg_color="transparent")
        log_header.grid(row=0, column=0, padx=10, pady=(6, 2), sticky="ew")
        log_header.grid_columnconfigure(0, weight=1)
        log_header.grid_columnconfigure(1, weight=0)

        lbl_log_title = ctk.CTkLabel(
            log_header,
            text="Application Log Terminal",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=COLOR_TEXT_MUTED,
        )
        lbl_log_title.grid(row=0, column=0, sticky="w")

        btn_copy_errors = ctk.CTkButton(
            log_header,
            text="Copy Errors",
            font=ctk.CTkFont(size=11),
            fg_color=COLOR_CARD_ALT,
            hover_color=COLOR_PRIMARY,
            command=self._ui_copy_errors,
            width=100,
            height=24,
        )
        btn_copy_errors.grid(row=0, column=1, sticky="e")

        # Read-only Log Textbox
        self.txt_log = ctk.CTkTextbox(
            log_frame,
            font=ctk.CTkFont(family="Consolas", size=11),
            fg_color=COLOR_CARD_ALT,
            text_color=COLOR_TEXT_MAIN,
            corner_radius=6,
            wrap="word",
        )
        self.txt_log.grid(row=1, column=0, padx=10, pady=(0, 8), sticky="nsew")

    # Controller UI Bindings & File Addition
    def _ui_add_files(self) -> None:
        file_paths = ctk.filedialog.askopenfilenames(
            title="Select Office Documents to Convert",
            filetypes=[
                ("All Supported Documents", "*.doc *.docx *.docm *.ppt *.pptx *.pps *.ppsx *.xls *.xlsx *.xlsm *.odt *.ods *.odp *.rtf"),
                ("Word Documents", "*.doc *.docx *.docm"),
                ("PowerPoint Presentations", "*.ppt *.pptx *.pps *.ppsx"),
                ("Excel Spreadsheets", "*.xls *.xlsx *.xlsm"),
            ],
        )
        if file_paths:
            self.controller.add_files(list(file_paths))
            self._sync_queue_table()

    def _ui_add_directory(self) -> None:
        dir_path = ctk.filedialog.askdirectory(title="Select Folder containing Office Documents")
        if dir_path:
            self.controller.add_directory(dir_path)
            self._sync_queue_table()

    def _ui_open_settings(self) -> None:
        SettingsWindow(self, self.controller, on_save_callback=self._sync_queue_table)

    def _ui_open_about(self) -> None:
        AboutDialog(self, self.controller)

    def _ui_start_conversion(self) -> None:
        if not self.controller.queue_manager.items:
            return

        self.btn_start.configure(state="disabled")
        self.btn_cancel.configure(state="normal")
        self.btn_clear.configure(state="disabled")
        self.controller.start_conversion()

    def _ui_cancel_conversion(self) -> None:
        self.controller.cancel_conversion()
        self.btn_cancel.configure(state="disabled")

    def _ui_retry_failed(self) -> None:
        retried = self.controller.retry_failed()
        if retried:
            self._sync_queue_table()

    def _ui_clear_queue(self) -> None:
        self.controller.clear_queue()
        self._sync_queue_table()
        self.progress_bar.set(0.0)
        self.lbl_current_file.configure(text="Ready to convert documents.")
        self._update_metrics(ProgressInfo(0, 0, 0, 0, 0, 0, 0.0, 0.0, 0.0))

    def _ui_open_output_folder(self) -> None:
        self.controller.open_output_folder()

    def _ui_copy_errors(self) -> None:
        error_text = self.controller.copy_errors_to_clipboard()
        self.clipboard_clear()
        self.clipboard_append(error_text)
        logger.info("Error logs copied to system clipboard.")

    # Table & Callback Handlers
    def _sync_queue_table(self) -> None:
        items = self.controller.queue_manager.items
        existing_ids = set(self.row_widgets.keys())
        current_ids = {item.id for item in items}

        for old_id in existing_ids - current_ids:
            row = self.row_widgets.pop(old_id)
            row.destroy()

        for item in items:
            if item.id in self.row_widgets:
                self.row_widgets[item.id].update_item(item)
            else:
                row = QueueRowWidget(self.scroll_queue, item)
                row.pack(fill="x", expand=True, pady=3)
                self.row_widgets[item.id] = row

        progress = self.controller.queue_manager.calculate_progress()
        self._update_metrics(progress)
        self._refresh_history_tab()

    def _on_progress_update(self, progress: ProgressInfo) -> None:
        self.after(0, self._apply_progress_update, progress)

    def _apply_progress_update(self, progress: ProgressInfo) -> None:
        try:
            if not self.winfo_exists():
                return
            self.progress_bar.set(progress.percentage / 100.0)
            self._update_metrics(progress)

            if progress.current_file:
                self.lbl_current_file.configure(text=f"Converting: {progress.current_file.name}")
            elif progress.processed_items == progress.total_items and progress.total_items > 0:
                self.lbl_current_file.configure(text="Batch conversion completed.")
        except Exception:
            pass

    def _update_metrics(self, progress: ProgressInfo) -> None:
        try:
            if not self.winfo_exists():
                return
            self.lbl_completed.configure(text=f"{progress.completed_items} / {progress.total_items}")
            remaining = max(0, progress.total_items - progress.processed_items)
            self.lbl_remaining.configure(text=str(remaining))
            self.lbl_percentage.configure(text=f"{progress.percentage:.1f}%")

            eta_sec = int(math.ceil(progress.eta_seconds))
            hours = eta_sec // 3600
            minutes = (eta_sec % 3600) // 60
            seconds = eta_sec % 60
            self.lbl_eta.configure(text=f"{hours:02d}:{minutes:02d}:{seconds:02d}")
        except Exception:
            pass

    def _on_item_complete(self, item: QueueItem) -> None:
        self.after(0, self._apply_item_complete, item)

    def _apply_item_complete(self, item: QueueItem) -> None:
        try:
            if not self.winfo_exists():
                return
            if item.id in self.row_widgets:
                self.row_widgets[item.id].update_item(item)
        except Exception:
            pass

    def _on_queue_complete(self, summary: QueueSummary) -> None:
        self.after(0, self._apply_queue_complete, summary)

    def _apply_queue_complete(self, summary: QueueSummary) -> None:
        try:
            if not self.winfo_exists():
                return
            self.btn_start.configure(state="normal")
            self.btn_cancel.configure(state="disabled")
            self.btn_clear.configure(state="normal")
            self.lbl_current_file.configure(text=f"Conversion complete! ({summary.completed_items}/{summary.total_items} succeeded)")
            self._sync_queue_table()

            # Toast Notification
            toast_msg = f"{summary.completed_items} of {summary.total_items} documents converted to PDF."
            toast = ToastNotification(
                master=self,
                title="Batch Conversion Finished",
                message=toast_msg,
                on_action=self._ui_open_output_folder,
                action_text="Open Folder",
            )
            toast.show()

            # Auto-open output folder if enabled in user preferences
            if self.controller.context and self.controller.context.settings:
                if self.controller.context.settings.open_pdf_after_conversion:
                    self._ui_open_output_folder()
        except Exception:
            pass

    def _on_log_message(self, message: str) -> None:
        self.after(0, self._append_log, message)

    def _append_log(self, message: str) -> None:
        try:
            if not self.winfo_exists():
                return
            self.txt_log.insert("end", message + "\n")
            self.txt_log.see("end")
        except Exception:
            pass

    def run(self) -> int:
        """Start the CustomTkinter GUI main loop."""
        logger.info(f"Launching window titled '{self.title()}' (CustomTkinter Engine)...")
        self.mainloop()
        return AppConstants.EXIT_SUCCESS
