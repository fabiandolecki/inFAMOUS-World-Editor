"""Create a separate, undeployed A16 scene-record experiment and identity round trip."""
import hashlib
import json
from world_census import ROOT
from native_scene import parse_records,edit_translation,edit_basis


def main():
    raw=(ROOT/'staging/A16/original/A16.xpp').read_bytes()
    names=(ROOT/'staging/disc-files/PS3_GAME/USRDIR/cache/oid_manifest.txt').read_text().splitlines()
    _,records=parse_records(raw,names,'a16')
    source=next(r for r in records if names[r.resource_oid]=='CORE_BFP_A_0002')
    identity,_=edit_translation(raw,names,'a16',source.index,(0,0,0)); assert identity==raw
    candidate,report=edit_translation(raw,names,'a16',source.index,(0,0,300))
    out=ROOT/'staging/v0.2.0/scene-translation'; out.mkdir(parents=True,exist_ok=True)
    (out/'A16.xpp').write_bytes(candidate)
    report.update(source_sha256=hashlib.sha256(raw).hexdigest(),candidate_sha256=hashlib.sha256(candidate).hexdigest(),identity_roundtrip_byte_exact=True,deployed=False,archive_built=False)
    (out/'scene-translation-audit.json').write_text(json.dumps(report,indent=2)+'\n'); print(json.dumps(report,indent=2))
    rotated,rotation_report=edit_basis(raw,names,'a16',0,yaw_degrees=15,uniform_scale=1.1)
    (out/'A16-railing-basis.xpp').write_bytes(rotated)
    rotation_report.update(source_sha256=hashlib.sha256(raw).hexdigest(),candidate_sha256=hashlib.sha256(rotated).hexdigest(),deployed=False,archive_built=False)
    (out/'railing-basis-audit.json').write_text(json.dumps(rotation_report,indent=2)+'\n')


if __name__=='__main__': main()
