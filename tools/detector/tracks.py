import json,numpy as np
d=json.load(open('event.json'))
def one(ev):
    e=d[ev]; mh=np.array([h['pos'] if isinstance(h,dict) else h for h in e['Hits']['MuonHits']],float)/1000 if e['Hits']['MuonHits'] else np.zeros((0,3))
    out=[]
    for t in e['Tracks']['LongTracks']:
        p=np.array(t['pos'],float)/1000; p=p[np.argsort(p[:,2])]; a,b=p[-2],p[-1]; s=(b-a)/(b[2]-a[2]); st=0
        for z0,z1 in ((15,15.6),(16.2,16.8),(17.4,18),(18.6,19.2)):
            m=mh[(mh[:,2]>z0)&(mh[:,2]<z1)]
            if len(m):
                q=b+s*(m[:,2:3]-b[2]); w=.18+.25*0
                if ((abs(m[:,0]-q[:,0])<.35)&(abs(m[:,1]-q[:,1])<.35)).any(): st+=1
        out.append((p,st,s,t.get('chi2')))
    return out,mh
if __name__=='__main__':
    print(type(d['EVENT-6718861-6003']['Hits']['MuonHits'][0]),str(d['EVENT-6718861-6003']['Hits']['MuonHits'][0])[:200])
    for ev in d:
        o,mh=one(ev); print(ev,len(o),'muon-station matches',sorted([x[1] for x in o])[-8:], 'x range at 14m',[round(x[0][-1][0],1) for x in o if x[1]>=3], 'points z',o[0][0][:,2].round(2))
