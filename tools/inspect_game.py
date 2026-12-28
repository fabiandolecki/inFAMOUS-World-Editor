"""Read PS3 metadata and archive manifests; write reports in this workspace only."""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct
import sys

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "vendor/infamous-xpp-textures/src"))


def parse_sfo(data: bytes) -> dict:
    if len(data) < 20:
        raise ValueError("Truncated SFO header")
    magic, version, keys, values, count = struct.unpack_from("<4s4I", data)
    if magic != b"\0PSF" or version != 0x101:
        raise ValueError("Not a supported PARAM.SFO")
    if not 20 + count * 16 <= keys <= values <= len(data):
        raise ValueError("Invalid SFO table bounds")
    result = {}
    for index in range(count):
        key_offset, kind, length, capacity, value_offset = struct.unpack_from(
            "<HHIII", data, 20 + index * 16
        )
        key_start = keys + key_offset
        key_end = data.find(b"\0", key_start, values)
        start = values + value_offset
        if not keys <= key_start < values or key_end < 0:
            raise ValueError("Invalid SFO key")
        if length > capacity or start + capacity > len(data):
            raise ValueError("Invalid SFO value bounds")
        key = data[key_start:key_end].decode("utf-8")
        if key in result:
            raise ValueError("Duplicate SFO key")
        raw = data[start:start + length]
        if kind == 0x0204:
            value = raw.rstrip(b"\0").decode("utf-8")
        elif kind == 0x0404 and length == capacity == 4:
            value = struct.unpack("<I", raw)[0]
        elif kind == 0x0004:
            value = {"hex": raw.hex()}
        else:
            raise ValueError(f"Unsupported SFO value format: {kind:#x}")
        result[key] = value
    return result


def inspect(game: Path) -> dict:
    from infamous_xpp_textures.psarc import read_toc

    game = game.resolve(strict=True)
    if (game / "PS3_GAME").is_dir():
        game = game / "PS3_GAME"
    sfo = game / "PARAM.SFO"
    if sfo.stat().st_size > 1024 * 1024:
        raise ValueError("PARAM.SFO exceeds metadata size limit")
    metadata = parse_sfo(sfo.read_bytes())
    usrdir = game / "USRDIR"
    if not usrdir.is_dir():
        raise ValueError("Game folder has no USRDIR")
    archives = []
    errors = []
    for path in sorted(usrdir.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in {".psarc", ".psarc_s"}:
            continue
        entry = {"path": str(path), "bytes": path.stat().st_size}
        try:
            info, entries, names, _ = read_toc(path)
            named = [name for name in names if name]
            entry.update(header=info, named_entries=len(named), entries=named)
            entry["extensions"] = dict(Counter(Path(n).suffix.lower() for n in named))
        except (OSError, ValueError, struct.error, IndexError) as error:
            entry["error"] = str(error)
            errors.append(f"{path.name}: {error}")
        archives.append(entry)
    warnings = ["Archive readability does not prove that replacements load in-game."]
    if not (usrdir / "EBOOT.BIN").exists():
        warnings.append("No EBOOT.BIN here: this may be installed data; locate the disc source separately.")
    if not archives:
        warnings.append("No PSARC archives found under this USRDIR.")
    return {
        "game_directory": str(game),
        "metadata": metadata,
        "sfo_sha256": hashlib.sha256(sfo.read_bytes()).hexdigest(),
        "archives": archives,
        "errors": errors,
        "warnings": warnings,
        "source_files_modified": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path, help="Folder containing PARAM.SFO and USRDIR, or PS3_GAME")
    args = parser.parse_args()
    try:
        report = inspect(args.game)
        output = PROJECT / "reports"
        if output.resolve().is_relative_to(Path(report["game_directory"]).resolve()):
            raise ValueError("Reports must be outside the source game folder")
        output.mkdir(exist_ok=True)
        destination = output / "game-inventory.json"
        destination.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError, struct.error) as error:
        print(f"Inspection failed: {error}", file=sys.stderr)
        return 1
    print(json.dumps({
        "title": report["metadata"].get("TITLE"),
        "title_id": report["metadata"].get("TITLE_ID"),
        "app_version": report["metadata"].get("APP_VER"),
        "archives": [{k: v for k, v in a.items() if k != "entries"} for a in report["archives"]],
        "warnings": report["warnings"],
        "errors": report["errors"],
        "report": str(destination),
    }, indent=2))
    return 2 if report["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
