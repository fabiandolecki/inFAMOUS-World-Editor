"""Compare observed scene-record partition and coordinate ranges across map cells."""
from collections import Counter
import json
from pathlib import Path
from world_census import ROOT
from native_scene import parse_records
from infamous_xpp_textures.psarc import extract_entry


def main():
    names=(ROOT/'staging/disc-files/PS3_GAME/USRDIR/cache/oid_manifest.txt').read_text().splitlines()
    census=json.loads((ROOT/'reports/v0.2.0/world-census.json').read_text()); packages=[]
    for item in census['packages']:
        archive=Path(item['archive'])
        if archive.name=='infamous1.psarc_s': archive=ROOT/'backups/pre-sign-test/archives/infamous1.psarc_s'
        raw=extract_entry(archive,item['entry']); root_name=Path(item['entry']).stem.lower()
        row={'entry':item['entry'],'scene_root_candidate':root_name}
        try:
            _,records=parse_records(raw,names,root_name)
            row.update(status='observed-structure-match',count=len(records),translation_min=[min(r.translation[i] for r in records) for i in range(3)],translation_max=[max(r.translation[i] for r in records) for i in range(3)],unique_resources=len({r.resource_oid for r in records}),building_resources=[{'record':r.index,'resource':names[r.resource_oid],'position':r.translation,'basis':r.basis} for r in records if 'core_bfp' in names[r.resource_oid].lower()])
        except ValueError as error: row.update(status='unrecognized',reason=str(error))
        packages.append(row); print(item['entry'],row['status'],row.get('count'),flush=True)
    result={'schema':'aftershock-scene-family-census-v1','packages':packages,'status_counts':dict(Counter(p['status'] for p in packages)),'world_units_verified':False,'world_origin_verified':False,'neon_area_m2':None,'interpretation':'Per-package translation candidates only; do not union these ranges into island dimensions without verified cell-to-world transforms.'}
    (ROOT/'reports/v0.2.0/scene-family-census.json').write_text(json.dumps(result,indent=2)+'\n'); print(result['status_counts'])


if __name__=='__main__': main()
