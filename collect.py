"""Reproduce collection on a fixed snapshot. Optional live endpoints are separate."""
from pathlib import Path
import pandas as pd
import json,requests
from bs4 import BeautifulSoup
D=Path(__file__).resolve().parent/'data'
D.mkdir(exist_ok=True);O=D.parent/'results';O.mkdir(exist_ok=True)
BASE='https://cf-courses-data.s3.us.cloud-object-storage.appdomain.cloud/IBM-DS0321EN-SkillsNetwork'
SOURCES={f:BASE+'/datasets/'+f for f in ['API_call_spacex_api.json','dataset_part_1.csv','dataset_part_2.csv','dataset_part_3.csv','spacex_launch_geo.csv','spacex_launch_dash.csv']}
SOURCES['Spacex.csv']=BASE+'/labs/module_2/data/Spacex.csv'
for f,u in SOURCES.items():
 if not (D/f).exists():
  r=requests.get(u,timeout=60);r.raise_for_status();(D/f).write_bytes(r.content)
# Lab API endpoints: launches/past, rockets/{id}, payloads/{id}, cores/{id}, launchpads/{id}
# The frozen launch JSON contains IDs. Prepared dataset_part_1 provides historical enriched attributes.
launches=pd.json_normalize(json.loads((D/'API_call_spacex_api.json').read_text()))
print('API snapshot:',launches.shape,launches.static_fire_date_utc.iloc[0])
wiki=D/'falcon9_wikipedia.html'
if not wiki.exists():
 r=requests.get('https://en.wikipedia.org/wiki/List_of_Falcon_9_and_Falcon_Heavy_launches',timeout=30);r.raise_for_status();wiki.write_bytes(r.content)
soup=BeautifulSoup(wiki.read_text(encoding='utf8'),'html.parser')
rows=[]
for ti,t in enumerate(soup.select('table.wikitable')):
 for ri,tr in enumerate(t.select('tr')):
  cells=[' '.join(c.stripped_strings) for c in tr.find_all(['td','th'],recursive=False)]
  if cells:rows.append({'table':ti,'row':ri,'cells':json.dumps(cells,ensure_ascii=False)})
pd.DataFrame(rows).to_csv(O/'wiki_table_rows.csv',index=False)
print('Wikipedia source:',soup.title.get_text(strip=True),'tables',len(soup.select('table.wikitable')),'rows',len(rows))
