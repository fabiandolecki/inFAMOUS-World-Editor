"""Inspect a counted A16 array with measured record boundaries; read-only."""
from collections import Counter
import json
import math
import struct
from world_census import ROOT
from infamous_xpp_textures.xpp import parse_xpp


def main():
    raw=(ROOT/'staging/A16/original/A16.xpp').read_bytes(); p=parse_xpp(raw,len(raw))
    names=(ROOT/'staging/disc-files/PS3_GAME/USRDIR/cache/oid_manifest.txt').read_text().splitlines()
    targets=json.loads((ROOT/'reports/v0.2.0/a16-targets.json').read_text()); root=next(r['offset'] for r in targets['identity_wrappers'] if r['name']=='a16')
    base=p.data_offset+root
    first,count,end=struct.unpack_from('>3I',raw,base+0x28)
    span=end-first; stride,remainder=divmod(span,count)
    if remainder or stride!=76: raise ValueError('Measured A16 record partition changed')
    records=[struct.unpack_from('>19I',raw,p.data_offset+first+i*stride) for i in range(count)]
    columns=[]
    for col in range(19):
        values=[r[col] for r in records]; common=Counter(values).most_common(8)
        floats=[struct.unpack('>f',v.to_bytes(4,'big'))[0] for v in values]
        finite=[f for f in floats if math.isfinite(f)]
        columns.append({'byte_offset':col*4,'unique_values':len(set(values)),'common_words':[(hex(v),n) for v,n in common],'finite_float_range':[min(finite),max(finite)] if finite else None})
    previews=[]
    for i,r in enumerate(records[:8]):
        previews.append({'index':i,'words':[hex(v) for v in r],'float_values':[f if math.isfinite(f) else None for f in struct.unpack('>19f',raw[p.data_offset+first+i*stride:p.data_offset+first+(i+1)*stride])]})
    report={'schema':'aftershock-scene-array-observation-v1','package':'A16.xpp','root_payload_offset':root,'array_payload_offset':first,'next_array_payload_offset':end,'count':count,'stride_bytes':stride,'partition_exact':True,'columns':columns,'preview_records':previews,'semantics_verified':False,'native_write_support':False}
    resources=[]
    for oid,total in Counter(r[1] for r in records).most_common():
        resources.append({'oid':oid,'name_candidate':names[oid] if oid<len(names) else None,'instances':total,'present_as_resource_wrapper':any(w['oid']==oid for w in targets['identity_wrappers'])})
    placements=[]
    for i,r in enumerate(records):
        values=struct.unpack_from('>12f',raw,p.data_offset+first+i*stride+20)
        basis=[values[j:j+3] for j in (0,3,6)]; lengths=[math.sqrt(sum(v*v for v in row)) for row in basis]
        dots=[sum(basis[a][k]*basis[b][k] for k in range(3)) for a,b in ((0,1),(0,2),(1,2))]
        placements.append({'index':i,'instance_oid_candidate':r[0],'instance_name_candidate':names[r[0]] if r[0]<len(names) else None,'resource_oid_candidate':r[1],'resource_name_candidate':names[r[1]] if r[1]<len(names) else None,'basis_3x3_candidate':list(values[:9]),'position_candidate':list(values[9:]),'basis_row_lengths':lengths,'basis_row_pair_dots':dots,'orthogonal_rows_within_0_001':all(abs(dot)<.001 for dot in dots)})
    report['resource_id_candidates']=resources; report['placements_candidate']=placements
    report['field_hypothesis']={'0x00':'instance name OID candidate','0x04':'resource name OID candidate','0x08':'unknown word','0x0c':'optional data pointer candidate','0x10':'optional count candidate','0x14':'nine float32 basis values, orientation/scale convention unverified','0x38':'three float32 translation candidates','0x44':'constant observed 0xffff0fff','0x48':'unknown flags'}
    (ROOT/'reports/v0.2.0/scene-record-probe.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print('COUNT',count,'STRIDE',stride,'SPAN',span)
    for row in previews[:3]: print(json.dumps(row))
    for c in columns: print(c['byte_offset'],c['unique_values'],c['common_words'][:3])
    print('RESOURCES',json.dumps(resources[:12]))
    print('BUILDING CANDIDATES',json.dumps([r for r in placements if r['resource_name_candidate'] and 'core' in r['resource_name_candidate'].lower()])[:4500])
    print('ORTHOGONAL ROWS',sum(r['orthogonal_rows_within_0_001'] for r in placements),'/',count)


if __name__=='__main__': main()
