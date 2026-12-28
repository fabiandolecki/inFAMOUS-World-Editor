"""Bounded object chunk census and affine candidates; no native writes."""
from collections import Counter
import json
import math
from pathlib import Path
import struct
import sys
from world_census import ROOT
from infamous_xpp_textures.xpp import parse_xpp

def main():
    raw=(ROOT/'staging/A16/original/A16.xpp').read_bytes(); p=parse_xpp(raw,len(raw))
    names=(ROOT/'staging/disc-files/PS3_GAME/USRDIR/cache/oid_manifest.txt').read_text().splitlines()
    chunks=[]
    for c in p.chunks:
        if c.type_tag!=0x01100000: continue
        start=p.data_offset+c.offset; oid=struct.unpack_from('>I',raw,start+28)[0] if c.size>=32 else len(names)
        label=names[oid] if oid<len(names) else None
        record={'offset':c.offset,'bytes':c.size,'label_candidate':label,'leading_words':[hex(v) for v in struct.unpack_from('>'+str(min(24,c.size//4))+'I',raw,start)]}
        if label=='a16':
            candidates=[]
            for rel in range(0,c.size-48,4):
                m=struct.unpack_from('>12f',raw,start+rel)
                if not all(math.isfinite(v) for v in m): continue
                rows=[m[0:3],m[4:7],m[8:11]]
                if all(abs(sum(rows[i][k]*rows[j][k] for k in range(3))-(i==j))<1e-4 for i in range(3) for j in range(3)):
                    if max(abs(m[i]) for i in (3,7,11))>100: candidates.append({'chunk_relative_offset':rel,'matrix_3x4':m})
            record['affine_candidates']=candidates
            record['candidate_warning']='Orthonormal numeric matches only; object ownership, conventions and writable placement are not proven.'
        chunks.append(record)
    out=ROOT/'reports/v0.2.0/placement-probe.json'; out.write_text(json.dumps({'chunks':chunks,'write_support':False},indent=2)+'\n')
    print(json.dumps([r for r in chunks if r['label_candidate'] in ('a16','A16.merged_geom','A16.merged_phys')],indent=2)[:4000])

if __name__=='__main__': main()
