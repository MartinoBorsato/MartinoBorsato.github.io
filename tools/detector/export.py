import numpy as np,json,gzip,struct,sys
sys.path.insert(0,'.'); from tracks import one
def hexc(h): v=np.array([int(h[i:i+2],16)/255 for i in (1,3,5)]); return np.where(v>.04045,((v+.055)/1.055)**2.4,v/12.92)
def enc(c): c=np.clip(c,0,1); return np.where(c>.0031308,1.055*c**(1/2.4)-.055,12.92*c)
src=open('model.py').read(); a=src.index('PAL=dict('); PAL=eval(src[a+4:src.index('\n',a)])
PAL.update(json.load(open('pal.json')) if len(sys.argv)>1 else {})
z=np.load('baked.npz'); V=[];C=[];T=[];o=0; F=None
for k in sorted({x.rsplit('|',1)[0] for x in z.files},key=lambda s:int(s.split('|')[0])):
    p,l,t=z[k+'|p'],z[k+'|l'],z[k+'|t']; key=k.split('|')[1]
    # bake noise and vertices hidden inside other parts: take the median with the neighbours' maximum where almost black
    if key=='floor': F=(p,l.mean(1),t); continue
    n=len(p); mx=np.zeros((n,3),np.float32)
    for i in range(3): np.maximum.at(mx,t[:,i],l[t].max(1))
    dark=l.max(1)<.09; l=l.copy(); l[dark]=mx[dark]*.75; l=np.maximum(l,.42 if key=='track' else .10)
    c=hexc(PAL[key])*l*1.06; c=c/(1+np.maximum(c-.8,0)*.6); V.append(p);C.append((enc(c)*255).round().astype(np.uint8));T.append(t+o);o+=n
V=np.vstack(V);C=np.vstack(C);T=np.vstack(T).astype(np.uint32)
# weld equal vertices again, order for compression
q=np.round(V*400).astype(np.int16); C=(np.round(C/6)*6).clip(0,255).astype(np.uint8); key=np.c_[q,C.astype(np.int16)]; u,inv=np.unique(key,axis=0,return_inverse=True); T=inv.reshape(-1)[T].astype(np.uint32); q=u[:,:3].astype(np.int16); C=u[:,3:].astype(np.uint8)
ok=(T[:,0]!=T[:,1])&(T[:,1]!=T[:,2])&(T[:,0]!=T[:,2]); T=T[ok]
order=np.full(len(q),-1,np.int64); n=0; flat=T.ravel(); _,first=np.unique(flat,return_index=True); seq=flat[np.sort(first)]; order[seq]=np.arange(len(seq)); q=q[seq];C=C[seq];T=order[T].astype(np.uint32)
fp,fl,ft=F; al=np.clip(1-fl/np.percentile(fl[(np.abs(fp[:,0]-10.5)>15)|(np.abs(fp[:,1]-1.5)>9.5)],35),0,1); fq=np.round(fp*1000).astype(np.int16)
xs=np.unique(fq[:,0]);ys=np.unique(fq[:,1]); G=np.zeros((len(ys),len(xs)),np.uint8); ed=np.minimum(np.clip((17-np.abs(fp[:,0]-10.5))/6,0,1),np.clip((11-np.abs(fp[:,1]-1.5))/5,0,1)); al=al*ed*ed*(3-2*ed); from scipy.ndimage import gaussian_filter; G[np.searchsorted(ys,fq[:,1]),np.searchsorted(xs,fq[:,0])]=(al*255).round(); G=np.round(gaussian_filter(G.astype(float),.9)).astype(np.uint8)
def tracks(ev):
    tr=[]
    for p,mu in one(ev):
        pts=[]; 
        for i in range(len(p)-1):
            a,b=p[i],p[i+1]; n=1
            if b[2]-a[2]>4 and 0<i<len(p)-2:
                n=12; m0=(a-p[i-1])/(a[2]-p[i-1][2]); m1=(p[i+2]-b)/(p[i+2][2]-b[2]); h=b[2]-a[2]
                # straight, then bent in the field between about 3 and 7.4 m
                for j in range(n):
                    t=j/n; H=(2*t**3-3*t**2+1)*a+(t**3-2*t**2+t)*h*m0+(-2*t**3+3*t**2)*b+(t**3-t**2)*h*m1; pts.append(H)
            else: pts.append(a)
        if not mu and (abs(p[-1][0])>3.4 or abs(p[-1][1])>2.6 or not 13.8<p[-1][2]<14.2): continue
        end=p[-1]
        if mu: end=p[-1]+(p[-1]-p[-2])/(p[-1][2]-p[-2][2])*(20.4-p[-1][2])
        pts.append(end); pts=np.array(pts); tr.append({'m':int(mu),'p':[[round(float(x[2]),3),round(float(x[0]),3),round(float(x[1]),3)] for x in pts]})
    return tr
# the page opens with the first event; the button goes through the others
tr,*more=[tracks(f'EVENT-6718861-{n}') for n in (6003,6004,6005,6002)]
head=json.dumps(dict(v=len(q),t=len(T),scale=400,floor=[int(G.shape[1]),int(G.shape[0]),float(xs[0]/1000),float(xs[-1]/1000),float(ys[0]/1000),float(ys[-1]/1000),float(fp[0,2])],tracks=tr,more=more),separators=(',',':')).encode(); head+=b' '*((-len(head))%4)
# planar, delta coded: compresses much better
def planar(a): a=a.astype(np.int32); d=np.diff(a,axis=0,prepend=0); return d
dq=planar(q).astype(np.int16).T.copy(); dc=(planar(C.astype(np.int16))&255).astype(np.uint8).T.copy(); fl_=T.ravel().astype(np.int64); dt=np.diff(fl_,prepend=0).astype(np.int32); zz=((dt<<1)^(dt>>31)).astype(np.uint32); by=np.stack([(zz>>(8*i))&255 for i in range(3)]).astype(np.uint8)
qb=dq.view(np.uint8).reshape(3,-1,2); qb=np.concatenate([qb[:,:,0],qb[:,:,1]],1)
raw=struct.pack('<I',len(head))+head+qb.tobytes()+dc.tobytes()+by.tobytes()+G.tobytes()
out=gzip.compress(raw,9,mtime=0); open('lhcb.bin','wb').write(out); print('verts',len(q),'tris',len(T),'raw',len(raw),'gz',len(out),'tracks',len(tr),'muons',sum(x['m'] for x in tr),'| other events',[(len(e),sum(x['m'] for x in e)) for e in more])
from PIL import Image; Image.fromarray(255-G[::-1]).resize((850,550)).save('/tmp/shots/G.png'); print(G.shape)
