"""Reproduce all analysis from the official IBM snapshots; no private data."""
from pathlib import Path
import json, sqlite3, math, sys, hashlib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split, GridSearchCV, StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn.metrics import accuracy_score, balanced_accuracy_score, confusion_matrix, precision_score, recall_score
import folium
from folium.plugins import MarkerCluster
import plotly.express as px
from bs4 import BeautifulSoup
import requests
B=Path(__file__).resolve().parent; D=B/'data'; O=B/'results'; O.mkdir(exist_ok=True)
raw=pd.read_csv(D/'dataset_part_1.csv'); official=pd.read_csv(D/'dataset_part_2.csv')
raw['Class']=raw.Outcome.str.split().str[0].eq('True').astype(int)
pd.testing.assert_series_equal(raw.Class,official.Class)
df=raw.copy();df['Year']=pd.to_datetime(df.Date).dt.year
assert len(df)==90 and df.Class.sum()==60
def group(col):return df.groupby(col).Class.agg(n='size',success='sum',rate='mean').reset_index()
site=group('LaunchSite');orbit=group('Orbit');year=group('Year')
for n,x in [('sites',site),('orbits',orbit),('years',year)]:x.to_csv(O/(n+'.csv'),index=False)
features=['FlightNumber','PayloadMass','Orbit','LaunchSite','Flights','GridFins','Reused','Legs','LandingPad','Block','ReusedCount','Serial']
X=pd.get_dummies(df[features],columns=['Orbit','LaunchSite','LandingPad','Serial','GridFins','Reused','Legs'],dtype=int)
assert X.shape==(90,83)
X.to_csv(O/'features.csv',index=False)
Y=df.Class
Xtr,Xte,Ytr,Yte=train_test_split(X,Y,test_size=.2,random_state=2)
cv=StratifiedKFold(5,shuffle=True,random_state=42)
models={
'Logistic regression':(LogisticRegression(max_iter=5000,random_state=2),{'model__C':[0.01,.1,1,10]}),
'SVM':(SVC(),{'model__C':[.1,1,10],'model__kernel':['linear','rbf','sigmoid'],'model__gamma':['scale','auto']}),
'Decision tree':(DecisionTreeClassifier(random_state=2),{'model__max_depth':[2,3,4,5,8,None],'model__criterion':['gini','entropy'],'model__min_samples_split':[2,5,10]}),
'KNN':(KNeighborsClassifier(),{'model__n_neighbors':[3,5,7,9,11],'model__p':[1,2],'model__weights':['uniform','distance']})}
results=[]; matrices={}
for name,(est,grid) in models.items():
 search=GridSearchCV(Pipeline([('scale',StandardScaler()),('model',est)]),grid,cv=cv,scoring='accuracy',n_jobs=2)
 search.fit(Xtr,Ytr);p=search.predict(Xte); matrices[name]=confusion_matrix(Yte,p,labels=[0,1]).tolist()
 results.append(dict(model=name,cv_accuracy=search.best_score_,test_accuracy=accuracy_score(Yte,p),balanced_accuracy=balanced_accuracy_score(Yte,p),precision=precision_score(Yte,p,zero_division=0),recall=recall_score(Yte,p),params=search.best_params_))
best=max(results,key=lambda r:r['cv_accuracy'])
pd.DataFrame(results).to_csv(O/'model_metrics.csv',index=False)
json.dump({'models':results,'matrices':matrices,'best':best['model'],'train_n':len(Xtr),'test_n':len(Xte),'test_class_counts':Yte.value_counts().to_dict(),'majority_accuracy':float((Yte==Ytr.mode().iloc[0]).mean())},open(O/'models.json','w'),indent=2)
# data collection from the actual frozen API response
js=pd.json_normalize(json.load(open(D/'API_call_spacex_api.json')))
subset=js[js.cores.map(len).eq(1)&js.payloads.map(len).eq(1)].copy()
subset=subset[pd.to_datetime(subset.date_utc).dt.date<=pd.Timestamp('2020-11-13').date()]
subset.to_csv(O/'api_filtered.csv',index=False)
api_summary={'raw_records':len(js),'fields':len(js.columns),'first_static_fire_date':str(js.static_fire_date_utc.iloc[0]),'single_core_payload_until_cutoff':len(subset),'prepared_falcon9_rows':len(raw),'landing_pad_missing':int(raw.LandingPad.isna().sum())}
wiki_path=D/'falcon9_wikipedia.html'
if wiki_path.exists():
 soup=BeautifulSoup(wiki_path.read_text(encoding='utf8'),'html.parser')
 tables=soup.select('table.wikitable')
 api_summary.update(wiki_title=soup.title.get_text(strip=True) if soup.title else '',wiki_tables=len(tables))
