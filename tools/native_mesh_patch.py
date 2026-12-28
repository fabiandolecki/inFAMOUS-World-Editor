"""Constrained native static edit with byte-range proof; not an instance writer."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import sys
from world_census import ROOT
from infamous_xpp_textures.xpp import parse_xpp
from infamous_xpp_textures.mesh import find_mesh_sections


def transform_point(point,center,translation,yaw,scale):
    x,y,z=[(point[i]-center[i])*scale for i in range(3)]
    a=math.radians(yaw); x,y=x*math.cos(a)-y*math.sin(a),x*math.sin(a)+y*math.cos(a)
    return tuple(v+center[i]+translation[i] for i,v in enumerate((x,y,z)))


def patch(raw,records,translation=(0,0,0),yaw=0,scale=1):
    if not all(math.isfinite(v) for v in (*translation,yaw,scale)) or scale<=0: raise ValueError('Invalid transform')
    parsed=parse_xpp(raw,len(raw)); sections=[s for s in find_mesh_sections(raw,parsed) if s.record_offset in set(records)]
    if {s.record_offset for s in sections}!=set(records): raise ValueError('Missing section')
    out=bytearray(raw); allowed=set(); seen={}; metadata=[]
    for s in sections:
        center=tuple((s.bounds[i]+s.bounds[i+3])/2 for i in range(3)); points=[]
        for index in range(s.vertex_count):
            address=parsed.data_offset+s.position_offset+index*(12 if s.split_streams else 26)
            point=struct.unpack_from('>3f',raw,address); new=transform_point(point,center,translation,yaw,scale)
            encoded=struct.pack('>3f',*new)
            if address in seen and seen[address]!=encoded: raise ValueError('Conflicting shared vertex edit')
            seen[address]=encoded; out[address:address+12]=encoded; allowed.update(range(address,address+12)); points.append(new)
        bounds=[min(v[i] for v in points) for i in range(3)]+[max(v[i] for v in points) for i in range(3)]
        address=parsed.data_offset+s.record_offset+16; struct.pack_into('>6f',out,address,*bounds); allowed.update(range(address,address+24))
        metadata.append({'record_offset':s.record_offset,'vertices':s.vertex_count,'triangles':s.triangle_count,'old_bounds':s.bounds,'new_bounds':bounds})
    changed=[i for i,(a,b) in enumerate(zip(raw,out,strict=True)) if a!=b]
    if not changed or not set(changed)<=allowed: raise ValueError('Change range audit failed')
    after=parse_xpp(out,len(out))
    assert after.chunks==parsed.chunks and after.fixups==parsed.fixups
    assert len(find_mesh_sections(bytes(out),after))==len(find_mesh_sections(raw,parsed))
    return bytes(out),{'changed_bytes':len(changed),'changes_confined_to_positions_and_bounds':True,'sections':metadata,'native_instance_transform':False,'collision_changed':False,'normals_changed':False,'runtime_verified':False}


def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--source',type=Path,required=True); ap.add_argument('--records',nargs='+',type=lambda v:int(v,0),required=True); ap.add_argument('--translate',nargs=3,type=float,default=[0,0,0]); ap.add_argument('--yaw',type=float,default=0); ap.add_argument('--scale',type=float,default=1); ap.add_argument('--output',type=Path,required=True); args=ap.parse_args()
    output=args.output.resolve(); root=ROOT.resolve()
    if not output.is_relative_to(root) or output==args.source.resolve() or output.exists(): raise ValueError('Use a new workspace candidate path')
    raw=args.source.read_bytes(); result,report=patch(raw,args.records,args.translate,args.yaw,args.scale)
    output.parent.mkdir(parents=True,exist_ok=True); output.write_bytes(result)
    report.update(source=str(args.source),candidate=str(output),source_sha256=hashlib.sha256(raw).hexdigest(),candidate_sha256=hashlib.sha256(result).hexdigest(),translation_native_units=args.translate,yaw_degrees=args.yaw,scale=args.scale)
    output.with_suffix('.audit.json').write_text(json.dumps(report,indent=2)+'\n'); print(json.dumps(report,indent=2))

if __name__=='__main__': main()
