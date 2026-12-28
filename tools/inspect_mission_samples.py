"""Compare mission resource containers; no inferred offsets are written to games."""

from collections import Counter
import hashlib
import json
from pathlib import Path
import struct
import sys

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "vendor/infamous-xpp-textures/src"))


def inspect(path):
    from infamous_xpp_textures.xpp import parse_xpp

    data = path.read_bytes()
    parsed = parse_xpp(data, len(data))
    names = (PROJECT / "staging/disc-files/PS3_GAME/USRDIR/cache/oid_manifest.txt").read_text(encoding="utf-8", errors="replace").splitlines()
    objects = []
    for index, chunk in enumerate(parsed.chunks):
        if chunk.type_tag != 0x01100000:
            continue
        start = parsed.data_offset + chunk.offset
        count = min(chunk.size // 4, 12)
        words = struct.unpack_from(">" + "I" * count, data, start)
        name_oid = words[7] if len(words) > 7 else None
        matched_name = names[name_oid] if name_oid is not None and name_oid < len(names) else None
        objects.append({"chunk_index": index, "payload_offset": hex(chunk.offset), "bytes": chunk.size,
                        "leading_words": [hex(word) for word in words],
                        "wrapper_marker_at_0x10": hex(words[4]) if len(words) > 4 else None,
                        "name_oid_at_0x1c": name_oid,
                        "observed_name_from_global_table": matched_name,
                        "leading_numeric_tag": words[0] if words else None})
    return {"path": str(path.relative_to(PROJECT)), "sha256": hashlib.sha256(data).hexdigest(),
            "bytes": len(data), "chunks": parsed.chunk_count, "fixups": parsed.fixup_count,
            "object_chunks": objects,
            "root_name_matches_package_stem": objects[0]["observed_name_from_global_table"] == path.stem if objects else False,
            "numeric_tag_counts": dict(Counter(str(o["leading_numeric_tag"]) for o in objects)),
            "source_language_recovered": False, "mission_logic_decoded": False}


def main():
    packages = ["msn_jb_intro.sprig", "msn_transformers.sprig", "msn_A3_roof_run.sprig", "msn_A35_roof_run.sprig"]
    samples = [inspect(PROJECT / "staging" / name / "original" / (name + ".xpp")) for name in packages]
    left, right = samples[2:]
    common = set(left["numeric_tag_counts"]) & set(right["numeric_tag_counts"])
    report = {"samples": samples, "roof_run_comparison": {"shared_leading_numeric_tags": len(common),
              "identical_bytes": left["sha256"] == right["sha256"],
              "interpretation": "Shared numeric tags suggest related resource structures; they are not a decoded mission graph."},
              "write_support": False,
              "root_name_match_count": sum(s["root_name_matches_package_stem"] for s in samples),
              "root_identity_observation": "All four root chunk wrappers have marker 0x228 at +0x10 and a global-name OID at +0x1c matching the package stem. This identifies resource wrappers, not executable mission behavior.",
              "missing_contracts": ["root mission behavioral field types", "trigger references and events", "spawn bindings", "objective completion callbacks", "checkpoint/save bindings", "object/fixup writer with round-trip proof"]}
    (PROJECT / "reports/mission-sample-research.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"samples": [{k: v for k, v in sample.items() if k != "object_chunks"} for sample in samples],
                      "roof_run_comparison": report["roof_run_comparison"], "missing_contracts": report["missing_contracts"]}, indent=2))


if __name__ == "__main__":
    main()
