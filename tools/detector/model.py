from scene import *
# part, colour key, how to open it:  half = keep components on the far side, cut = slice at x=0 and close the cut, whole
P=[('VP > Tank','steel','cut'),('VP > Left > Modules > Substrate','silicon','whole'),('VP > Left > Structure','steel','whole'),
 ('Rich1 > Support','rich','cut'),('Rich1 > Mag','rich','cut'),('Rich1 > Mirror2','mirror','half'),('Rich1 > ExitWall','rich2','cut'),
 ('UT > Fibers > aXLayer','track','half'),('UT > Fibers > aULayer','track','half'),('UT > Fibers > bVLayer','track','half'),('UT > Fibers > bXLayer','track','half'),('UT > Frame','track2','cut'),
 ('Magnet > Support','yoke','cut'),('Magnet > Coil','coil','cut')]
for s in ('50','51','62'):
    P+=[(f'FT > Station{s} > {l}','track','half') for l in ('X1','U','V','X2')]
P+=[('Rich2 > Support','rich','half'),('Rich2 > Box','rich2','half'),('Rich2 > Hex Mirrors','mirror','half'),('Rich2 > Sec Mirrors','mirror','half'),('Rich2 > HPD','gold','half'),
 ('Ecal > Outer','ecal','half'),('Ecal > Middle','ecal2','half'),('Ecal > Inner','ecal3','half'),
 ('Hcal > Outer','hcal','half'),('Hcal > Inner','hcal2','half'),
 ('Muon > M2','muon','half'),('Muon > Filter1','iron','cut'),('Muon > M3','muon','half'),('Muon > Filter2','iron','cut'),('Muon > M4','muon','half'),('Muon > Filter3','iron','cut'),('Muon > M5','muon','half'),
 ('BeamPipe > Rich1Pipe','pipe','whole'),('BeamPipe > UTPipe','pipe','whole'),('BeamPipe > FTPipe','pipe','whole'),('BeamPipe > Rich2Pipe','pipe','whole')]
from shapely.geometry import LineString, Polygon
from shapely.ops import polygonize, unary_union
import mapbox_earcut as earcut
def cut(p,t,x0=0.0,allin=False):
    """keep x > x0 of one closed component and close the opening"""
    d=p[:,0]-x0; d[np.abs(d)<1e-6]=1e-6; s=d[t]>0; n=s.sum(1); P=list(map(tuple,p)); F=[tuple(f) for f in t[n==3]]; seg=[]; cache={}
    def mid(i,j):
        k=(min(i,j),max(i,j))
        if k not in cache:
            w=d[i]/(d[i]-d[j]); P.append(tuple(p[i]+w*(p[j]-p[i]))); cache[k]=len(P)-1
        return cache[k]
    for f,m in zip(t[(n==1)|(n==2)],n[(n==1)|(n==2)]):
        q=s[tuple([(n>-1).nonzero()[0][0]])] if False else d[f]>0
        k=int(np.where(q)[0][0]) if m==1 else int(np.where(~q)[0][0]); a,b_,c=f[k],f[(k+1)%3],f[(k+2)%3]
        u,v=mid(a,b_),mid(a,c)
        if m==1: F.append((a,u,v))
        else: F+=[(u,b_,c),(u,c,v)]
        seg.append((u,v))
    P=np.array(P); caps=[]
    lines=[LineString(np.round(P[[u,v]][:,1:],5)) for u,v in seg if np.linalg.norm(P[u]-P[v])>1e-5]
    if lines:
        tri=p[t]
        def inside(y,z):                                    # odd number of crossings along +x from the cut plane
            A,B,C=tri[:,0],tri[:,1],tri[:,2]; det=(B[:,1]-A[:,1])*(C[:,2]-A[:,2])-(C[:,1]-A[:,1])*(B[:,2]-A[:,2]); ok=np.abs(det)>1e-12
            with np.errstate(all='ignore'):
                u=((y-A[:,1])*(C[:,2]-A[:,2])-(C[:,1]-A[:,1])*(z-A[:,2]))/det; v=((B[:,1]-A[:,1])*(z-A[:,2])-(y-A[:,1])*(B[:,2]-A[:,2]))/det
            h=ok&(u>=0)&(v>=0)&(u+v<=1); x=A[h,0]+u[h]*(B[h,0]-A[h,0])+v[h]*(C[h,0]-A[h,0]); return len(np.unique(np.round(x[x>x0],4)))%2==1
        U=unary_union(lines); polys=list(polygonize(U)); bf=U.buffer(.006); holes=[Polygon(r).buffer(.006,join_style=2) for q in getattr(bf,'geoms',[bf]) for r in q.interiors]
        if sum(h.area for h in holes)>1.02*sum(q.area for q in polys): polys=holes   # the released mesh has small gaps: bridge them
        for g in polys:
            if g.area<1e-5: continue
            r=g.representative_point()
            if not allin and sum(inside(r.x+.013*math.cos(k),r.y+.011*math.sin(k)) for k in range(9))<4: continue
            rings=[np.array(g.exterior.coords)[:-1]]+[np.array(h.coords)[:-1] for h in g.interiors]; V=np.vstack(rings); e=earcut.triangulate_float64(V,np.cumsum([len(q) for q in rings]).astype(np.uint32)).reshape(-1,3)
            o=len(P); P=np.vstack([P,np.c_[np.full(len(V),x0),V]]); caps+=[tuple(q+o) for q in e]
    return P,np.array(F+caps,dtype=np.int64).reshape(-1,3)
