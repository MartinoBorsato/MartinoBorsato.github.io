"""Long tracks of one simulated event, as (points in metres ordered along the beam, is it a muon)."""
import json,numpy as np
d=json.load(open('event.json'))
def one(ev):
    out=[]
    for t in d[ev]['Tracks']['LongTracks']:
        p=np.array(t['pos'],float)/1000; p=p[np.argsort(p[:,2])]; out.append((p,p[-1][2]>19))   # only muons are drawn to 20 m, the others stop at the calorimeters
        assert (p[-1][2]<19) or t['id']=='muon'
    return out
