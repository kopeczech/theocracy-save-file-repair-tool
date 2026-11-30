# Theocracy Save File Repair Tool (Fixes "Load Error 768")

A cross-platform desktop utility that automatically repairs corrupted campaign save files (`.tsg`) for the classic real-time strategy game **Theocracy** (2000), resolving the notorious **`Load Error 768`** crash when loading late-game saves.

## What is "Load Error 768"?
*Theocracy* contains a save-serialization bug where saving a campaign repeatedly appends duplicate 17-byte record blocks to the end of each province's data without clearing the previous snapshot, incrementing an 8-bit counter byte (`uint8`) every time you save.

After roughly **52 saves** in the same campaign, this counter overflows `0xFF` (255)—typically starting with `map23.map`—corrupting the save file and triggering **`Load Error 768`** when you attempt to load your campaign (even across separate save slots).

So you don't need to manually edit or delete any bytes in a hex editor, this tool automatically:
1. Detects your *Theocracy* save directory (or lets you browse to any folder).
2. Lists all `.tsg` save files using their embedded in-game save titles.
3. Creates a safety backup (`.tsg.bak`) before modifying any bytes.
4. Collapses bloated province blocks across all 44 provinces (`map00.map` – `map43.map`) back to a single clean copy and resets their counter bytes.
5. Reports which specific maps had overflowed `0xFF`.

## Features
- **One-Click `Load Error 768` Fix:** Repairs corrupted `.tsg` campaign saves in milliseconds and prevents future overflows by compacting accumulated blocks.
- **Cross-Platform GUI:** Built with Python's standard `tkinter` library (works on Windows and Linux with zero external dependencies).
- **Safe Backups:** Automatically preserves an untouched `.bak` copy on first repair.
- **Multi-Language UI (i18n):** Auto-detects your OS language and supports English, Čeština, Français, Deutsch, Italiano, Magyar, Polski, and Español.

## Download
Pre-built standalone executables (no Python installation required) are available on the [Releases page](https://github.com/kopeczech/theocracy-save-file-repair-tool/releases).

## Requirements & Running from Source
- **Python 3.11+**
- On Linux, ensure `tkinter` is installed (e.g., `sudo apt install python3-tk`).

```bash
git clone https://github.com/kopeczech/theocracy-save-file-repair-tool.git
cd theocracy-save-file-repair-tool
python app.py
```

## Building a Standalone Executable (Optional)
To package the app into a single double-clickable executable (`.exe` on Windows or binary on Linux):

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name "TheocracySaveFixer" app.py
```
The compiled binary will be generated in the `dist/` folder.

## Credits
- **Root-Cause Discovery:** Based on the manual hex-editing fix discovered by **throthgar** on the [Neoseeker *Theocracy* Forum ("Load Error 768")](https://forums.neoseeker.com/6456/t1748995-load-error-768/).
- **Implementation & Architecture:** Built collaboratively with **Gemini** (Google's AI assistant) and **Antigravity**.

## License
MIT License — see `LICENSE` for details.
