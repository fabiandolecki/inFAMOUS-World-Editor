"""Alternative known-visible prop lead in EMPIRE; creates an undeployed candidate."""
import hashlib
import json
from world_census import ROOT,inspect
from native_mesh_patch import patch


def main():
    raw=(ROOT/'staging/EMPIRE/original/EMPIRE.xpp').read_bytes()
    names=(ROOT/'staging/disc-files/PS3_GAME/USRDIR/cache/oid_manifest.txt').read_text().splitlines(); data=inspect(raw,names)
    wrappers=sorted(data['identity_wrappers'],key=lambda w:w['offset'])
    root=next(w for w in wrappers if w['name']=='uo_messenger_respawn_gurney')
    end=min(w['offset'] for w in wrappers if w['offset']>root['offset'])
    sections=[s for s in data['static_sections'] if root['offset']<=s['record_offset']<end]
    report={'resource':root,'wrapper_end':end,'sections':sections,'runtime_target_hypothesis':'The gurney beside Cole in the recorded baseline may use this resource. The name and appearance alone are not a proved runtime binding.','runtime_verified':False,'deployed':False}
    out=ROOT/'staging/v0.2.0/gurney-probe'; out.mkdir(parents=True,exist_ok=True)
    if sections:
        candidate,audit=patch(raw,[s['record_offset'] for s in sections],translation=(0,0,100))
        (out/'EMPIRE.xpp').write_bytes(candidate)
        report.update(mesh_audit=audit,candidate_sha256=hashlib.sha256(candidate).hexdigest(),source_sha256=hashlib.sha256(raw).hexdigest())
    (ROOT/'reports/v0.2.0/gurney-geometry-probe.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'resource':root['name'],'static_sections':len(sections),'section_names':[s['name'] for s in sections],'candidate_built':bool(sections),'deployed':False},indent=2))


if __name__=='__main__': main()
