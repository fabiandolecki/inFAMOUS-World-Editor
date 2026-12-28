"""Compile the Blender collision probe into C18's existing render allocation."""
import hashlib
import json
import struct

from prepare_isolated_runtime import EXPECTED, sha
from world_census import ROOT
from infamous_xpp_textures.compile import compile_glb, gltf_to_game
from infamous_xpp_textures.glbread import parse_glb
from infamous_xpp_textures.mesh import GlbBuilder, find_mesh_sections, joint_bindings
from infamous_xpp_textures.psarc import extract_entry, read_manifest, rebuild_archive
from infamous_xpp_textures.xpp import parse_xpp

RECORD = 1510800
DIRECTORY = ROOT / 'staging/v0.3.3/c18-blender-prism'


def fit_allocation(primitive, vertex_limit, index_limit):
    positions, indices = primitive.positions, primitive.indices
    if not positions or len(positions) > vertex_limit or not indices or len(indices) > index_limit:
        raise ValueError('Blender mesh does not fit the native allocation')
    if len(indices) % 3 or max(indices) >= len(positions):
        raise ValueError('Expected indexed triangles')
    padded_positions = positions + [positions[0]] * (vertex_limit - len(positions))
    padded_indices = indices + [0] * (index_limit - len(indices))
    builder = GlbBuilder()
    position = builder.add_accessor(b''.join(struct.pack('<3f', *p) for p in padded_positions),
                                    5126, vertex_limit, 'VEC3', 34962)
    index = builder.add_accessor(struct.pack(f'<{index_limit}H', *padded_indices),
                                 5123, index_limit, 'SCALAR', 34963)
    mesh = {'attributes': {'POSITION': position}, 'indices': index, 'extras': {'if1RecordOffset': RECORD}}
    document = dict(asset={'version': '2.0'}, meshes=[{'primitives': [mesh]}],
                    buffers=[{'byteLength': len(builder.binary)}], bufferViews=builder.views,
                    accessors=builder.accessors, nodes=[{'mesh': 0}], scenes=[{'nodes': [0]}], scene=0)
    header = json.dumps(document, separators=(',', ':')).encode()
    header += b' ' * (-len(header) % 4)
    binary = builder.binary + b'\0' * (-len(builder.binary) % 4)
    return (struct.pack('<4sII', b'glTF', 2, 28+len(header)+len(binary))
            + struct.pack('<I4s', len(header), b'JSON') + header
            + struct.pack('<I4s', len(binary), b'BIN\0') + binary)


def main():
    entry = '/C18.xpp'
    backup = ROOT / 'backups/pre-v03-test/archives/infamous2.psarc_s'
    target = ROOT / 'staging/v0.3.2/rpcs3-isolated/dev_hdd0/game/BCUS98119/USRDIR/cache/psarc/install2/infamous2.psarc_s'
    archive = DIRECTORY / backup.name
    if archive.exists() or (DIRECTORY / 'C18.xpp').exists():
        raise ValueError('Preserve the existing experiment')
    if sha(backup) != EXPECTED[2] or sha(target) != EXPECTED[2]:
        raise ValueError('Original archive fingerprint mismatch')
    raw = extract_entry(backup, entry)
    if raw != (ROOT / 'staging/v0.3.2/C18/original/C18.xpp').read_bytes():
        raise ValueError('C18 reference mismatch')
    parsed = parse_xpp(raw, len(raw))
    sections = find_mesh_sections(raw, parsed)
    section = next(s for s in sections if s.record_offset == RECORD)
    if not section.split_streams or joint_bindings(raw, parsed).get(section.oid) is not None:
        raise ValueError('Expected split streams and native local coordinates')
    for start, length, field in ((section.position_offset, section.vertex_count*12, 'position_offset'),
                                 (section.index_offset, section.triangle_count*6, 'index_offset')):
        for other in sections:
            other_start = getattr(other, field)
            other_length = (other.vertex_count*(12 if other.split_streams else 26)
                            if field == 'position_offset' else other.triangle_count*6)
            if other != section and other_start < start+length and start < other_start+other_length:
                raise ValueError(f'Shared {field} allocation with section {other.record_offset}')
    primitive, = parse_glb((DIRECTORY / 'collision-probe.glb').read_bytes())
    adapted = fit_allocation(primitive, section.vertex_count, section.triangle_count*3)
    candidate, compiler = compile_glb(raw, adapted)
    position_start = parsed.data_offset + section.position_offset
    index_start = parsed.data_offset + section.index_offset
    bound_start = parsed.data_offset + RECORD + 16
    positions = struct.pack(f'>{len(primitive.positions)*3}f',
                            *(v for p in primitive.positions for v in gltf_to_game(*p)))
    indices = struct.pack(f'>{len(primitive.indices)}H', *primitive.indices)
    if not candidate.startswith(positions, position_start) or not candidate.startswith(indices, index_start):
        raise ValueError('Native readback does not match Blender vertices and triangles')
    allowed = (range(position_start, position_start+section.vertex_count*12),
               range(index_start, index_start+section.triangle_count*6),
               range(bound_start, bound_start+24))
    changes = [0, 0, 0]
    for offset, (original, edited) in enumerate(zip(raw, candidate, strict=True)):
        if original != edited:
            matching = next((i for i, writable in enumerate(allowed) if offset in writable), None)
            if matching is None:
                raise ValueError(f'Unexpected change at {offset}')
            changes[matching] += 1
    if not all(changes) or len(find_mesh_sections(candidate, parse_xpp(candidate, len(candidate)))) != len(sections):
        raise ValueError('Expected a readable native mesh with changed positions, indices and bounds')
    (DIRECTORY / 'collision-probe-padded.glb').write_bytes(adapted)
    (DIRECTORY / 'C18.xpp').write_bytes(candidate)
    audit = dict(record=RECORD, blender_vertices=len(primitive.positions), blender_triangles=len(primitive.indices)//3,
                 allocated_vertices=section.vertex_count, allocated_indices=section.triangle_count*3,
                 changed_bytes=dict(zip(('positions', 'indices', 'bounds'), changes)),
                 collision_bytes_changed=False, xpp_sha256=hashlib.sha256(candidate).hexdigest(), compiler=compiler)
    (DIRECTORY / 'edit.json').write_text(json.dumps(audit, indent=2)+'\n')
    print(json.dumps(audit, indent=2), flush=True)
    summary = rebuild_archive(backup, archive, {entry: candidate}, require_all=True, compression_level=1)
    if summary['replaced'] != 1 or extract_entry(archive, entry) != candidate or read_manifest(archive) != read_manifest(backup):
        raise ValueError('C18 archive readback mismatch')
    contract = dict(status='offline-audit-pass', archive_slot=2, source=str(target), backup=str(backup),
                    candidate=str(archive), original_sha256=EXPECTED[2], candidate_sha256=sha(archive),
                    changed_entries=[entry], audit_scope='C18 and manifest readback', runtime_verified=False)
    (DIRECTORY / 'deployment-contract.json').write_text(json.dumps(contract, indent=2)+'\n')


if __name__ == '__main__':
    main()
