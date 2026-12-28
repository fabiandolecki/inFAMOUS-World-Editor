"""Read native static sections and identity labels; never infer world placement."""
import argparse
from collections import Counter, defaultdict
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import re
import struct
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'vendor/infamous-xpp-textures/src'))
from infamous_xpp_textures.psarc import iter_archive_entries
from infamous_xpp_textures.xpp import parse_xpp
from infamous_xpp_textures.mesh import find_mesh_sections


def inspect(data,names):
    parsed=parse_xpp(data,len(data)); sections=[]
    for section in find_mesh_sections(data,parsed):
        record=asdict(section); record['name']=names[section.oid] if section.oid<len(names) else None
        sections.append(record)
    identities=[]
    for chunk in parsed.chunks:
        if chunk.type_tag==0x01100000 and chunk.size>=32:
            marker,_,_,oid=struct.unpack_from('>4I',data,parsed.data_offset+chunk.offset+16)
            if marker==0x228 and oid<len(names): identities.append({'offset':chunk.offset,'oid':oid,'name':names[oid]})
    return {'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'data_offset':parsed.data_offset,
            'chunk_types':dict(Counter(hex(c.type_tag) for c in parsed.chunks)),'fixups':parsed.fixup_count,
            'identity_wrappers':identities,'static_sections':sections,
            'bounds_space':'raw mesh section coordinates; world transform not proven'}


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--all-cells',action='store_true'); opts=parser.parse_args()
    config=json.loads((ROOT/'project.local.json').read_text()); inv=json.loads((ROOT/'reports/game-inventory.json').read_text())
    names=(ROOT/'staging/disc-files/PS3_GAME/USRDIR/cache/oid_manifest.txt').read_text(errors='replace').splitlines()
    out=ROOT/'reports/v0.2.0'; out.mkdir(parents=True,exist_ok=True)
    packages=[]
    for archive in inv['archives']:
        for name,data in iter_archive_entries(archive['path']):
            wanted=bool(re.fullmatch(r'/[ABC]\d+\.xpp',name,re.I)) if opts.all_cells else name in ('/A16.xpp','/EMPIRE.xpp')
            if not wanted: continue
            record=inspect(data,names); record.update(entry=name,archive=archive['path']); packages.append(record)
            print(name,len(record['static_sections']),flush=True)
    report={'schema':'aftershock-native-census-v1','game_files_modified':False,'world_coordinate_system_verified':False,'neon_area_m2':None,'packages':packages}
    (out/'world-census.json').write_text(json.dumps(report,indent=2)+'\n')
    groups=defaultdict(list)
    for p in packages:
        for section in p['static_sections']: groups[section['name']].append((p['entry'],section))
    print('PACKAGES',len(packages),'SECTIONS',sum(len(p['static_sections']) for p in packages),'UNIQUE_NAMES',len(groups))
    print(json.dumps({k:[{'entry':e,'bounds':s['bounds'],'record':hex(s['record_offset'])} for e,s in v[:2]] for k,v in groups.items() if k and any(t in k.lower() for t in ('building','house','bldg','warehouse','sign','transformer'))},indent=2)[:6000])


if __name__=='__main__': main()