else:api_summary.update(wiki_title=None,wiki_tables=None)
json.dump(api_summary,open(O/'collection.json','w'),indent=2)
# SQL data, distinct snapshot (101 rows).
sql=pd.read_csv(D/'Spacex.csv');sql.columns=sql.columns.str.strip();sql=sql.apply(lambda c:c.str.strip() if c.dtype=='object' else c)
con=sqlite3.connect(O/'spacex.sqlite');sql.to_sql('SPACEXTBL',con,if_exists='replace',index=False)
queries={
'sites':"SELECT DISTINCT Launch_Site FROM SPACEXTBL ORDER BY Launch_Site",
'ccafs':"SELECT Date, Booster_Version, Launch_Site FROM SPACEXTBL WHERE Launch_Site LIKE 'CCA%' ORDER BY Date LIMIT 5",
'nasa_payload':"SELECT SUM(PAYLOAD_MASS__KG_) AS Total_Payload_Mass FROM SPACEXTBL WHERE Customer='NASA (CRS)'",
'f9_v11_mean':"SELECT AVG(PAYLOAD_MASS__KG_) AS Avg_Payload_Mass FROM SPACEXTBL WHERE Booster_Version LIKE 'F9 v1.1%'",
'first_ground_success':"SELECT MIN(Date) AS First_Ground_Pad_Success FROM SPACEXTBL WHERE Landing_Outcome='Success (ground pad)'",
'drone_success':"SELECT Booster_Version, PAYLOAD_MASS__KG_, Date FROM SPACEXTBL WHERE Landing_Outcome='Success (drone ship)' AND PAYLOAD_MASS__KG_ BETWEEN 4000 AND 6000 ORDER BY Date",
'mission_outcomes':"SELECT Mission_Outcome, COUNT(*) AS n FROM SPACEXTBL GROUP BY Mission_Outcome ORDER BY n DESC",
'max_payload':"SELECT Booster_Version, PAYLOAD_MASS__KG_, Date FROM SPACEXTBL WHERE PAYLOAD_MASS__KG_=(SELECT MAX(PAYLOAD_MASS__KG_) FROM SPACEXTBL) ORDER BY Date",
'2015_failures':"SELECT Date, Launch_Site, Landing_Outcome FROM SPACEXTBL WHERE substr(Date,1,4)='2015' AND Landing_Outcome LIKE 'Failure%' ORDER BY Date",
'landing_rank':"SELECT Landing_Outcome, COUNT(*) AS n FROM SPACEXTBL WHERE Date BETWEEN '2010-06-04' AND '2017-03-20' GROUP BY Landing_Outcome ORDER BY n DESC",
'site_summary':"SELECT Launch_Site, COUNT(*) AS missions, SUM(CASE WHEN Mission_Outcome LIKE 'Success%' THEN 1 ELSE 0 END) AS mission_success, ROUND(100.0*SUM(CASE WHEN Mission_Outcome LIKE 'Success%' THEN 1 ELSE 0 END)/COUNT(*),1) AS mission_success_pct, SUM(PAYLOAD_MASS__KG_) AS payload_kg FROM SPACEXTBL GROUP BY Launch_Site ORDER BY missions DESC",
'year_summary':"SELECT substr(Date,1,4) AS year, COUNT(*) AS missions, SUM(CASE WHEN Mission_Outcome LIKE 'Success%' THEN 1 ELSE 0 END) AS mission_success FROM SPACEXTBL GROUP BY year ORDER BY year"
}
with open(B/'queries.sql','w') as f:
 for k,q in queries.items():f.write('-- '+k+'\n'+q+';\n\n')
sql_results={}
for k,q in queries.items():
 t=pd.read_sql_query(q,con);t.to_csv(O/('sql_'+k+'.csv'),index=False);sql_results[k]=t.to_dict('records')
json.dump(sql_results,open(O/'sql_results.json','w'),indent=2)
# Consistent visual system
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':13,'axes.facecolor':'#ffffff','figure.facecolor':'#ffffff','axes.spines.top':False,'axes.spines.right':False,'axes.labelcolor':'#26374a','xtick.color':'#26374a','ytick.color':'#26374a'})
N='#12344b'; GREEN='#058b8c'; FAIL='#cf5f49'
def finish(fig,name):
 fig.tight_layout(pad=1.3);fig.savefig(O/(name+'.png'),dpi=150,bbox_inches='tight');plt.close(fig)
