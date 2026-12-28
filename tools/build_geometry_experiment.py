"""Build and audit one A16 building render-mesh translation. No deployment."""
import hashlib
import json
from pathlib import Path
from world_census import ROOT
from native_mesh_patch import patch
from infamous_xpp_textures.mesh import find_mesh_sections
from infamous_xpp_textures.xpp import parse_xpp
from infamous_xpp_textures.psarc import rebuild_archive,iter_archive_entries,read_manifest


def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    raw=(ROOT/'staging/A16/original/A16.xpp').read_bytes(); parsed=parse_xpp(raw,len(raw))
    census=json.loads((ROOT/'reports/v0.2.0/a16-targets.json').read_text())
    wrappers=census['identity_wrappers']; owner=next(r for r in wrappers if r['name']=='core_bfp_A_B_0002_CBJ')
    end=min(r['offset'] for r in wrappers if r['offset']>owner['offset'])
    records=[s.record_offset for s in find_mesh_sections(raw,parsed) if owner['offset']<=s.record_offset<end]
    assert records,'No building mesh sections in selected resource'
    result,audit=patch(raw,records,translation=(0,0,300))
    out=ROOT/'staging/v0.2.0/building-shift'; out.mkdir(parents=True,exist_ok=True)
    candidate=out/'A16.xpp'; candidate.write_bytes(result)
    audit.update(resource=owner['name'],translation_native_units=[0,0,300],interpretation='Move selected building resource render vertices upward. Scene instances and physics are untouched.',source_sha256=hashlib.sha256(raw).hexdigest(),candidate_sha256=digest(candidate))
    (out/'mesh-audit.json').write_text(json.dumps(audit,indent=2)+'\n')
    backup=ROOT/'backups/pre-sign-test/archives/infamous1.psarc_s'
    expected='0dcf47869f6755a5cd596e67481d6f4574e81a2c2494c87b1e801a1b39c0abbb'
    assert digest(backup)==expected
    archive=out/'infamous1.psarc_s'; rebuild_archive(backup,archive,{'/A16.xpp':result},require_all=True)
    assert read_manifest(backup)==read_manifest(archive)
    changed=[]; count=0
    for (name,old),(newname,new) in zip(iter_archive_entries(backup),iter_archive_entries(archive),strict=True):
        assert name==newname
        if old!=new: changed.append(name); assert name=='/A16.xpp' and new==result
        count+=1
    assert changed==['/A16.xpp']
    config=json.loads((ROOT/'project.local.json').read_text())
    contract={'status':'offline-audit-pass','source':str(Path(config['installed_game_data'])/'USRDIR/cache/psarc/install1/infamous1.psarc_s'),'backup':str(backup),'candidate':str(archive),'original_sha256':expected,'candidate_sha256':digest(archive),'changed_entries':changed,'unchanged_entries':count-1,'runtime_verified':False,'experiment':'A16 building render translation; collision unchanged'}
    (ROOT/'reports/v0.2.0/deployment-contract.json').write_text(json.dumps(contract,indent=2)+'\n')
    print(json.dumps({'sections':len(records),'changed_bytes':audit['changed_bytes'],'archive':contract},indent=2),flush=True)

if __name__=='__main__': main()
