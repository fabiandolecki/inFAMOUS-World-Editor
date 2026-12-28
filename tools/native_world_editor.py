"""Experimental native scene editor: inspect and isolate fixed-allocation edits.

No duplicate/append/transfer writer is supplied. Native transformations still
require independent visual and physics testing. Build never deploys a patch.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
from world_census import ROOT
from native_scene import parse_records,edit_translation,edit_basis
from infamous_xpp_textures.psarc import extract_entry,rebuild_archive,iter_archive_entries,read_manifest


def digest(path):
    with Path(path).open('rb') as stream: return hashlib.file_digest(stream,'sha256').hexdigest()


def source_for(cell):
    if not re.fullmatch('[ABC][0-9]+',cell): raise ValueError('Select an existing numeric A/B/C cell')
    inventory=json.loads((ROOT/'reports/game-inventory.json').read_text()); entry='/'+cell+'.xpp'
    matches=[Path(a['path']) for a in inventory['archives'] if entry in a['entries']]
    if len(matches)!=1: raise ValueError('Cell archive ownership is ambiguous or missing')
    return matches[0],entry


def read_cell(cell):
    archive,entry=source_for(cell)
    staged=ROOT/'staging/v0.3.0'/cell/'original'/f'{cell}.xpp'
    raw=staged.read_bytes() if staged.exists() else extract_entry(archive,entry)
    expected=next(p['sha256'] for p in json.loads((ROOT/'reports/v0.2.0/world-census.json').read_text())['packages'] if p['entry']==entry)
    if hashlib.sha256(raw).hexdigest()!=expected: raise ValueError('Cell differs from recorded retail reference')
    names=(ROOT/'staging/disc-files/PS3_GAME/USRDIR/cache/oid_manifest.txt').read_text().splitlines()
    return archive,entry,raw,names


def build(cell,index,translation,yaw,scale,name):
    if not re.fullmatch('[a-z0-9_-]+',name): raise ValueError('Use a simple experiment name')
    out=ROOT/'staging/v0.3.0/experiments'/name
    if out.exists(): raise ValueError('Use a new experiment directory; previous evidence is preserved')
    archive,entry,raw,names=read_cell(cell); _,records=parse_records(raw,names,cell.lower())
    if not 0<=index<len(records): raise ValueError('Record out of range')
    candidate=raw; edits=[]
    if any(translation): candidate,audit=edit_translation(candidate,names,cell.lower(),index,translation); edits.append(audit)
    if yaw or scale!=1: candidate,audit=edit_basis(candidate,names,cell.lower(),index,yaw,scale); edits.append(audit)
    if not edits: raise ValueError('Specify a translation, yaw or scale')
    slot=1 if archive.name=='infamous1.psarc_s' else 2
    backup=ROOT/'backups/pre-v03-test/archives'/archive.name; backup.parent.mkdir(parents=True,exist_ok=True)
    original_hash=digest(archive)
    if not backup.exists(): shutil.copy2(archive,backup)
    if digest(backup)!=original_hash: raise ValueError('Installed archive differs from protected v0.3 source backup')
    if extract_entry(backup,entry)!=raw: raise ValueError('Archived cell differs from exact reference')
    out.mkdir(parents=True); package=out/(cell+'.xpp'); package.write_bytes(candidate)
    receipt={'schema':'aftershock-native-scene-edit-v1','cell':cell,'scene_record':index,'source_sha256':hashlib.sha256(raw).hexdigest(),'candidate_sha256':hashlib.sha256(candidate).hexdigest(),'edits':edits,'runtime_verified':False,'collision_modified':False}
    (out/'edit.json').write_text(json.dumps(receipt,indent=2)+'\n'); print('EDIT ISOLATED '+str(package),flush=True)
    result=out/archive.name; rebuild_archive(backup,result,{entry:candidate},require_all=True,compression_level=1)
    print('ARCHIVE BUILT; AUDITING ALL ENTRIES',flush=True)
    assert read_manifest(backup)==read_manifest(result); count=0; changed=[]
    for (old_name,old),(new_name,new) in zip(iter_archive_entries(backup),iter_archive_entries(result),strict=True):
        assert old_name==new_name
        if old!=new: changed.append(old_name); assert old_name==entry and new==candidate
        count+=1
    assert changed==[entry]
    contract={'status':'offline-audit-pass','archive_slot':slot,'source':str(archive),'backup':str(backup),'candidate':str(result),'original_sha256':original_hash,'candidate_sha256':digest(result),'changed_entries':changed,'unchanged_entries':count-1,'runtime_verified':False,'experiment':name}
    (out/'deployment-contract.json').write_text(json.dumps(contract,indent=2)+'\n')
    print(json.dumps(contract,indent=2),flush=True)
    return contract


def main():
    parser=argparse.ArgumentParser(description=__doc__); sub=parser.add_subparsers(dest='command',required=True)
    inspect=sub.add_parser('inspect'); inspect.add_argument('--cell',required=True); inspect.add_argument('--filter',default='')
    evidence=sub.add_parser('evidence', help='Show recorded archive requests and render associations')
    evidence.add_argument('--cell',required=True)
    edit=sub.add_parser('build'); edit.add_argument('--cell',required=True); edit.add_argument('--record',type=int,required=True); edit.add_argument('--translate',nargs=3,type=float,default=[0,0,0]); edit.add_argument('--yaw',type=float,default=0); edit.add_argument('--scale',type=float,default=1); edit.add_argument('--name',required=True)
    args=parser.parse_args()
    if args.command=='evidence':
        archive,entry=source_for(args.cell)
        report=ROOT/'reports/v0.3.2'
        trace=json.loads((report/'baseline-source-requests.json').read_text())
        draws=json.loads((ROOT/'reports/v0.3.1/native-draw-proofs.json').read_text())
        requests=[row for row in trace['absolute_seek_read_requests'] if entry in row['overlapping_entries']]
        matches=[row for row in draws['proofs'] if row['cell']==args.cell]
        material_evidence=report/'parking-mesh-association.json'
        material=json.loads(material_evidence.read_text()) if entry=='/C18.xpp' and material_evidence.is_file() else None
        print(json.dumps(dict(cell=args.cell,inventory_archive=str(archive),entry=entry,
                              baseline_seek_read_requests=requests,exact_vertex_index_draw_associations=matches,
                              material_association=material,
                              notes='Read requests and draw associations come from separate observations. Shared geometry can match more than one cell.'),indent=2))
    elif args.command=='inspect':
        _,_,raw,names=read_cell(args.cell); _,records=parse_records(raw,names,args.cell.lower())
        print(json.dumps([{'index':r.index,'instance':names[r.instance_oid],'resource':names[r.resource_oid],'position_candidate':r.translation,'basis_candidate':r.basis} for r in records if args.filter.lower() in names[r.resource_oid].lower()],indent=2))
    else: build(args.cell,args.record,args.translate,args.yaw,args.scale,args.name)


if __name__=='__main__': main()