def scatter(x,y,n,xlabel,ylabel):
 fig,ax=plt.subplots(figsize=(10,4.5))
 for c,lab,color in [(0,'Unsuccessful / no attempt',FAIL),(1,'Successful landing',GREEN)]:
  a=df[df.Class==c];ax.scatter(a[x],a[y],label=lab,c=color,alpha=.78,s=38,edgecolors='white',linewidths=.3)
 ax.set(xlabel=xlabel,ylabel=ylabel);ax.legend(loc='best',fontsize=10,frameon=False);ax.grid(axis='x',alpha=.2);finish(fig,n)
scatter('FlightNumber','LaunchSite','flight_site','Flight number','Launch site')
scatter('PayloadMass','LaunchSite','mass_site','Payload mass (kg)','Launch site')
scatter('FlightNumber','Orbit','flight_orbit','Flight number','Orbit')
scatter('PayloadMass','Orbit','mass_orbit','Payload mass (kg)','Orbit')
def rate_bar(g,label,name):
 fig,ax=plt.subplots(figsize=(10,4.5));g=g.sort_values('rate')
 ax.barh(g[label].astype(str),g.rate*100,color=GREEN)
 for i,(_,r) in enumerate(g.iterrows()):ax.text(r.rate*100+1,i,f'{r.rate:.0%} (n={int(r.n)})',va='center',fontsize=10)
 ax.set(xlim=(0,125),xlabel='Successful landings (%)');ax.set_xticks([0,25,50,75,100]);ax.grid(axis='x',alpha=.2);finish(fig,name)
rate_bar(site,'LaunchSite','site_rate');rate_bar(orbit,'Orbit','orbit_rate')
fig,ax=plt.subplots(figsize=(10,4.5));ax.plot(year.Year,year.rate*100,'o-',color=GREEN,lw=2.5);ax.set(xlabel='Year',ylabel='Successful landings (%)',ylim=(-5,105),xticks=year.Year);ax.tick_params(axis='x',rotation=30);ax.grid(alpha=.2)
for _,r in year.iterrows():ax.annotate(f'n={int(r.n)}',(r.Year,r.rate*100),xytext=(0,8),textcoords='offset points',ha='center',fontsize=9)
finish(fig,'annual')
# Folium: actual lab coordinates and classified markers, distance between nearby sites
geo=pd.read_csv(D/'spacex_launch_geo.csv');sites=geo.groupby('Launch Site')[['Lat','Long']].first()
def distance(a,b):
 p,q=map(math.radians,[a[0],b[0]]);dp=q-p;dl=math.radians(b[1]-a[1]);h=math.sin(dp/2)**2+math.cos(p)*math.cos(q)*math.sin(dl/2)**2;return 6371*2*math.asin(math.sqrt(h))
m=folium.Map(location=[34,-95],zoom_start=4,tiles='OpenStreetMap')
cl=MarkerCluster(name='Launch records').add_to(m)
for k,r in sites.iterrows():folium.CircleMarker([r.Lat,r.Long],radius=10,color='#12344b',fill=True,tooltip=k).add_to(m)
for _,r in geo.iterrows():folium.Marker([r.Lat,r.Long],popup=f"Flight {r['Flight Number']} — class {r['class']}",icon=folium.Icon(color='green' if r['class']==1 else 'red')).add_to(cl)
a=sites.loc['CCAFS LC-40'];b=sites.loc['CCAFS SLC-40'];c=sites.loc['KSC LC-39A'];dist=distance(a,c)
folium.PolyLine([a.tolist(),c.tolist()],color='blue',tooltip=f'{dist:.2f} km').add_to(m);folium.LayerControl().add_to(m);m.save(O/'launch_map.html')
# Focused map preview: true coordinates, no invented coastline/landmarks
fig,axs=plt.subplots(1,2,figsize=(10,4.6),gridspec_kw={'width_ratios':[1,1.2]})
for k,r in sites.iterrows():
 axs[0].scatter(r.Long,r.Lat,color=GREEN,s=65);axs[0].annotate('Florida pads' if k=='KSC LC-39A' else ('VAFB' if 'VAFB' in k else ''),(r.Long,r.Lat),xytext=(4,6),textcoords='offset points',fontsize=10)
