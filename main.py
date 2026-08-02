"""Application entry point for ShellPDF.

Supports:
- Desktop GUI launch
- Single-instance IPC enforcement (forwards files to running instance)
- Headless batch conversion
- Position file arguments & drag-and-drop
- Wildcard glob expansion (*.pptx, folder/*)
- Context menu registration flags (--register-context-menu, --unregister-context-menu)
"""

from __future__ import annotations

import argparse
import glob
import os
import sys
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.application import Application
from app.single_instance import SingleInstanceIPC
from core.constants import AppConstants
from core.logger import get_logger
from registry.context_menu import WindowsRegistryManager

logger = get_logger(__name__)


def resolve_file_inputs(input_patterns: list[str]) -> list[Path]:
    """Resolve file patterns, directories, and wildcards (*.pptx, folder/*) to concrete file paths."""
    resolved_paths: list[Path] = []

    for pattern in input_patterns:
        p = Path(pattern)
        if p.is_file():
            resolved_paths.append(p.resolve())
            continue
        elif p.is_dir():
            for root, _, files in os.walk(p):
                for f_name in files:
                    resolved_paths.append((Path(root) / f_name).resolve())
            continue

        # Try glob expansion (*.pptx, folder/*)
        glob_matches = glob.glob(pattern, recursive=True)
        for match in glob_matches:
            match_p = Path(match)
            if match_p.is_file():
                resolved_paths.append(match_p.resolve())
            elif match_p.is_dir():
                for root, _, files in os.walk(match_p):
                    for f_name in files:
                        resolved_paths.append((Path(root) / f_name).resolve())

    # Filter duplicates while preserving order
    unique_paths: list[Path] = []
    seen: set[Path] = set()
    for path in resolved_paths:
        if path not in seen:
            seen.add(path)
            unique_paths.append(path)

    return unique_paths


def main() -> int:
    """Primary application entry point."""
    parser = argparse.ArgumentParser(
        description="ShellPDF - Office Document to PDF Batch Converter Application"
    )
    parser.add_argument(
        "files",
        nargs="*",
        help="Input files, directories, or wildcard patterns (*.pptx, folder/*) to convert or drag-and-drop onto ShellPDF.",
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Run application in headless mode without displaying the GUI window.",
    )
    parser.add_argument(
        "--config",
        type=str,
        default=None,
        help="Custom configuration JSON file path.",
    )
    parser.add_argument(
        "--register-context-menu",
        action="store_true",
        help="Register ShellPDF right-click context menu entries in Windows Explorer.",
    )
    parser.add_argument(
        "--unregister-context-menu",
        action="store_true",
        help="Remove ShellPDF right-click context menu entries from Windows Explorer.",
    )

    args = parser.parse_args()

    # Handle Context Menu Registration CLI commands
    if args.register_context_menu:
        reg_mgr = WindowsRegistryManager()
        success = reg_mgr.register_context_menu()
        return AppConstants.EXIT_SUCCESS if success else AppConstants.EXIT_ERROR

    if args.unregister_context_menu:
        reg_mgr = WindowsRegistryManager()
        success = reg_mgr.unregister_context_menu()
        return AppConstants.EXIT_SUCCESS if success else AppConstants.EXIT_ERROR

    # Resolve positional file arguments / drag-and-drop inputs
    input_files: list[Path] = resolve_file_inputs(args.files) if args.files else []

    # Single-Instance Enforcement (only in GUI mode)
    if not args.headless:
        ipc = SingleInstanceIPC()
        if ipc.try_forward_to_existing_instance(input_files):
            # Files were forwarded to the already running primary instance. Exit cleanly.
            return AppConstants.EXIT_SUCCESS

    config_path = Path(args.config) if args.config else None
    app = Application(config_path=config_path)
    app.initialize()

    if input_files:
        logger.info(f"Resolved {len(input_files)} file inputs from CLI/drag-and-drop.")

    if args.headless:
        if input_files:
            from office.queue_manager import ConversionQueueManager

            qm = ConversionQueueManager()
            qm.add_files(input_files)
            summary = qm.start(block=True)
            logger.info(
                f"Headless CLI conversion complete: {summary.completed_items}/{summary.total_items} succeeded."
            )
            return AppConstants.EXIT_SUCCESS if summary.failed_items == 0 else AppConstants.EXIT_ERROR

        logger.info("Headless mode requested without files. Exiting.")
        return AppConstants.EXIT_SUCCESS

    # Launch GUI with input files if provided
    from gui.window import MainWindow

    window = MainWindow(title=app.context.metadata.name, context=app.context)

    # Start IPC server to listen for file inputs from secondary instances
    ipc_server = SingleInstanceIPC(
        on_files_received=lambda files: window.after(0, window.load_initial_files, files)
    )
    ipc_server.start_server()

    if input_files:
        window.load_initial_files(input_files)

    try:
        return window.run()
    finally:
        ipc_server.stop_server()


if __name__ == "__main__":
    sys.exit(main())