def part(name,mode):
    p,t=load(NAME[name]); p,t=weld(p,t); V=[];T=[];o=0
    if mode=='whole': V,T=[p],[t]
    else:
        c=comps(len(p),t); k=c[t[:,0]]
        for a in np.unique(k):
            f=t[k==a]; u,inv=np.unique(f,return_inverse=True); q=p[u]; f=inv.reshape(-1,3)
            if name.startswith('Hcal') and q[:,2].min()>14.8: continue      # a second box inside the first
            if q[:,0].min()<-.12 and q[:,0].max()>.12: q,f=cut(q.copy(),f,0.0,'Filter' in name)
            elif q[:,0].mean()<=0: continue
            if len(f): V.append(q);T.append(f+o);o+=len(q)
    if name=='Muon > Filter3':                              # one face is missing in the released file
        V.append(np.array([[.002,y,z_] for y in (-5.17,-.21) for z_ in (17.855,18.683)])); T.append(np.array([[0,1,2],[1,3,2]])+o)
    p=np.vstack(V);t=np.vstack(T); u,inv=np.unique(t,return_inverse=True)
    me=bpy.data.meshes.new(name); me.from_pydata(p[u].tolist(),[],inv.reshape(-1,3).tolist()); me.update()
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=2e-4); bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
    bmesh.ops.dissolve_limit(bm,angle_limit=math.radians(1),verts=bm.verts[:],edges=bm.edges[:]); bmesh.ops.triangulate(bm,faces=bm.faces[:]); bm.to_mesh(me); bm.free(); return me
# scene axes: x along the beam to the right, y away from the camera, z up
AX=np.array([[0,0,1],[1,0,0],[0,1,0]],float)
def hexc(h,a=1): return tuple(((int(h[i:i+2],16)/255+0.055)/1.055)**2.4 if int(h[i:i+2],16)/255>0.04045 else int(h[i:i+2],16)/255/12.92 for i in (1,3,5))+(a,)
PAL=dict(steel='#a9b0ba',silicon='#54627a',gold='#e3b04b',rich='#7f6fc0',rich2='#a99bdc',mirror='#e3e6f2',track='#1f9a95',track2='#157470',yoke='#55637b',coil='#d9734a',ecal='#efb73e',ecal2='#f3c55d',ecal3='#f6d584',hcal='#e58f3c',hcal2='#ecaa66',muon='#c4455f',iron='#bcc1ca',pipe='#8b939e')
def build():
    bpy.ops.wm.read_factory_settings(use_empty=True); obs=[]
    for n,c,m in P:
        if m=='skip': continue
        me=part(n,m); co=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',co); co=(co.reshape(-1,3)@AX.T); me.vertices.foreach_set('co',co.ravel()); me.update()
        o=bpy.data.objects.new(n,me); bpy.context.scene.collection.objects.link(o); o['key']=c; obs.append(o)
    return obs
