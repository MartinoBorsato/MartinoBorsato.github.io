import bpy, bmesh, json, numpy as np, math, sys, time
IDX=json.load(open('/home/claude/geo/parts/index.json')); NAME={v['name']:int(k) for k,v in IDX.items()}
def load(i):
    p=np.fromfile(f'/home/claude/geo/parts/{i}.pos',np.float32).reshape(-1,3).astype(np.float64)/1000; t=np.fromfile(f'/home/claude/geo/parts/{i}.idx',np.uint32).reshape(-1,3); return p,t
def weld(p,t,q=5e-4):
    k=np.round(p/q).astype(np.int64); _,first,inv=np.unique(k,axis=0,return_index=True,return_inverse=True); inv=inv.reshape(-1)
    t=inv[t]; t=t[(t[:,0]!=t[:,1])&(t[:,1]!=t[:,2])&(t[:,0]!=t[:,2])]
    s=np.sort(t,1); _,u=np.unique(s,axis=0,return_index=True); return p[first],t[np.sort(u)]
def comps(n,t):
    par=np.arange(n)
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    e=np.r_[t[:,[0,1]],t[:,[1,2]]]; return connected_components(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(n,n)),directed=False)[1]
