import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, scrolledtext

# Import our repair engine from repair.py
from repair import repair_save_file


class SaveRepairApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Theocracy Save File Repair Tool")
        self.root.geometry("680x500")
        self.root.minsize(540, 400)

        # Store the active Path object and the list of Path items shown in the Listbox
        self.current_dir: Path = Path.cwd()
        self.listed_files: list[Path] = []

        self._build_ui()
        self.load_directory(self.current_dir)

    def _build_ui(self) -> None:
        # --- 1. Top Bar: Directory Picker (Java: JPanel with BorderLayout) ---
        top_frame = tk.Frame(self.root, padx=10, pady=10)
        top_frame.pack(fill=tk.X)

        select_btn = tk.Button(
            top_frame, text="Select Save Folder...", command=self.on_select_folder
        )
        select_btn.pack(side=tk.LEFT)

        # StringVar automatically updates the Label whenever we call .set(...)
        self.dir_var = tk.StringVar(value=str(self.current_dir))
        dir_label = tk.Label(
            top_frame, textvariable=self.dir_var, anchor="w", padx=10, fg="#333333"
        )
        dir_label.pack(side=tk.LEFT, fill=tk.X, expand=True)

        # --- 2. Middle Section: File Listbox + Scrollbar (Java: JScrollPane + JList) ---
        list_frame = tk.Frame(self.root, padx=10)
        list_frame.pack(fill=tk.BOTH, expand=True)

        tk.Label(list_frame, text="Files in directory (select one to repair):").pack(
            anchor="w"
        )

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

        # --- 4. Bottom Log Output (Java: JTextArea inside JScrollPane) ---
        log_frame = tk.Frame(self.root, padx=10)
        log_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        tk.Label(log_frame, text="Repair Report:").pack(anchor="w")
        self.log_box = scrolledtext.ScrolledText(
            log_frame, height=10, state=tk.DISABLED, font=("Consolas", 9)
        )
        self.log_box.pack(fill=tk.BOTH, expand=True, pady=(4, 0))

    def load_directory(self, folder: Path) -> None:
        """Populates the Listbox with files in `folder` (excluding .bak backups)."""
        self.current_dir = folder
        self.dir_var.set(str(folder.resolve()))

        self.file_listbox.delete(0, tk.END)
        self.listed_files.clear()

        try:
            # Sort files alphabetically, ignoring subdirectories and .bak backups
            files = sorted(
                (
                    p
                    for p in folder.iterdir()
                    if p.is_file() and not p.name.endswith(".bak")
                ),
                key=lambda p: p.name.lower(),
            )
            for f in files:
                size_kb = f.stat().st_size / 1024
                self.listed_files.append(f)
                self.file_listbox.insert(tk.END, f"{f.name}  ({size_kb:,.1f} KB)")

            self._log(f"Loaded {len(files)} file(s) from: {folder}")
        except OSError as err:
            messagebox.showerror("Directory Error", f"Could not read folder:\n{err}")

    def on_select_folder(self) -> None:
        """Opens the native Windows/Linux directory chooser dialog."""
        chosen = filedialog.askdirectory(
            initialdir=str(self.current_dir), title="Select Theocracy Save Folder"
        )
        # askdirectory returns an empty string "" if the user clicks Cancel
        if chosen:
            self.load_directory(Path(chosen))

    def on_repair_selected(self) -> None:
        """Runs repair_save_file() on the selected Listbox item."""
        selection = self.file_listbox.curselection()
        if not selection:
            messagebox.showwarning(
                "No File Selected", "Please select a save file from the list first."
            )
            return

        selected_file = self.listed_files[selection[0]]

        try:
            report = repair_save_file(selected_file)
            self._log("-" * 52 + "\n" + report)
            # Refresh file sizes in the list while preserving selection
            idx = selection[0]
            self.load_directory(self.current_dir)
            if idx < len(self.listed_files):
                self.file_listbox.selection_set(idx)
        except Exception as err:
            messagebox.showerror(
                "Repair Failed", f"Error repairing {selected_file.name}:\n{err}"
            )

    def _log(self, message: str) -> None:
        """Appends text to the read-only ScrolledText log widget."""
        self.log_box.config(state=tk.NORMAL)
        self.log_box.insert(tk.END, message + "\n")
        self.log_box.see(tk.END)
        self.log_box.config(state=tk.DISABLED)


if __name__ == "__main__":
    root = tk.Tk()
    app = SaveRepairApp(root)
    # Starts the GUI event loop (Java: SwingUtilities.invokeLater / event dispatch thread)
    root.mainloop()
