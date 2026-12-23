"""An emperor penguin with the b -> s l l loop diagram drawn on it: the flippers are the quark lines, the feet the two leptons."""
from illus import *
import numpy as np
from skimage.measure import marching_cubes
from bpy_extras.object_utils import world_to_camera_view
Sx=int(sys.argv[1]) if len(sys.argv)>1 else 40; K=float(sys.argv[2]) if len(sys.argv)>2 else .5
rot=lambda a,ax:np.array(Matrix.Rotation(a,3,ax)) 
from mathutils import Matrix
def ell(P,c,r,R=None):
    q=P-np.array(c,dtype=np.float32); q=q@R.astype(np.float32) if R is not None else q; r=np.array(r,dtype=np.float32)
    a=np.sqrt(((q/r)**2).sum(-1)); b=np.sqrt(((q/r**2)**2).sum(-1))+1e-9; return a*(a-1)/b
def smin(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1); return b*(1-h)+a*h-k*h*(1-h)
def mesh(f,lo,hi,st,colour,name,rough=.5):
    ax=[np.arange(l,h+st,st,dtype=np.float32) for l,h in zip(lo,hi)]; G=np.stack(np.meshgrid(*ax,indexing='ij'),-1); V,F,_,_=marching_cubes(f(G),0,spacing=(st,)*3); V=V+np.array(lo)
    me=bpy.data.meshes.new(name); me.from_pydata(V.tolist(),[],F[:,::-1].tolist()); me.update(); me.shade_smooth(); o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o)
    c=np.ones((len(V),4),np.float32); c[:,:3]=colour(V); at=me.color_attributes.new('c','FLOAT_COLOR','POINT'); at.data.foreach_set('color',c.ravel())
    m=bpy.data.materials.new(name); m.use_nodes=True; n=m.node_tree; b=n.nodes['Principled BSDF']; v=n.nodes.new('ShaderNodeVertexColor'); v.layer_name='c'; n.links.new(v.outputs[0],b.inputs['Base Color']); b.inputs['Roughness'].default_value=rough; me.materials.append(m); return o
rgb=lambda h:np.array(hexc(h)[:3]); step=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
INK,WHITE,AMBER,DEEP=rgb('#27304a'),rgb('#fbf8f2'),rgb('#f0b13a'),rgb('#1b2233')
HC=np.array((0,-.04,3.22)); YAW=math.radians(33); HR=rot(YAW,'Z')@rot(math.radians(-7),'X')                # head turned to one side
TILT=math.radians(17)
def flip(s): return (s*1.42,.02,2.0),(.98,.135,.34),rot(s*TILT,'Y')
def body(P):
    d=ell(P,(0,0,1.5),(1.06,.93,1.5)); d=smin(d,ell(P,(0,-.02,2.45),(.72,.64,.75)),.5); d=smin(d,ell(P,HC,(.60,.64,.60),HR),.34)
    for s in (-1,1): d=smin(d,ell(P,*flip(s)),.16)
    return smin(d,ell(P,(0,.85,.35),(.3,.55,.14),rot(-.5,'X')),.2)
def paint(V):
    n=len(V); C=np.repeat(INK[None],n,0); x,y,z=V.T; hx,hy,hz=((V-HC)@HR).T
    wing=np.minimum(*[ell(V,*flip(s)) for s in (-1,1)])
    r=np.sqrt((x/.84)**2+((z-1.42)/1.42)**2); m=step(1.03,.95,r)*step(.0,-.12,y)*step(.02,.10,wing); C=C*(1-m[:,None])+WHITE*m[:,None]                   # white front
    glow=step(2.15,2.75,z)*m; g=glow[:,None]*.75; C=C*(1-g)+rgb('#f6cf74')*g                                                                            # yellow breast
    for s in (-1,1):                                                                                                                                       # ear patches
        e=np.sqrt(((hy+.10)/.21)**2+((hz+.16)/.30)**2)*np.where(s*hx>.25,1,9); m2=step(1.05,.85,e)[:,None]; C=C*(1-m2)+AMBER*m2
    return C
def feet(P):
    d=np.full(P.shape[:-1],9,np.float32)
    for s in (-1,1):
        for a in (-.42,0,.42): q=a+s*.22; d=smin(d,ell(P,(s*.47+math.sin(q)*.27,-.62-math.cos(q)*.27,.07),(.115,.36,.085),rot(q,'Z')),.09)
    return d
def scene():
    start((0,-15.5,3.3),(0,0,1.62),70,0); S=bpy.context.scene; S.cycles.samples=Sx; S.render.resolution_percentage=int(100*K); S.world.node_tree.nodes['Background'].inputs[1].default_value=.8
    mesh(body,(-2.6,-1.2,-.1),(2.6,1.6,4.1),.028,paint,'body',.45); mesh(feet,(-1.2,-1.5,-.1),(1.2,0,.3),.018,lambda V:np.repeat(AMBER[None],len(V),0),'feet')
    at=lambda p:tuple(HC+HR@np.array(p))
    mesh(lambda P:ell(P,at((0,-.84,-.02)),(.085,.47,.075),HR@rot(math.radians(10),'X')),*[(a:=np.array(at((0,-.84,-.02))))-.6,a+.6],.014,lambda V:np.where((((V-HC)@HR)[:,2]<-.035)[:,None],rgb('#e9893b'),DEEP),'beak',.35)
    for s in (-1,1): ball(at((s*.345,-.475,.12)),.07,'#6d7ba0',0); ball(at((s*.362,-.500,.122)),.058,'#0c101b',0); ball(at((s*.385,-.545,.150)),.014,'#ffffff',.8)
if __name__=='__main__':
    scene(); bpy.context.scene.render.filepath='/tmp/shots/penguin.png'; bpy.ops.render.render(write_still=True)
    S=bpy.context.scene; bpy.context.view_layer.update(); W,H=S.render.resolution_x,S.render.resolution_y
    pr=lambda p:(lambda v:(v.x*W,(1-v.y)*H))(world_to_camera_view(S,S.camera,Vector(p)))
    import json; json.dump({k:pr(v) for k,v in dict(tipL=(-2.36,-.1,1.71),tipR=(2.36,-.1,1.71),shL=(-.86,-.3,2.16),shR=(.86,-.3,2.16),mid=(0,-.95,1.6),low=(0,-.9,.42),footL=(-.6,-1.05,.12),footR=(.6,-1.05,.12)).items()},open('/tmp/shots/penguin.json','w'))
