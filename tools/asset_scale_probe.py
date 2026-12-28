"""Compare dimension-labelled facade assets to measured mesh bounds, read-only."""
import json
import re
from world_census import ROOT


def main():
    census=json.loads((ROOT/'reports/v0.2.0/world-census.json').read_text()); seen=set(); samples=[]
    for package in census['packages']:
        wrappers=sorted(package['identity_wrappers'],key=lambda r:r['offset'])
        for i,wrapper in enumerate(wrappers):
            match=re.search(r'facade_(5|10|15)m_',wrapper['name'],re.I)
            if not match or wrapper['name'] in seen: continue
            end=wrappers[i+1]['offset'] if i+1<len(wrappers) else package['bytes']-package['data_offset']
            parts=[s for s in package['static_sections'] if wrapper['offset']<=s['record_offset']<end]
            if not parts: continue
            lo=[min(s['bounds'][axis] for s in parts) for axis in range(3)]; hi=[max(s['bounds'][axis+3] for s in parts) for axis in range(3)]; span=[hi[i]-lo[i] for i in range(3)]
            expected=int(match[1]); ratio=span[1]/expected
            samples.append({'resource':wrapper['name'],'package':package['entry'],'labelled_width_m_candidate':expected,'section_count':len(parts),'native_bounds_min':lo,'native_bounds_max':hi,'native_span':span,'native_y_units_per_labelled_metre':ratio,'within_5_percent_of_100':abs(ratio-100)<=5}); seen.add(wrapper['name'])
    result={'schema':'aftershock-asset-scale-observation-v1','samples':samples,'sample_count':len(samples),'within_5_percent_of_100':sum(s['within_5_percent_of_100'] for s in samples),'world_unit_scale_runtime_verified':False,'neon_area_m2':None,'interpretation':'Dimension-like resource names corroborate a unit-scale hypothesis, not a calibrated game-world measurement. Facade part ownership uses enclosing wrapper intervals and may be incomplete.'}
    (ROOT/'reports/v0.2.0/asset-scale-probe.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='samples'},indent=2)); print(json.dumps(samples[:5],indent=2))


if __name__=='__main__': main()
