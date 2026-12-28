"""Name-table research leads for fourth-island support; no schema claims."""
import json
import re
from world_census import ROOT

names=(ROOT/'staging/disc-files/PS3_GAME/USRDIR/cache/oid_manifest.txt').read_text().splitlines()
patterns={
    'map_and_minimap':r'map_minimap|^minimap|^IS_MINIMAP$|^CLAMP_TO_MINIMAP$',
    'territory_and_island':r'TerritoryIsland|territory_border|u_map_territory|m_lOidTerritory',
    'registration_candidates':r'^CID_.*(World|Island|Region|Boundary|Sector)|^coreWorldObject$|^empire_rig$',
    'bridge_resources':r'^empire_bridges|^msn_.*bridge',
}
groups={category:[{'oid_zero_based':i,'name':name} for i,name in enumerate(names) if re.search(pattern,name,re.I)] for category,pattern in patterns.items()}
report={'schema':'aftershock-registration-research-leads-v1','groups':groups,'source':'owner oid_manifest.txt','field_layouts_decoded':False,'fourth_island_writer':False,'interpretation':'Name identities are search leads only; they do not establish capacities, field types, map coordinates or writable registration.'}
(ROOT/'reports/v0.3.0/registration-leads.json').write_text(json.dumps(report,indent=2)+'\n'); print({key:len(value) for key,value in groups.items()})
