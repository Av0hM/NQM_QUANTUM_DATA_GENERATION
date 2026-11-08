"""Inspect and checksum already-built RC artifacts; no external publication."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tarfile
import zipfile

ROOT=Path(__file__).resolve().parents[1]


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--installed-package',type=Path);args=parser.parse_args()
    out=ROOT/'releases/1.0.0rc1'
    shutil.copytree(ROOT/'docs/standalone',out/'docs',dirs_exist_ok=True)
    shutil.copytree(ROOT/'src/xpookynet_slocc/examples',out/'examples',dirs_exist_ok=True)
    shutil.copy2(ROOT/'data/slocc_generation/phase8_2/pilot.json',out/'examples/release_pilot.json')
    quickstart=(ROOT/'README.md').read_text().replace('docs/standalone/','docs/').replace('Historical development notes remain in `docs/slocc_generation.md`. ','Detailed historical development notes remain in the research workspace. ')
    (out/'QUICKSTART.md').write_text(quickstart)
    wheel=next(out.glob('*.whl'));sdist=next(out.glob('*.tar.gz'))
    with zipfile.ZipFile(wheel) as archive:
        wheel_names=archive.namelist()
        for name in wheel_names:
            assert not any(s in name for s in ('.parquet','__pycache__','/.venv/','datasets/'))
            if name.startswith('xpookynet_slocc/') and name.endswith('.py'):
                assert archive.read(name)==(ROOT/'src'/name).read_bytes()
                if args.installed_package:assert archive.read(name)==(args.installed_package/Path(name).relative_to('xpookynet_slocc')).read_bytes()
        assert 'Version: 1.0.0rc1' in archive.read('xpookynet_slocc-1.0.0rc1.dist-info/METADATA').decode()
    with tarfile.open(sdist) as archive:
        sdist_names=archive.getnames()
        for member in archive.getmembers():
            assert not any(s in member.name for s in ('.parquet','__pycache__','/.venv/','/datasets/'))
            if member.isfile() and member.name.endswith(('.py','.json','.md','.txt','.toml')):
                contents=archive.extractfile(member).read()
                assert str(ROOT).encode() not in contents,member.name
    inspection={'wheel_files':len(wheel_names),'sdist_files':len(sdist_names),'forbidden_paths_absent':True,
                'wheel_source_bytes_equal':True,'wheel_installed_bytes_equal':bool(args.installed_package)}
    (out/'artifact_inspection.json').write_text(json.dumps(inspection,indent=2)+'\n')
    paths=sorted(p for p in out.rglob('*') if p.is_file() and p.name!='SHA256SUMS')
    (out/'SHA256SUMS').write_text(''.join(f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(out).as_posix()}\n' for p in paths))
    print(json.dumps({'files':len(paths),'bytes':sum(p.stat().st_size for p in paths),
                      'wheel_sha256':hashlib.sha256(wheel.read_bytes()).hexdigest(),
                      'sdist_sha256':hashlib.sha256(sdist.read_bytes()).hexdigest()},indent=2))

if __name__=='__main__':main()
