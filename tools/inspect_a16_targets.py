from world_census import ROOT,inspect,json

names=(ROOT/'staging/disc-files/PS3_GAME/USRDIR/cache/oid_manifest.txt').read_text().splitlines()
report=inspect((ROOT/'staging/A16/original/A16.xpp').read_bytes(),names)
out=ROOT/'reports/v0.2.0'; out.mkdir(parents=True,exist_ok=True)
(out/'a16-targets.json').write_text(json.dumps(report,indent=2)+'\n')
for section in report['static_sections'][-40:]:
    print(hex(section['record_offset']),section['name'],section['vertex_count'],[round(v,1) for v in section['bounds']])
print('WRAPPERS',json.dumps(report['identity_wrappers'][:15]))
