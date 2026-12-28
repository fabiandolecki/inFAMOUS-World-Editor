"""Observed counted-scene records. Semantics remain experimental until runtime tests.

No engine capability is inferred merely from writable bytes. This module only
accepts exact array partitioning and finite, orthogonal non-degenerate bases.
"""
from dataclasses import dataclass
import math
import struct
from world_census import ROOT
from infamous_xpp_textures.xpp import parse_xpp


@dataclass(frozen=True)
class SceneRecord:
    index: int
    payload_offset: int
    instance_oid: int
    resource_oid: int
    basis: tuple
    translation: tuple


def parse_records(raw,names,root_name):
    parsed=parse_xpp(raw,len(raw)); candidates=[]
    for chunk in parsed.chunks:
        if chunk.type_tag!=0x01100000 or chunk.size<0x50: continue
        base=parsed.data_offset+chunk.offset
        marker=struct.unpack_from('>I',raw,base+16)[0]; oid=struct.unpack_from('>I',raw,base+28)[0]
        if marker==0x228 and oid<len(names) and names[oid].lower()==root_name.lower(): candidates.append(chunk)
    if len(candidates)!=1: raise ValueError('Expected exactly one named scene wrapper')
    chunk=candidates[0]; start,count,end=struct.unpack_from('>3I',raw,parsed.data_offset+chunk.offset+0x28)
    if not 0<count<100000 or end-start!=count*76: raise ValueError('Unrecognized scene-array partition')
    if not chunk.offset<=start<end<=chunk.offset+chunk.size: raise ValueError('Array leaves owning object chunk')
    records=[]
    for index in range(count):
        offset=start+index*76; address=parsed.data_offset+offset
        instance,resource=struct.unpack_from('>2I',raw,address); values=struct.unpack_from('>12f',raw,address+20)
        if instance>=len(names) or resource>=len(names): raise ValueError('Unresolved name-table identity')
        if not all(math.isfinite(v) for v in values): raise ValueError('Non-finite basis/translation')
        rows=[values[i:i+3] for i in (0,3,6)]
        if any(sum(v*v for v in row)<1e-10 for row in rows): raise ValueError('Degenerate basis')
        if any(abs(sum(rows[a][k]*rows[b][k] for k in range(3)))>.001 for a,b in ((0,1),(0,2),(1,2))): raise ValueError('Non-orthogonal basis')
        records.append(SceneRecord(index,offset,instance,resource,values[:9],values[9:]))
    return parsed,records


def edit_translation(raw,names,root_name,index,delta):
    if len(delta)!=3 or not all(math.isfinite(v) for v in delta): raise ValueError('Invalid translation')
    parsed,records=parse_records(raw,names,root_name)
    if not 0<=index<len(records): raise ValueError('Record index out of range')
    record=records[index]; address=parsed.data_offset+record.payload_offset+56
    after=tuple(record.translation[i]+delta[i] for i in range(3)); output=bytearray(raw); struct.pack_into('>3f',output,address,*after)
    changed=[i for i,(a,b) in enumerate(zip(raw,output,strict=True)) if a!=b]
    assert all(address<=i<address+12 for i in changed)
    new_parsed,new_records=parse_records(output,names,root_name)
    assert parsed.chunks==new_parsed.chunks and parsed.fixups==new_parsed.fixups
    return bytes(output),{'record_index':index,'instance_name':names[record.instance_oid],'resource_name':names[record.resource_oid],'source_position':record.translation,'candidate_position':after,'changed_bytes':len(changed),'only_selected_translation_changed':True,'scene_record_count_preserved':len(records)==len(new_records),'physics_modified':False,'runtime_verified':False,'semantics':'candidate scene translation; world instance behavior unverified'}


def edit_basis(raw,names,root_name,index,yaw_degrees=0,uniform_scale=1):
    """Numerical row-basis rotation/scale experiment; engine conventions unverified."""
    if not math.isfinite(yaw_degrees) or not math.isfinite(uniform_scale) or uniform_scale<=0: raise ValueError('Invalid basis edit')
    parsed,records=parse_records(raw,names,root_name)
    if not 0<=index<len(records): raise ValueError('Record index out of range')
    record=records[index]; angle=math.radians(yaw_degrees); cosine,sine=math.cos(angle),math.sin(angle); basis=[]
    for i in (0,3,6):
        x,y,z=record.basis[i:i+3]; basis.extend(((x*cosine-y*sine)*uniform_scale,(x*sine+y*cosine)*uniform_scale,z*uniform_scale))
    address=parsed.data_offset+record.payload_offset+20; output=bytearray(raw); struct.pack_into('>9f',output,address,*basis)
    changed=[i for i,(a,b) in enumerate(zip(raw,output,strict=True)) if a!=b]; assert all(address<=i<address+36 for i in changed)
    new_parsed,new_records=parse_records(output,names,root_name); assert parsed.chunks==new_parsed.chunks and parsed.fixups==new_parsed.fixups
    assert new_records[index].translation==record.translation
    return bytes(output),{'record_index':index,'instance_name':names[record.instance_oid],'resource_name':names[record.resource_oid],'source_basis':record.basis,'candidate_basis':basis,'yaw_degrees_numerical_row_basis':yaw_degrees,'uniform_scale':uniform_scale,'changed_bytes':len(changed),'only_selected_basis_changed':True,'physics_modified':False,'bounds_modified':False,'runtime_verified':False,'semantics':'numerical basis experiment; local/world rotation convention unverified'}
