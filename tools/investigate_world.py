"""Read staged retail samples; never mutate an archive or game installation."""
import hashlib
import json
from pathlib import Path
import re
from inspect_game import parse_sfo
from inspect_mission_samples import inspect

ROOT = Path(__file__).resolve().parents[1]


def main():
    inventory = json.loads((ROOT / 'reports/game-inventory.json').read_text())
    families = {key: [] for key in 'ABC'}
    for archive in inventory['archives']:
        for entry in archive['entries']:
            match = re.fullmatch(r'/([ABC])(\d+)\.xpp', entry, re.I)
            if match:
                families[match[1].upper()].append(entry)
    sfo = ROOT / 'staging/disc-files/PS3_GAME/PARAM.SFO'
    report = {
        'source_files_modified': False,
        'disc_metadata': parse_sfo(sfo.read_bytes()),
        'disc_sfo_sha256': hashlib.sha256(sfo.read_bytes()).hexdigest(),
        'numeric_package_families': {key: sorted(set(value)) for key, value in families.items()},
        'samples': [inspect(ROOT / f'staging/{name}/original/{name}.xpp') for name in ('A16', 'EMPIRE')],
        'interpretation': {
            'families': 'A/B/C package names are confirmed. Their correspondence to named islands and world-space placement is not verified.',
            'wrappers': 'Name OIDs are resource identity leads, not decoded placement or streaming structures.',
            'neon_area_m2': None,
            'native_geometry_import': False,
            'native_collision_writer': False,
            'streaming_contract_recovered': False,
        },
    }
    out = ROOT / 'reports/world-research.json'
    out.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'metadata': report['disc_metadata'], 'families': {k: len(set(v)) for k,v in families.items()}, 'samples': [{k:s[k] for k in ('path','bytes','chunks','fixups')} for s in report['samples']]}, indent=2))


if __name__ == '__main__':
    main()
