"""Settings window. Editing the replacement list writes the TOML file, and the
running app picks the change up one second later, no restart."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from . import LANGUAGES, paths
from .config import Rule, Settings, save_rules
from .replace import Replacer

RULE_COLUMNS = ("source", "target", "case", "whole")


class RuleDialog(tk.Toplevel):
    def __init__(self, master: tk.Misc, rule: Rule | None = None) -> None:
        super().__init__(master)
        self.title("Edit rule" if rule else "Add rule")
        self.resizable(False, False)
        self.result: Rule | None = None

        self.source = tk.StringVar(value=rule.source if rule else "")
        self.target = tk.StringVar(value=rule.target if rule else "")
        self.case = tk.BooleanVar(value=rule.case_sensitive if rule else False)
        self.whole = tk.BooleanVar(value=rule.whole_words if rule else True)

        rows = [
            ("Spoken or wrong text", ttk.Entry(self, textvariable=self.source, width=38)),
            ("Replace with", ttk.Entry(self, textvariable=self.target, width=38)),
        ]
        for index, (label, widget) in enumerate(rows):
            ttk.Label(self, text=label).grid(row=index, column=0, sticky="w", padx=8, pady=4)
            widget.grid(row=index, column=1, padx=8, pady=4)
        ttk.Checkbutton(self, text="Case sensitive", variable=self.case).grid(
            row=2, column=1, sticky="w", padx=8
        )
        ttk.Checkbutton(self, text="Whole words only", variable=self.whole).grid(
            row=3, column=1, sticky="w", padx=8
        )
        buttons = ttk.Frame(self)
        buttons.grid(row=4, column=0, columnspan=2, pady=8)
        ttk.Button(buttons, text="Save", command=self._save).pack(side="left", padx=4)
        ttk.Button(buttons, text="Cancel", command=self.destroy).pack(side="left", padx=4)

        self.bind("<Return>", lambda _event: self._save())
        self.bind("<Escape>", lambda _event: self.destroy())
        self.grab_set()

    def _save(self) -> None:
        if not self.source.get().strip():
            messagebox.showwarning("Missing text", "The left side cannot be empty.", parent=self)
            return
        self.result = Rule(
            source=self.source.get().strip(),
            target=self.target.get(),
            case_sensitive=self.case.get(),
            whole_words=self.whole.get(),
        )
        self.destroy()


class SettingsWindow(ttk.Frame):
    def __init__(self, master: tk.Tk) -> None:
        super().__init__(master, padding=10)
        self.pack(fill="both", expand=True)
        self.master.title("v2t settings")
        self.settings = Settings.load()
        self.rules: list[Rule] = list(self.settings.rules)

        self._build_rules()
        self._build_options()
        self._refresh_rules()

    # ---- replacement rules -------------------------------------------

    def _build_rules(self) -> None:
        frame = ttk.LabelFrame(self, text="Replacement list (applies live, no restart)", padding=8)
        frame.pack(side="left", fill="both", expand=True)

        self.tree = ttk.Treeview(frame, columns=RULE_COLUMNS, show="headings", height=14)
        headings = {
            "source": ("Spoken or wrong", 180),
            "target": ("Replace with", 180),
            "case": ("Case", 60),
            "whole": ("Whole words", 90),
        }
        for column, (label, width) in headings.items():
            self.tree.heading(column, text=label)
            self.tree.column(column, width=width, anchor="w")
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<Double-1>", lambda _event: self._edit())

        buttons = ttk.Frame(frame)
        buttons.pack(fill="x", pady=(8, 0))
        ttk.Button(buttons, text="Add", command=self._add).pack(side="left")
        ttk.Button(buttons, text="Edit", command=self._edit).pack(side="left", padx=4)
        ttk.Button(buttons, text="Delete", command=self._delete).pack(side="left")
        ttk.Button(buttons, text="Save", command=self._save_rules).pack(side="right")

        self.status = ttk.Label(frame, text=f"file: {paths.replacements_file()}", foreground="#555")
        self.status.pack(fill="x", pady=(6, 0))

    def _refresh_rules(self, select: int | None = None) -> None:
        self.tree.delete(*self.tree.get_children())
        for rule in self.rules:
            self.tree.insert(
                "",
                "end",
                values=(rule.source, rule.target, "yes" if rule.case_sensitive else "", "yes" if rule.whole_words else "no"),
            )
        children = self.tree.get_children()
        if children and select is not None and 0 <= select < len(children):
            self.tree.selection_set(children[select])

    def _selected(self) -> int | None:
        selection = self.tree.selection()
        return self.tree.index(selection[0]) if selection else None

    def _add(self) -> None:
        dialog = RuleDialog(self)
        self.wait_window(dialog)
        if dialog.result:
            self.rules.append(dialog.result)
            self._refresh_rules(len(self.rules) - 1)

    def _edit(self) -> None:
        index = self._selected()
        if index is None:
            return
        dialog = RuleDialog(self, self.rules[index])
        self.wait_window(dialog)
        if dialog.result:
            self.rules[index] = dialog.result
            self._refresh_rules(index)

    def _delete(self) -> None:
        index = self._selected()
        if index is None:
            return
        del self.rules[index]
        self._refresh_rules()

    def _save_rules(self) -> None:
        path = save_rules(self.rules)
        self.status.config(text=f"saved {len(self.rules)} rules to {path}")

    # ---- engine options ----------------------------------------------

    def _build_options(self) -> None:
        frame = ttk.LabelFrame(self, text="Engine", padding=8)
        frame.pack(side="left", fill="y", padx=(10, 0))
        settings = self.settings

        self.language = tk.StringVar(value=settings.language or "auto")
        self.mode = tk.StringVar(value=settings.transcript_mode)
        self.hotkey = tk.StringVar(value=settings.hotkey)
        self.key_mode = tk.StringVar(value=settings.mode)
        self.output = tk.StringVar(value=settings.output)
        self.silence = tk.DoubleVar(value=settings.silence_db)
        self.preview = tk.BooleanVar(value=settings.preview)

        row = 0
        ttk.Label(frame, text="Language").grid(row=row, column=0, sticky="w", pady=3)
        ttk.Combobox(
            frame, textvariable=self.language, values=["auto", *LANGUAGES], width=10, state="readonly"
        ).grid(row=row, column=1, sticky="w")
        row += 1
        ttk.Label(frame, text="Transcript").grid(row=row, column=0, sticky="w", pady=3)
        ttk.Combobox(
            frame, textvariable=self.mode, values=["clean", "verbatim"], width=10, state="readonly"
        ).grid(row=row, column=1, sticky="w")
        row += 1
        ttk.Label(frame, text="Hotkey").grid(row=row, column=0, sticky="w", pady=3)
        ttk.Entry(frame, textvariable=self.hotkey, width=20).grid(row=row, column=1, sticky="w")
        row += 1
        ttk.Label(frame, text="Key mode").grid(row=row, column=0, sticky="w", pady=3)
        ttk.Combobox(
            frame, textvariable=self.key_mode, values=["toggle", "push_to_talk"], width=14, state="readonly"
        ).grid(row=row, column=1, sticky="w")
        row += 1
        ttk.Label(frame, text="Output").grid(row=row, column=0, sticky="w", pady=3)
        ttk.Combobox(
            frame, textvariable=self.output, values=["type", "clipboard"], width=10, state="readonly"
        ).grid(row=row, column=1, sticky="w")
        row += 1
        ttk.Label(frame, text="Silence dB").grid(row=row, column=0, sticky="w", pady=3)
        ttk.Spinbox(frame, textvariable=self.silence, from_=-70, to=-20, increment=1, width=6).grid(
            row=row, column=1, sticky="w"
        )
        row += 1
        ttk.Checkbutton(frame, text="Live preview window", variable=self.preview).grid(
            row=row, column=0, columnspan=2, sticky="w", pady=3
        )
        row += 1

        ttk.Button(frame, text="Save engine settings", command=self._save_options).grid(
            row=row, column=0, columnspan=2, pady=(10, 4), sticky="ew"
        )
        row += 1
        ttk.Label(frame, text="Hotkey and model changes apply after restart.", foreground="#555").grid(
            row=row, column=0, columnspan=2, sticky="w"
        )
        row += 1

        test = ttk.LabelFrame(frame, text="Test the rules", padding=6)
        test.grid(row=row, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        self.test_in = tk.StringVar()
        ttk.Entry(test, textvariable=self.test_in, width=32).pack(fill="x")
        self.test_out = tk.StringVar()
        ttk.Label(test, textvariable=self.test_out, wraplength=260).pack(fill="x", pady=(4, 0))
        ttk.Button(test, text="Apply", command=self._test).pack(anchor="e", pady=(4, 0))

    def _save_options(self) -> None:
        settings = Settings.load()
        settings.language = None if self.language.get() == "auto" else self.language.get()
        settings.transcript_mode = self.mode.get()
        settings.hotkey = self.hotkey.get()
        settings.mode = self.key_mode.get()
        settings.output = self.output.get()
        settings.silence_db = float(self.silence.get())
        settings.preview = bool(self.preview.get())
        settings.rules = self.rules
        settings.save()
        messagebox.showinfo("Saved", f"Wrote {paths.config_file()}")

    def _test(self) -> None:
        self.test_out.set(Replacer.from_rules(self.rules).apply(self.test_in.get()))


def main() -> int:
    try:
        root = tk.Tk()
    except tk.TclError as error:
        print(f"no display for the settings window: {error}")
        print(f"edit {paths.config_file()} and {paths.replacements_file()} directly instead")
        return 1
    SettingsWindow(root)
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
