import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, scrolledtext, ttk

from i18n import SUPPORTED_LANGUAGES, Translator
from repair import repair_save_file

DEFAULT_SAVE_DIRS = [
    Path.home() / "Saved Games" / "Theocracy" / "save",
    Path(r"C:\Program Files\Theocracy\save"),
    Path(r"C:\Program Files (x86)\Theocracy\save"),
]


def find_initial_directory() -> Path:
    for candidate in DEFAULT_SAVE_DIRS:
        if candidate.is_dir():
            return candidate
    return Path.cwd()


def read_save_title(file_path: Path, fallback: str) -> str:
    try:
        with file_path.open("rb") as f:
            header = f.read(256)
        null_idx = header.find(b"\x00")
        if null_idx > 0:
            title = header[:null_idx].decode("latin-1", errors="replace").strip()
            if title:
                return title
    except OSError:
        pass
    return fallback


class SaveRepairApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.i18n = Translator()  # Auto-detects system language on startup
        self.root.geometry("760x540")
        self.root.minsize(580, 440)

        self.current_dir: Path = find_initial_directory()
        self.listed_files: list[Path] = []

        # Map native display names ("Čeština") <-> ISO codes ("cs")
        self._name_to_code = {name: code for code, name in SUPPORTED_LANGUAGES.items()}

        self._build_ui()
        self._apply_translations()
        self.load_directory(self.current_dir)

    def _build_ui(self) -> None:
        # --- 1. Top Bar: Directory Picker + Language Switcher ---
        top_frame = tk.Frame(self.root, padx=10, pady=10)
        top_frame.pack(fill=tk.X)

        self.select_btn = tk.Button(top_frame, command=self.on_select_folder)
        self.select_btn.pack(side=tk.LEFT)

        self.dir_var = tk.StringVar(value=str(self.current_dir))
        dir_label = tk.Label(
            top_frame, textvariable=self.dir_var, anchor="w", padx=10, fg="#333333"
        )
        dir_label.pack(side=tk.LEFT, fill=tk.X, expand=True)

        # Language selector on the right
        self.lang_var = tk.StringVar(value=SUPPORTED_LANGUAGES[self.i18n.lang])
        lang_combo = ttk.Combobox(
            top_frame,
            textvariable=self.lang_var,
            values=list(SUPPORTED_LANGUAGES.values()),
            state="readonly",
            width=12,
        )
        lang_combo.pack(side=tk.RIGHT)
        lang_combo.bind("<<ComboboxSelected>>", self.on_language_changed)

        self.lang_label = tk.Label(top_frame, padx=6)
        self.lang_label.pack(side=tk.RIGHT)

        # --- 2. Middle Section: Save Listbox + Scrollbar ---
        list_frame = tk.Frame(self.root, padx=10)
        list_frame.pack(fill=tk.BOTH, expand=True)

        self.list_header_label = tk.Label(list_frame)
        self.list_header_label.pack(anchor="w")

        list_container = tk.Frame(list_frame)
        list_container.pack(fill=tk.BOTH, expand=True, pady=(4, 0))

        scrollbar = tk.Scrollbar(list_container, orient=tk.VERTICAL)
        self.file_listbox = tk.Listbox(
            list_container,
            yscrollcommand=scrollbar.set,
            selectmode=tk.SINGLE,
            font=("Consolas", 10),
        )
        scrollbar.config(command=self.file_listbox.yview)

        self.file_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # --- 3. Action Bar: Repair & Refresh Buttons ---
        action_frame = tk.Frame(self.root, padx=10, pady=8)
        action_frame.pack(fill=tk.X)

        self.repair_btn = tk.Button(
            action_frame,
            command=self.on_repair_selected,
            bg="#2e7d32",
            fg="white",
            padx=12,
            pady=4,
        )
        self.repair_btn.pack(side=tk.LEFT)

        self.refresh_btn = tk.Button(
            action_frame,
            command=lambda: self.load_directory(self.current_dir),
            padx=10,
            pady=4,
        )
        self.refresh_btn.pack(side=tk.LEFT, padx=(8, 0))

        # --- 4. Bottom Log Output ---
        log_frame = tk.Frame(self.root, padx=10)
        log_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        self.report_header_label = tk.Label(log_frame)
        self.report_header_label.pack(anchor="w")

        self.log_box = scrolledtext.ScrolledText(
            log_frame, height=10, state=tk.DISABLED, font=("Consolas", 9)
        )
        self.log_box.pack(fill=tk.BOTH, expand=True, pady=(4, 0))

    def _apply_translations(self) -> None:
        """Updates all static UI labels and button texts to the active language."""
        t = self.i18n.t
        self.root.title(t("window_title"))
        self.lang_label.config(text=t("language_label"))
        self.select_btn.config(text=t("select_folder_btn"))
        self.list_header_label.config(text=t("list_header"))
        self.repair_btn.config(text=t("repair_btn"))
        self.refresh_btn.config(text=t("refresh_btn"))
        self.report_header_label.config(text=t("report_header"))

    def on_language_changed(self, _event: tk.Event) -> None:  # type: ignore[type-arg]
        selected_name = self.lang_var.get()
        code = self._name_to_code.get(selected_name, "en")
        self.i18n.set_language(code)
        self._apply_translations()
        self.load_directory(self.current_dir)

    def load_directory(self, folder: Path) -> None:
        t = self.i18n.t
        self.current_dir = folder
        self.dir_var.set(str(folder.resolve()))

        # Preserve current selection index if refreshing the same directory
        prev_selection = self.file_listbox.curselection()
        prev_idx = prev_selection[0] if prev_selection else None

        self.file_listbox.delete(0, tk.END)
        self.listed_files.clear()

        try:
            tsg_files = sorted(
                (
                    p
                    for p in folder.iterdir()
                    if p.is_file() and p.suffix.lower() == ".tsg"
                ),
                key=lambda p: p.name.lower(),
            )

            for f in tsg_files:
                save_title = read_save_title(f, fallback=t("unnamed_save"))
                size_kb = f.stat().st_size / 1024
                self.listed_files.append(f)
                self.file_listbox.insert(
                    tk.END, f"{save_title}   [{f.name} — {size_kb:,.1f} KB]"
                )

            if prev_idx is not None and prev_idx < len(self.listed_files):
                self.file_listbox.selection_set(prev_idx)

            self._log(t("found_files", count=len(tsg_files), folder=folder))
        except OSError as err:
            messagebox.showerror(
                t("dir_error_title"), t("dir_error_msg", err=err)
            )

    def on_select_folder(self) -> None:
        chosen = filedialog.askdirectory(
            initialdir=str(self.current_dir),
            title=self.i18n.t("dialog_select_folder"),
        )
        if chosen:
            self.load_directory(Path(chosen))

    def on_repair_selected(self) -> None:
        t = self.i18n.t
        selection = self.file_listbox.curselection()
        if not selection:
            messagebox.showwarning(
                t("no_selection_title"), t("no_selection_msg")
            )
            return

        selected_file = self.listed_files[selection[0]]

        try:
            report = repair_save_file(selected_file, i18n=self.i18n)
            self._log("-" * 56 + "\n" + report)
            self.load_directory(self.current_dir)
        except Exception as err:
            messagebox.showerror(
                t("repair_failed_title"),
                t("repair_failed_msg", filename=selected_file.name, err=err),
            )

    def _log(self, message: str) -> None:
        self.log_box.config(state=tk.NORMAL)
        self.log_box.insert(tk.END, message + "\n")
        self.log_box.see(tk.END)
        self.log_box.config(state=tk.DISABLED)


if __name__ == "__main__":
    root = tk.Tk()
    app = SaveRepairApp(root)
    root.mainloop()
