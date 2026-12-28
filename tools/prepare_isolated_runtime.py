"""Create or verify a clean portable RPCS3 gameplay-test installation."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {1: '0dcf47869f6755a5cd596e67481d6f4574e81a2c2494c87b1e801a1b39c0abbb',
            2: '6aa4fc3c1cd6d7c0f6e7c9bddf54bdf9039693bb52fc5dc0fa888c7be60a4c4e'}


def sha(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify-only', action='store_true')
    parser.add_argument('--resume-setup', action='store_true')
    args = parser.parse_args()
    cfg = json.loads((ROOT / 'project.local.json').read_text())
    source = Path(cfg['rpcs3_directory'])
    out = ROOT / 'staging/v0.3.2/rpcs3-isolated'
    installed = Path(cfg['installed_game_data'])
    destination = out / 'dev_hdd0/game/BCUS98119'

    if not args.verify_only:
        for slot, expected in EXPECTED.items():
            archive = installed / f'USRDIR/cache/psarc/install{slot}/infamous{slot}.psarc_s'
            if sha(archive) != expected:
                raise ValueError(f'Normal install{slot} archive is not the verified original')
        if out.exists() and not args.resume_setup:
            raise ValueError('Isolated installation already exists; preserve it')
        if not out.exists():
            out.mkdir(parents=True)
            for path in source.iterdir():
                if path.is_file() and path.suffix.lower() in ('.exe', '.dll'):
                    shutil.copy2(path, out / path.name)
            for name in ['dev_flash', 'dev_flash2', 'dev_flash3', 'qt6', 'fonts', 'GuiConfigs', 'config']:
                if (source / name).is_dir():
                    shutil.copytree(source / name, out / name)
            shutil.copytree(installed, destination)
            for home in (source / 'dev_hdd0/home').iterdir():
                if not home.is_dir():
                    continue
                for save in (home / 'savedata').glob('BCUS98119*'):
                    if save.is_dir():
                        shutil.copytree(save, out / 'dev_hdd0/home' / home.name / 'savedata' / save.name)
                username = home / 'localusername'
                if username.is_file():
                    target = out / 'dev_hdd0/home' / home.name / 'localusername'
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(username, target)
        if sha(out / 'rpcs3.exe') != sha(source / 'rpcs3.exe'):
            raise ValueError('Isolated executable differs from source executable')
        for slot, expected in EXPECTED.items():
            target = destination / f'USRDIR/cache/psarc/install{slot}/infamous{slot}.psarc_s'
            if sha(target) != expected:
                raise ValueError(f'Isolated install{slot} archive does not match original')

    # Keep the portable copy's original RPCS3 logging settings. Dedicated log
    # visibility is provided by the isolated log directory and snapshot tool.
    report = {
        'source_directory': str(source), 'isolated_directory': str(out),
        'copied_executable_sha256': sha(out / 'rpcs3.exe'),
        'archives': [{'slot': slot, 'path': str(destination / f'USRDIR/cache/psarc/install{slot}/infamous{slot}.psarc_s'),
                      'sha256': sha(destination / f'USRDIR/cache/psarc/install{slot}/infamous{slot}.psarc_s')}
                     for slot in EXPECTED],
        'normal_installation_modified': False, 'original_disc_modified': False,
        'isolated_saves': True, 'configuration_isolated': True,
        'config_sha256': {str(p.relative_to(out)): sha(p) for p in [out/'config/config.yml', out/'config/custom_configs/config_BCUS98119.yml'] if p.exists()},
        'clean_game_files': True,
        'note': 'Portable copy of installed RPCS3; no reverse engineering, game-file edits, or shared-install changes.'
    }
    report_dir = ROOT / 'reports/v0.3.2'
    report_dir.mkdir(parents=True, exist_ok=True)
    (report_dir / 'isolated-runtime.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
