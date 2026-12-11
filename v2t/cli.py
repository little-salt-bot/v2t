"""Command line entry point."""

from __future__ import annotations

import argparse
import sys

from . import __version__, paths
from .config import Settings, default_config_toml
from .replace import Replacer


def _ensure_config() -> None:
    path = paths.config_file()
    if not path.exists():
        path.write_text(default_config_toml(), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="v2t", description="Live local dictation")
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command")

    run = sub.add_parser("run", help="start listening")
    run.add_argument("--stdout", action="store_true", help="print the text instead of typing it")
    run.add_argument("--no-preview", action="store_true", help="do not open the preview strip")
    sub.add_parser("settings", help="open the settings window")
    sub.add_parser("devices", help="list input devices")
    sub.add_parser("paths", help="show file locations")
    sub.add_parser("doctor", help="check audio, keyboard, model and config")

    replace = sub.add_parser("replace", help="apply the rules to stdin")
    replace.add_argument("--file", help="apply the rules to a file")

    args = parser.parse_args(argv)
    _ensure_config()

    if args.command == "run":
        from .app import App

        settings = Settings.load()
        if args.stdout:
            settings.output = "stdout"
        if args.no_preview:
            settings.preview = False

        ui = None
        if settings.preview:
            from .overlay import Overlay

            ui = Overlay()

        # In stdout mode keep stdout clean for the text, send the chatter to stderr.
        log = (lambda message: print(message, file=sys.stderr, flush=True)) if settings.output == "stdout" else print
        App(settings, log=log, ui=ui).run()
        return 0
    if args.command == "settings":
        from .settings import main as settings_main

        return settings_main()
    if args.command == "devices":
        from .audio import list_devices

        print(list_devices())
        return 0
    if args.command == "doctor":
        from .doctor import main as doctor_main

        return doctor_main()
    if args.command == "paths":
        print(f"config:       {paths.config_file()}")
        print(f"replacements: {paths.replacements_file()}")
        print(f"data:         {paths.data_dir()}")
        return 0
    if args.command == "replace":
        settings = Settings.load()
        text = open(args.file, encoding="utf-8").read() if args.file else sys.stdin.read()
        print(Replacer.from_rules(settings.rules).apply(text), end="")
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
