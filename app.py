import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, scrolledtext

from repair import repair_save_file

# Candidate default save directories checked in order on startup
DEFAULT_SAVE_DIRS = [
    Path.home() / "Saved Games" / "Theocracy" / "save",
    Path(r"C:\Program Files\Theocracy\save"),
    Path(r"C:\Program Files (x86)\Theocracy\save"),
]


def find_initial_directory() -> Path:
    """Returns the first existing candidate save directory, or CWD as fallback."""
    for candidate in DEFAULT_SAVE_DIRS:
        if candidate.is_dir():
            return candidate
    return Path.cwd()


def read_save_title(file_path: Path) -> str:
    """
    Reads the null-terminated save game name from the very start of a .tsg file.
    Only reads the first 256 bytes so listing a folder stays fast.
    """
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
    return "<Unnamed Save>"


class SaveRepairApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Theocracy Save File Repair Tool")
        self.root.geometry("720x520")
        self.root.minsize(560, 420)

        self.current_dir: Path = find_initial_directory()
        self.listed_files: list[Path] = []

        self._build_ui()
        self.load_directory(self.current_dir)

    def _build_ui(self) -> None:
        # --- 1. Top Bar: Directory Picker ---
        top_frame = tk.Frame(self.root, padx=10, pady=10)
        top_frame.pack(fill=tk.X)

        select_btn = tk.Button(
            top_frame, text="Select Save Folder...", command=self.on_select_folder
        )
        select_btn.pack(side=tk.LEFT)

        self.dir_var = tk.StringVar(value=str(self.current_dir))
        dir_label = tk.Label(
            top_frame, textvariable=self.dir_var, anchor="w", padx=10, fg="#333333"
        )
        dir_label.pack(side=tk.LEFT, fill=tk.X, expand=True)

        # --- 2. Middle Section: Save Listbox + Scrollbar ---
        list_frame = tk.Frame(self.root, padx=10)
        list_frame.pack(fill=tk.BOTH, expand=True)

        tk.Label(
            list_frame, text="Theocracy Save Files (.tsg) — select one to repair:"
        ).pack(anchor="w")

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
            text="Repair Selected Save File",
            command=self.on_repair_selected,
            bg="#2e7d32",
            fg="white",
            padx=12,
            pady=4,
        )
        self.repair_btn.pack(side=tk.LEFT)

        refresh_btn = tk.Button(
            action_frame,
            text="Refresh List",
            command=lambda: self.load_directory(self.current_dir),
            padx=10,
            pady=4,
        )
        refresh_btn.pack(side=tk.LEFT, padx=(8, 0))

        # --- 4. Bottom Log Output ---
        log_frame = tk.Frame(self.root, padx=10)
        log_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        tk.Label(log_frame, text="Repair Report:").pack(anchor="w")
        self.log_box = scrolledtext.ScrolledText(
            log_frame, height=10, state=tk.DISABLED, font=("Consolas", 9)
        )
        self.log_box.pack(fill=tk.BOTH, expand=True, pady=(4, 0))

    def load_directory(self, folder: Path) -> None:
        """Populates the Listbox with .tsg files and displays their embedded save titles."""
        self.current_dir = folder
        self.dir_var.set(str(folder.resolve()))

        self.file_listbox.delete(0, tk.END)
        self.listed_files.clear()

        try:
            # Filter strictly for .tsg files (case-insensitive)
            tsg_files = sorted(
                (
                    p
                    for p in folder.iterdir()
                    if p.is_file() and p.suffix.lower() == ".tsg"
                ),
                key=lambda p: p.name.lower(),
            )

            for f in tsg_files:
                save_title = read_save_title(f)
                size_kb = f.stat().st_size / 1024
                self.listed_files.append(f)
                self.file_listbox.insert(
                    tk.END, f"{save_title}   [{f.name} — {size_kb:,.1f} KB]"
                )

            self._log(f"Found {len(tsg_files)} .tsg save file(s) in: {folder}")
        except OSError as err:
            messagebox.showerror("Directory Error", f"Could not read folder:\n{err}")

    def on_select_folder(self) -> None:
        chosen = filedialog.askdirectory(
            initialdir=str(self.current_dir), title="Select Theocracy Save Folder"
        )
        if chosen:
            self.load_directory(Path(chosen))

    def on_repair_selected(self) -> None:
        selection = self.file_listbox.curselection()
        if not selection:
            messagebox.showwarning(
                "No File Selected", "Please select a save file from the list first."
            )
            return

        selected_file = self.listed_files[selection[0]]

        try:
            report = repair_save_file(selected_file)
            self._log("-" * 56 + "\n" + report)
            idx = selection[0]
            self.load_directory(self.current_dir)
            if idx < len(self.listed_files):
                self.file_listbox.selection_set(idx)
        except Exception as err:
            messagebox.showerror(
                "Repair Failed", f"Error repairing {selected_file.name}:\n{err}"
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
