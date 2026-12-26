"""Draw images/jazz-ontology-graph.png from viewer/graph.json.  pip install networkx matplotlib"""
import os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import json, networkx as nx, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
d=json.load(open(ROOT+'/viewer/graph.json'))
N={n['id']:n for n in d['nodes']}
G=nx.Graph()
for e in d['edges']:
    if e['rel'] in ('plays',): continue
    if N[e['from']]['type'] in ('Instrument',) or N[e['to']]['type']=='Instrument': continue
    G.add_edge(e['from'],e['to'],rel=e['rel'])
G.remove_nodes_from([n for n in list(G) if N[n]['type']=='Instrument'])
band={'steve-turre','vincent-herring','eric-reed','gerald-cannon','willie-jones-iii'}
pos=nx.spring_layout(G,k=0.55/len(G)**0.5*3,iterations=400,seed=7)
import numpy as np
bl=sorted(band)
for _ in range(50):
    for i,a in enumerate(bl):
        for b in bl[i+1:]:
            d=np.array(pos[a])-np.array(pos[b]); r=np.linalg.norm(d)
            if r<0.09: pos[a]=pos[a]+d/(r+1e-9)*0.02; pos[b]=pos[b]-d/(r+1e-9)*0.02
bg='#14110f'
fig=plt.figure(figsize=(20,14),dpi=150,facecolor=bg); ax=fig.add_axes([0,0,1,0.94]); ax.set_facecolor(bg); ax.axis('off')
col={'Person':'#8fa3b8','Ensemble':'#4fb3a3','Gig':'#b58bd6','Venue':'#b58bd6','Recording':'#c9a27a'}
ecol={'playedWith':'#6b6157','influencedBy':'#a0724a','studiedWith':'#a0724a','memberOf':'#3f6e68','leaderOf':'#3f6e68'}
for u,v,a in G.edges(data=True):
    x=[pos[u][0],pos[v][0]]; y=[pos[u][1],pos[v][1]]
    hot = (u in band or v in band)
    ax.plot(x,y,color='#e0a83a' if hot else ecol.get(a['rel'],'#4a423b'),lw=1.1 if hot else .6,alpha=.75 if hot else .45,zorder=1,
            ls='--' if a['rel'] in ('influencedBy','studiedWith') else '-')
deg=dict(G.degree())
for n in G:
    t=N[n]['type']
    if n in band: c,s='#d9483b',420
    elif n=='john-coltrane': c,s='#f2c14e',520
    else: c,s=col.get(t,'#888'),18+deg[n]*9
    ax.scatter(*pos[n],s=s,c=c,zorder=3,edgecolors=bg,linewidths=.8,marker='s' if t=='Ensemble' else ('D' if t in('Gig','Venue') else 'o'))
lab=[n for n in G if n in band or n in ('john-coltrane','francis') or (N[n]['type']=='Person' and deg[n]>=7)]
lab.sort(key=lambda n:(n not in band and n not in ('john-coltrane','francis'),-deg[n]))
R=fig.canvas.get_renderer(); placed=[]
from matplotlib.transforms import Bbox
for n in list(band)+['john-coltrane','francis']:
    x,y=ax.transData.transform(pos[n]); r=(26 if n!='francis' else 12)*fig.dpi/72/2+4
    placed.append(Bbox([[x-r,y-r],[x+r,y+r]]))
def ok(t):
    bb=t.get_window_extent(R).expanded(1.04,1.1)
    return not any(bb.overlaps(o) for o in placed)
for n in lab:
    big = n in band or n=='john-coltrane'
    text = 'Francis (listener)' if n=='francis' else N[n]['label']
    if big:
        c=np.mean([pos[b] for b in band],axis=0); v=np.array(pos[n])-c; v=v/(np.linalg.norm(v)+1e-9)
        cands=[((v[0]*40,v[1]*34),'left' if v[0]>0.3 else ('right' if v[0]<-0.3 else 'center'),'center')]
        cands+=[((0,26),'center','center'),((0,-26),'center','center'),((24,0),'left','center'),((-24,0),'right','center')]
    else:
        cands=[((0,9),'center','bottom'),((0,-9),'center','top'),((10,0),'left','center'),((-10,0),'right','center'),((0,22),'center','bottom'),((0,-22),'center','top')]
    for k,(off,ha,va) in enumerate(cands):
        t=ax.annotate(text,pos[n],xytext=off,textcoords='offset points',ha=ha,va=va,
            fontsize=15 if big else (12 if n=='francis' else 9.5),fontweight='bold' if big or n=='francis' else 'normal',
            color='#f1e8da' if big else ('#8fd0ff' if n=='francis' else '#cfc4b6'),zorder=4,
            bbox=dict(boxstyle='round,pad=0.2',fc=bg,ec='none',alpha=.75))
        if ok(t) or k==len(cands)-1: break
        t.remove()
    placed.append(t.get_window_extent(R))
fig.text(.02,.965,'The jazz ontology: %d musicians, bands and shows, %d relations'%(G.number_of_nodes(),G.number_of_edges()),color='#f1e8da',fontsize=26,fontweight='bold',va='center')
from matplotlib.lines import Line2D
L=[Line2D([],[],marker='o',ls='',color='#d9483b',ms=12,label='Dec 24, 2026 band at Smoke'),Line2D([],[],marker='o',ls='',color='#f2c14e',ms=12,label='John Coltrane'),
   Line2D([],[],marker='o',ls='',color='#8fa3b8',ms=8,label='Musician (size = connections)'),Line2D([],[],marker='s',ls='',color='#4fb3a3',ms=8,label='Band / ensemble'),
   Line2D([],[],marker='D',ls='',color='#b58bd6',ms=8,label='Show / venue'),Line2D([],[],marker='o',ls='',color='#c9a27a',ms=8,label='Recording'),Line2D([],[],color='#e0a83a',lw=2,label="The band's own links"),
   Line2D([],[],color='#a0724a',lw=1.5,ls='--',label='Influenced by / studied with')]
lg=ax.legend(handles=L,loc='lower left',frameon=False,fontsize=12,labelcolor='#cfc4b6'); 
fig.text(.98,.015,'Sources cited per link in the ontology. CC BY 4.0',color='#8a7f74',fontsize=10,ha='right')
fig.savefig(ROOT+'/images/jazz-ontology-graph.png',facecolor=bg)
print(G.number_of_nodes(),G.number_of_edges())
