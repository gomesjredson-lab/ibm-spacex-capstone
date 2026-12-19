from pathlib import Path
import pandas as pd
from dash import Dash,dcc,html,Input,Output
import plotly.express as px
df=pd.read_csv(Path(__file__).resolve().parent/'data/spacex_launch_dash.csv')
app=Dash(__name__)
sites=sorted(df['Launch Site'].unique())
app.layout=html.Div([html.H1('Falcon 9 landing outcomes'),html.P('IBM historical dashboard sample (56 launches)'),dcc.Dropdown(id='site',options=[{'label':'All sites','value':'ALL'}]+[{'label':s,'value':s} for s in sites],value='ALL',clearable=False),dcc.Graph(id='pie'),html.Label('Payload mass (kg)'),dcc.RangeSlider(0,int(df['Payload Mass (kg)'].max()+1),500,value=[0,int(df['Payload Mass (kg)'].max()+1)],id='mass'),dcc.Graph(id='scatter')],style={'maxWidth':'1100px','margin':'auto','fontFamily':'Arial'})
@app.callback(Output('pie','figure'),Output('scatter','figure'),Input('site','value'),Input('mass','value'))
def update(site,mass):
 d=df if site=='ALL' else df[df['Launch Site']==site]
 if site=='ALL':
  a=d[d['class']==1].groupby('Launch Site').size().rename('n').reset_index();p=px.pie(a,names='Launch Site',values='n',title='Distribution of successful landings by site')
 else:
  a=d['class'].value_counts().rename_axis('class').reset_index(name='n');p=px.pie(a,names='class',values='n',title=f'Landing outcomes at {site}')
 d=d[d['Payload Mass (kg)'].between(*mass)]
 return p,px.scatter(d,x='Payload Mass (kg)',y='class',color='Booster Version Category',hover_data=['Flight Number','Launch Site'],title='Payload and landing outcome')
if __name__=='__main__':app.run(debug=False)
