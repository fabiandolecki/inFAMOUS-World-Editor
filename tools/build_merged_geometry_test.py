"""Isolate one cell's merged render resource as an alternative to scene edits."""
import hashlib
import json
from pathlib import Path
from world_census import ROOT
from native_mesh_patch import patch
from infamous_xpp_textures.psarc import rebuild_archive,iter_archive_entries,read_manifest,extract_entry


def sha(path):
    with path.open('rb') as stream: return hashlib.file_digest(stream,'sha256').hexdigest()

def main():
    target=json.loads((ROOT/'reports/v0.3.0/A32-target.json').read_text()); package=target['package']; wrappers=package['identity_wrappers']
    owner=next(w for w in wrappers if w['name']=='A32.merged_geom'); end=min(w['offset'] for w in wrappers if w['offset']>owner['offset'])
    records=[s['record_offset'] for s in package['static_sections'] if owner['offset']<=s['record_offset']<end]
    assert len(records)==71
    raw=(ROOT/'staging/v0.3.0/A32/original/A32.xpp').read_bytes(); candidate,audit=patch(raw,records,translation=(0,0,2000))
    out=ROOT/'staging/v0.3.0/experiments/neon-a32-merged-lift-02'
    if out.exists(): raise ValueError('Preserve prior experiment')
    out.mkdir(parents=True); (out/'A32.xpp').write_bytes(candidate)
    contract1=json.loads((ROOT/'staging/v0.3.0/experiments/neon-a32-building-lift-01/deployment-contract.json').read_text()); backup=Path(contract1['backup'])
    assert sha(backup)==contract1['original_sha256']; assert extract_entry(backup,'/A32.xpp')==raw
    audit.update(experiment='neon-a32-merged-lift-02',cell='A32',resource='A32.merged_geom',translation_native_units=[0,0,2000],runtime_verified=False,interpretation='Translate recognized render vertices in the merged resource; collision and scene records remain original.')
    (out/'edit.json').write_text(json.dumps(audit,indent=2)+'\n'); print('MERGED EDIT',len(records),audit['changed_bytes'],flush=True)
    archive=out/'infamous2.psarc_s'; rebuild_archive(backup,archive,{'/A32.xpp':candidate},compression_level=1,require_all=True); print('BUILT; AUDITING',flush=True)
    assert read_manifest(backup)==read_manifest(archive); count=0; changed=[]
    for (n,a),(m,b) in zip(iter_archive_entries(backup),iter_archive_entries(archive),strict=True):
        assert n==m
        if a!=b: changed.append(n); assert n=='/A32.xpp' and b==candidate
        count+=1
    assert changed==['/A32.xpp']
    contract={**contract1,'candidate':str(archive),'candidate_sha256':sha(archive),'unchanged_entries':count-1,'experiment':'neon-a32-merged-lift-02','runtime_verified':False}
    (out/'deployment-contract.json').write_text(json.dumps(contract,indent=2)+'\n'); print(json.dumps(contract,indent=2),flush=True)

if __name__=='__main__': main()