for k,r in sites.drop('VAFB SLC-4E').iterrows():
 axs[1].scatter(r.Long,r.Lat,color=GREEN,s=65);axs[1].annotate(k,(r.Long,r.Lat),xytext=(9,(-10 if k=='CCAFS LC-40' else 9)),textcoords='offset points',fontsize=9)
axs[1].plot([a.Long,c.Long],[a.Lat,c.Lat],color=N,ls='--');axs[1].set_xlim(-80.66,-80.55);axs[1].set_ylim(28.55,28.63);axs[1].set_title(f'Florida detail: {dist:.2f} km pad-to-pad',fontsize=13)
for ax in axs:ax.set(xlabel='Longitude',ylabel='Latitude');ax.grid(alpha=.25);ax.ticklabel_format(useOffset=False)
finish(fig,'map')
g=geo.groupby(['Launch Site','class']).size().unstack(fill_value=0)
fig,ax=plt.subplots(figsize=(10,4.5));ax.barh(g.index,g[0],color=FAIL,label='Class 0');ax.barh(g.index,g[1],left=g[0],color=GREEN,label='Class 1');ax.legend(frameon=False);ax.set(xlabel='Launch records');finish(fig,'map_counts')
json.dump({'site_coords':sites.reset_index().to_dict('records'),'dist_km':dist,'site_class_counts':g.to_dict(),'records':len(geo)},open(O/'geo.json','w'),indent=2)
dash=pd.read_csv(D/'spacex_launch_dash.csv');counts=dash[dash['class']==1].groupby('Launch Site').size().sort_values(ascending=False)
fig,ax=plt.subplots(figsize=(7.5,4.5));ax.pie(counts,labels=counts.index,autopct='%1.0f%%',colors=['#058b8c','#4279b6','#e2ac50','#93a4ad'][:len(counts)],wedgeprops={'width':.56,'edgecolor':'white'},textprops={'fontsize':11});ax.set_title(f'Share of {int(counts.sum())} successful landings',fontsize=14);finish(fig,'dash_pie')
fig,ax=plt.subplots(figsize=(10,4.5));cats=dash['Booster Version Category'].unique()
for i,k in enumerate(cats):
 a=dash[dash['Booster Version Category']==k];ax.scatter(a['Payload Mass (kg)'],a['class']+(i-(len(cats)-1)/2)*.027,s=38,label=k,alpha=.8)
ax.set(xlabel='Payload mass (kg)',ylabel='Landing class',yticks=[0,1],ylim=(-.14,1.14));ax.legend(title='Booster version',frameon=False,ncol=3,fontsize=10);ax.grid(alpha=.2);finish(fig,'dash_scatter')
p=px.scatter(dash,x='Payload Mass (kg)',y='class',color='Booster Version Category',hover_data=['Launch Site','Flight Number']);p.write_html(O/'payload_interactive.html',include_plotlyjs=True)
px.pie(counts.rename('success').reset_index(),names='Launch Site',values='success').write_html(O/'success_interactive.html',include_plotlyjs=True)
# Model charts and actual confusion matrix
mr=pd.DataFrame(results);fig,ax=plt.subplots(figsize=(10,4.5));ix=np.arange(len(mr));ax.bar(ix-.18,mr.cv_accuracy*100,.36,label='5-fold CV',color=N);ax.bar(ix+.18,mr.test_accuracy*100,.36,label='Holdout test',color=GREEN)
for j,r in mr.iterrows():
 for shift,k in [(-.18,'cv_accuracy'),(.18,'test_accuracy')]:ax.text(j+shift,r[k]*100+1,f'{r[k]:.1%}',ha='center',fontsize=10)
ax.set(xticks=ix,xticklabels=mr.model,ylabel='Accuracy (%)',ylim=(0,110));ax.legend(frameon=False);finish(fig,'model_accuracy')
cm=np.array(matrices[best['model']]);fig,ax=plt.subplots(figsize=(6,4.5));ax.imshow(cm,cmap='Blues',vmin=0)
for i in range(2):
 for j in range(2):ax.text(j,i,str(cm[i,j]),ha='center',va='center',fontsize=27,color='white' if cm[i,j]>cm.max()/2 else N)
ax.set(xticks=[0,1],yticks=[0,1],xticklabels=['Class 0','Class 1'],yticklabels=['Class 0','Class 1'],xlabel='Predicted',ylabel='Actual');finish(fig,'confusion')
print(json.dumps({'collection':api_summary,'best':best,'matrices':matrices,'geo_distance':dist,'dash_success':counts.to_dict()},indent=2))
