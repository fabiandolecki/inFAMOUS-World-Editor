"""Test one same-topology vertex edit offline; never deploy geometry."""

import hashlib
import json
from pathlib import Path
import struct
import sys

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "vendor/infamous-xpp-textures/src"))


def main():
    from infamous_xpp_textures.compile import compile_glb
    from infamous_xpp_textures.mesh import find_mesh_sections
    from infamous_xpp_textures.xpp import parse_xpp

    original = (PROJECT / "staging/A16/original/A16.xpp").read_bytes()
    raw = bytearray((PROJECT / "exports/mesh-tests/a16-reference.glb").read_bytes())
    json_length, json_kind = struct.unpack_from("<II", raw, 12)
    if json_kind != 0x4E4F534A:
        raise RuntimeError("Expected GLB JSON chunk")
    doc = json.loads(raw[20:20 + json_length])
    primitive = doc["meshes"][0]["primitives"][0]
    accessor = doc["accessors"][primitive["attributes"]["POSITION"]]
    view = doc["bufferViews"][accessor["bufferView"]]
    if accessor["componentType"] != 5126 or accessor["type"] != "VEC3":
        raise RuntimeError("Unexpected position layout")
    offset = 20 + json_length + 8 + view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    stride = view.get("byteStride", 12)
    for index in range(accessor["count"]):
        address = offset + index * stride
        value = struct.unpack_from("<f", raw, address)[0]
        struct.pack_into("<f", raw, address, value + 0.05)
    modified, compile_info = compile_glb(original, bytes(raw))
    parsed = parse_xpp(original, len(original))
    after = parse_xpp(modified, len(modified))
    record_offset = primitive["extras"]["if1RecordOffset"]
    section = next(s for s in find_mesh_sections(original, parsed) if s.record_offset == record_offset)
    allowed = set(range(parsed.data_offset + record_offset + 16, parsed.data_offset + record_offset + 40))
    pos_stride = 12 if section.split_streams else 26
    for index in range(section.vertex_count):
        start = parsed.data_offset + section.position_offset + index * pos_stride
        allowed.update(range(start, start + 12))
    changed = {i for i, (left, right) in enumerate(zip(original, modified, strict=True)) if left != right}
    if not changed or not changed.issubset(allowed):
        raise RuntimeError("Mesh edit changed bytes outside the selected vertex/bounds ranges")
    if parsed.chunks != after.chunks or parsed.fixups != after.fixups:
        raise RuntimeError("Mesh metadata layout changed")
    destination = PROJECT / "staging/mesh-tests/a16-shifted-offline.xpp"
    destination.write_bytes(modified)
    (PROJECT / "exports/mesh-tests/a16-shifted-offline.glb").write_bytes(raw)
    report = {"status": "offline-vertex-edit-pass", "source_record_offset": hex(record_offset),
              "vertex_count": section.vertex_count, "triangle_count": section.triangle_count,
              "glb_x_shift": 0.05, "changed_bytes": len(changed), "all_changes_within_vertex_or_bounds_ranges": True,
              "package_size_preserved": len(original) == len(modified), "chunk_and_fixup_tables_preserved": True,
              "candidate_sha256": hashlib.sha256(modified).hexdigest(), "compile": compile_info,
              "deployed": False, "collision_edited": False, "object_placement_edited": False,
              "mission_trigger_edited": False, "runtime_verified": False}
    (PROJECT / "reports/environment-edit-probe.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
