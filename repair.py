import shutil
from dataclasses import dataclass
from pathlib import Path

from i18n import Translator

MARKER = b"cProvince"
NEXT_SECTION_MARKER = b"cRealmUnit"
FOOTER_LEN = 45
LAST_PROVINCE_EXTRA_TAIL = 8
RECORD_UNIT = 17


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
    name_start = marker_idx + len(MARKER) + 2
    name_end = buf.find(b"\x00", name_start)
    if name_end == -1 or (name_end - name_start) > 200:
        return "<unknown>"
    full_path = buf[name_start:name_end].decode("latin-1", errors="replace")
    return full_path.split("/")[-1]


def repair_province_block(
    buf: bytearray, map_name: str, end_pos: int
) -> ProvinceResult | None:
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
    overflowed = true_count > 255 or stored_byte != true_count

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


def repair_save_file(file_path: Path, i18n: Translator | None = None) -> str:
    tr = i18n or Translator("en")

    backup_path = file_path.with_suffix(file_path.suffix + ".bak")
    if not backup_path.exists():
        shutil.copy2(file_path, backup_path)

    buf = bytearray(file_path.read_bytes())
    original_size = len(buf)

    provinces: list[tuple[int, str]] = []
    pos = 0
    while True:
        idx = buf.find(MARKER, pos)
        if idx == -1:
            break
        provinces.append((idx, extract_map_name(buf, idx)))
        pos = idx + len(MARKER)

    if len(provinces) < 2:
        return tr.t("skipped_invalid", filename=file_path.name)

    end_positions = [idx - FOOTER_LEN for idx, _ in provinces[1:]]
    last_prov_idx = provinces[-1][0]
    realm_unit_idx = buf.find(NEXT_SECTION_MARKER, last_prov_idx)
    if realm_unit_idx != -1:
        end_positions.append(realm_unit_idx - FOOTER_LEN - LAST_PROVINCE_EXTRA_TAIL)

    results: list[ProvinceResult] = []
    for i in range(len(end_positions) - 1, -1, -1):
        _, map_name = provinces[i]
        res = repair_province_block(buf, map_name, end_positions[i])
        if res is not None:
            results.append(res)

    if not results:
        return tr.t("already_clean", filename=file_path.name)

    results.reverse()
    file_path.write_bytes(buf)

    overflowed_maps = [r for r in results if r.overflowed]
    total_removed = sum(r.bytes_removed for r in results)

    lines = [
        tr.t("repaired_header", filename=file_path.name),
        tr.t("provinces_compacted", fixed=len(results), total=len(provinces)),
        tr.t(
            "size_reduced",
            old_size=original_size,
            new_size=len(buf),
            removed=total_removed,
        ),
        tr.t("backup_saved", backup=backup_path.name),
    ]

    if overflowed_maps:
        lines.append(tr.t("overflow_detected", count=len(overflowed_maps)))
        for r in overflowed_maps:
            lines.append(
                tr.t(
                    "overflow_item",
                    map_name=r.map_name,
                    copies=r.copies,
                    pattern_len=r.pattern_len,
                    true_count=r.true_count,
                    stored=r.stored_count_byte,
                )
            )
    else:
        lines.append(tr.t("no_overflow"))

    return "\n".join(lines)
