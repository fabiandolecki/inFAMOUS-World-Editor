"""Stage a single C18 render-geometry edit for the isolated emulator."""
import argparse
import hashlib
import json

from native_mesh_patch import patch
from prepare_isolated_runtime import EXPECTED, sha
from world_census import ROOT
from infamous_xpp_textures.mesh import find_mesh_sections
from infamous_xpp_textures.psarc import extract_entry, read_manifest, rebuild_archive
from infamous_xpp_textures.xpp import parse_xpp


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pedestal', action='store_true', help='Shrink the projected waterfront pedestal mesh')
    args = parser.parse_args()
    record = 1510800 if args.pedestal else 1494288
    entry = '/C18.xpp'
    translation = (0, 0, 0) if args.pedestal else (0, 0, -750)
    scale = 0.25 if args.pedestal else 1
    directory = ROOT / 'staging/v0.3.3' / ('c18-pedestal-shrink' if args.pedestal else 'c18-building-2-lower')
    backup = ROOT / 'backups/pre-v03-test/archives/infamous2.psarc_s'
    target = ROOT / 'staging/v0.3.2/rpcs3-isolated/dev_hdd0/game/BCUS98119/USRDIR/cache/psarc/install2/infamous2.psarc_s'
    if sha(backup) != EXPECTED[2] or sha(target) != EXPECTED[2]:
        raise ValueError('Original archive fingerprint mismatch')
    raw = extract_entry(backup, entry)
    staged = ROOT / 'staging/v0.3.2/C18/original/C18.xpp'
    if raw != staged.read_bytes():
        raise ValueError('C18 reference mismatch')
    parsed = parse_xpp(raw, len(raw))
    sections = find_mesh_sections(raw, parsed)
    target_section = next(s for s in sections if s.record_offset == record)
    start = target_section.position_offset
    end = start + target_section.vertex_count * 12
    if not target_section.split_streams or any(
        s != target_section and s.position_offset < end and
        start < s.position_offset + s.vertex_count * (12 if s.split_streams else 26)
        for s in sections
    ):
        raise ValueError('The position stream is shared or unexpected')
    candidate, edit = patch(raw, [record], translation, scale=scale)
    directory.mkdir(parents=True, exist_ok=False)
    (directory / 'C18.xpp').write_bytes(candidate)
    edit.update(translation_native_units=translation, scale=scale, source_sha256=hashlib.sha256(raw).hexdigest(),
                candidate_sha256=hashlib.sha256(candidate).hexdigest(), position_stream_exclusive=True)
    (directory / 'edit.json').write_text(json.dumps(edit, indent=2))
    archive = directory / backup.name
    summary = rebuild_archive(backup, archive, {entry: candidate}, require_all=True, compression_level=1)
    if summary['replaced'] != 1 or extract_entry(archive, entry) != candidate or read_manifest(archive) != read_manifest(backup):
        raise ValueError('C18 replacement or manifest verification failed')
    contract = dict(status='offline-audit-pass', archive_slot=2, source=str(target), backup=str(backup),
                    candidate=str(archive), original_sha256=EXPECTED[2], candidate_sha256=sha(archive),
                    changed_entries=[entry], audit_scope='Requested entry and manifest readback', runtime_verified=False)
    (directory / 'deployment-contract.json').write_text(json.dumps(contract, indent=2))
    print(json.dumps(contract, indent=2))


if __name__ == '__main__':
    main()
