import shutil
from dataclasses import dataclass
from pathlib import Path

MARKER = b"cProvince"
FOOTER_LEN = 45
RECORD_UNIT = 17  # 68 bytes = 4 units (0x04), 85 bytes = 5 units (0x05)


@dataclass
class ProvinceResult:
    map_name: str
    copies: int
    pattern_len: int
    stored_count_byte: int
    true_count: int
    overflowed: bool
    bytes_removed: int


def extract_map_name(buf: bytearray | bytes, marker_idx: int) -> str:
    """Reads the null-terminated map filename starting 2 bytes after 'cProvince'."""
    name_start = marker_idx + len(MARKER) + 2
    name_end = buf.find(b"\x00", name_start)
    if name_end == -1 or (name_end - name_start) > 200:
        return "<unknown>"
    full_path = buf[name_start:name_end].decode("latin-1", errors="replace")
    return full_path.split("/")[-1]


def repair_province_block(
    buf: bytearray, map_name: str, end_pos: int
) -> ProvinceResult | None:
    """
    Inspects and repairs a province's repeating block ending at `end_pos`.
    Returns a ProvinceResult if bloated (>1 copy), or None if already clean.
    """
    best_len = None
    for length in range(RECORD_UNIT, 512, RECORD_UNIT):
        if end_pos - 2 * length < 0:
            break
        if buf[end_pos - length : end_pos] == buf[end_pos - 2 * length : end_pos - length]:
            best_len = length
            break

    if best_len is None:
        return None

    pattern = bytes(buf[end_pos - best_len : end_pos])

    # Walk backward to find the start of the repeating block
    copies = 1
    start_pos = end_pos - best_len
    while start_pos - best_len >= 0 and buf[start_pos - best_len : start_pos] == pattern:
        copies += 1
        start_pos -= best_len

    if copies <= 1:
        return None

    count_byte_idx = start_pos - 1
    stored_byte = buf[count_byte_idx]
    units_per_copy = best_len // RECORD_UNIT
    true_count = copies * units_per_copy

    # Overflow occurred if true_count exceeded 255 (0xFF) or wrapped around
    overflowed = true_count > 255 or stored_byte != true_count

    # Patch count byte back to 1 copy (0x04 or 0x05) and remove extra copies
    buf[count_byte_idx] = units_per_copy
    delete_end = end_pos - best_len
    del buf[start_pos:delete_end]

    return ProvinceResult(
        map_name=map_name,
        copies=copies,
        pattern_len=best_len,
        stored_count_byte=stored_byte,
        true_count=true_count,
        overflowed=overflowed,
        bytes_removed=delete_end - start_pos,
    )


def repair_save_file(file_path: Path) -> str:
    backup_path = file_path.with_suffix(file_path.suffix + ".bak")
    if not backup_path.exists():
        shutil.copy2(file_path, backup_path)

    buf = bytearray(file_path.read_bytes())
    original_size = len(buf)

    # Collect (offset, map_name) for every cProvince marker
    provinces: list[tuple[int, str]] = []
    pos = 0
    while True:
        idx = buf.find(MARKER, pos)
        if idx == -1:
            break
        provinces.append((idx, extract_map_name(buf, idx)))
        pos = idx + len(MARKER)

    if len(provinces) < 2:
        return f"Skipped '{file_path.name}': not a valid Theocracy campaign save."

    results: list[ProvinceResult] = []

    # Pair province[i] (its map name) with province[i + 1]'s offset (where province[i] ends)
    # Iterate right-to-left so byte deletions don't shift earlier offsets!
    for i in range(len(provinces) - 2, -1, -1):
        _, map_name = provinces[i]
        next_idx, _ = provinces[i + 1]
        end_pos = next_idx - FOOTER_LEN

        res = repair_province_block(buf, map_name, end_pos)
        if res is not None:
            results.append(res)

    if not results:
        return f"'{file_path.name}' is already clean (no bloated province patterns found)."

    # Restore ascending map order for display
    results.reverse()
    file_path.write_bytes(buf)

    overflowed_maps = [r for r in results if r.overflowed]
    total_removed = sum(r.bytes_removed for r in results)

    lines = [
        f"Repaired '{file_path.name}'!",
        f"  Provinces compacted : {len(results)}",
        f"  Size reduced        : {original_size:,} -> {len(buf):,} bytes (-{total_removed:,} bytes)",
        f"  Backup saved at     : {backup_path.name}",
    ]

    if overflowed_maps:
        lines.append(f"\n  OVERFLOW DETECTED ({len(overflowed_maps)} map(s) exceeded 0xFF):")
        for r in overflowed_maps:
            lines.append(
                f"    - {r.map_name}: {r.copies} saves x {r.pattern_len}B "
                f"(true count {r.true_count} -> wrapped to 0x{r.stored_count_byte:02X})"
            )
    else:
        lines.append("\n  No maps had overflowed 0xFF yet (compacted preventatively).")

    return "\n".join(lines)


if __name__ == "__main__":
    test_file = Path("save/save05.tsg")
    if test_file.exists():
        print(repair_save_file(test_file))
    else:
        print(f"Place your save file at: {test_file.resolve()}")
