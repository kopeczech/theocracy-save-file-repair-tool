import shutil
from pathlib import Path

MARKER = b"cProvince"
FOOTER_LEN = 45
RECORD_UNIT = 17  # 68 bytes = 4 units (0x04), 85 bytes = 5 units (0x05)


def repair_block_ending_at(buf: bytearray, end_pos: int) -> tuple[bool, int]:
    """
    Checks for a repeating pattern ending at `end_pos` (right before the 45-byte footer).
    If found with >1 copies, collapses it to 1 copy and resets the count byte.
    Returns (was_repaired, bytes_removed).
    """
    # Search for the shortest repeating block (e.g., 68 or 85 bytes)
    best_len = None
    for length in range(RECORD_UNIT, 512, RECORD_UNIT):
        if end_pos - 2 * length < 0:
            break
        if buf[end_pos - length : end_pos] == buf[end_pos - 2 * length : end_pos - length]:
            best_len = length
            break

    if best_len is None:
        return False, 0

    pattern = bytes(buf[end_pos - best_len : end_pos])

    # Walk backward to find where the repeating sequence begins
    copies = 1
    start_pos = end_pos - best_len
    while start_pos - best_len >= 0 and buf[start_pos - best_len : start_pos] == pattern:
        copies += 1
        start_pos -= best_len

    # Nothing to fix if there is already only 1 copy
    if copies <= 1:
        return False, 0

    # The count byte sits 1 byte immediately before `start_pos`
    count_byte_idx = start_pos - 1
    expected_single_count = best_len // RECORD_UNIT  # 68 // 17 = 4 (0x04), 85 // 17 = 5 (0x05)

    # Update the count byte and delete the extra (copies - 1) pattern blocks
    buf[count_byte_idx] = expected_single_count
    delete_end = end_pos - best_len
    del buf[start_pos:delete_end]

    bytes_removed = delete_end - start_pos
    return True, bytes_removed


def repair_save_file(file_path: Path) -> str:
    """
    Creates a .bak backup of `file_path` (if one doesn't already exist),
    repairs all bloated province blocks, and writes the fixed binary file.
    """
    # 1. Create a safety backup first (Java: Files.copy(..., StandardCopyOption.REPLACE_EXISTING))
    backup_path = file_path.with_suffix(file_path.suffix + ".bak")
    if not backup_path.exists():
        shutil.copy2(file_path, backup_path)

    # 2. Load into a mutable bytearray (like ByteBuffer / ArrayList<Byte>)
    buf = bytearray(file_path.read_bytes())
    original_size = len(buf)

    # 3. Find all cProvince offsets
    offsets: list[int] = []
    pos = 0
    while True:
        idx = buf.find(MARKER, pos)
        if idx == -1:
            break
        offsets.append(idx)
        pos = idx + len(MARKER)

    if len(offsets) < 2:
        return f"Skipped '{file_path.name}': not a valid Theocracy campaign save."

    repaired_count = 0
    total_bytes_removed = 0

    # 4. Patch backward from the last province to the first!
    # WHY BACKWARD? Deleting bytes shifts all indices AFTER the deletion point.
    # Working right-to-left keeps every earlier offset in `offsets` 100% valid!
    for idx in reversed(offsets[1:]):
        end_pos = idx - FOOTER_LEN
        fixed, removed = repair_block_ending_at(buf, end_pos)
        if fixed:
            repaired_count += 1
            total_bytes_removed += removed

    if repaired_count == 0:
        return f"'{file_path.name}' is already clean (no bloated province patterns found)."

    # 5. Write repaired bytes back to disk
    file_path.write_bytes(buf)
    return (
        f"Repaired '{file_path.name}'!\n"
        f"  Provinces fixed : {repaired_count}\n"
        f"  Size reduced    : {original_size:,} -> {len(buf):,} bytes (-{total_bytes_removed:,} bytes)\n"
        f"  Backup saved at : {backup_path.name}"
    )


if __name__ == "__main__":
    test_file = Path("save/save05.tsg")
    if test_file.exists():
        print(repair_save_file(test_file))
    else:
        print(f"Place your save file at: {test_file.resolve()}")
