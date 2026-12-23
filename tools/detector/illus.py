from model import *
from mathutils import Vector
import random
def start(cam,tgt,lens,floor):
    bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; S.render.engine='CYCLES'; S.cycles.samples=96; S.cycles.use_denoising=True; S.render.film_transparent=True; S.view_settings.view_transform='Standard'; S.cycles.transparent_max_bounces=24
    S.render.resolution_x,S.render.resolution_y=880,620; w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1); w.node_tree.nodes['Background'].inputs[1].default_value=.72
    c=bpy.data.cameras.new('c'); c.lens=lens; c.clip_start=.001; o=bpy.data.objects.new('c',c); S.collection.objects.link(o); o.location=cam; o.rotation_euler=(Vector(tgt)-Vector(cam)).to_track_quat('-Z','Y').to_euler(); S.camera=o
    l=bpy.data.lights.new('s','SUN'); l.energy=2.3; l.angle=.2; q=bpy.data.objects.new('s',l); q.rotation_euler=(-Vector((-7,-9,12))).to_track_quat('-Z','Y').to_euler(); S.collection.objects.link(q)
    bpy.ops.mesh.primitive_plane_add(size=400,location=(0,0,floor)); f=bpy.context.object; f.is_shadow_catcher=True
def mat(h,a=1,rough=.55,emit=0):
    n=f'{h}{a}{emit}'; m=bpy.data.materials.get(n)
    if m: return m
    m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=hexc(h); b.inputs['Roughness'].default_value=rough; b.inputs['Alpha'].default_value=a
    if emit: b.inputs['Emission Color'].default_value=hexc(h); b.inputs['Emission Strength'].default_value=emit
    return m
def tube(pts,r,h,emit=.25):
    c=bpy.data.curves.new('t','CURVE'); c.dimensions='3D'; c.bevel_depth=r; c.bevel_resolution=4; s=c.splines.new('POLY'); s.points.add(len(pts)-1)
    for p,q in zip(s.points,pts): p.co=(*q,1)
    o=bpy.data.objects.new('t',c); o.data.materials.append(mat(h,emit=emit)); bpy.context.scene.collection.objects.link(o)
def ball(p,r,h,emit=.25): bpy.ops.mesh.primitive_uv_sphere_add(radius=r,location=p,segments=24,ring_count=12); o=bpy.context.object; bpy.ops.object.shade_smooth(); o.data.materials.append(mat(h,emit=emit))
def box(c,s,h,a=1,bev=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=c); o=bpy.context.object; o.scale=s; bpy.ops.object.transform_apply(scale=True); o.data.materials.append(mat(h,a))
    if bev: m=o.modifiers.new('b','BEVEL'); m.width=bev; m.segments=2
    return o
def save(n): bpy.context.scene.render.filepath=f'/tmp/shots/il_{n}.png'; bpy.ops.render.render(write_still=True)
BLUE,RASP,TEAL,VIO,AMB,ORA,SLA='#1d45cc','#c4455f','#1f9a95','#7f6fc0','#efb73e','#e58f3c','#55637b'
def rare():
    rnd=random.Random(5); start((-.17,-.42,.20),(.115,0,-.004),62,-.085)
    for n,h in (('VP > Left > Modules > Substrate','#c6ccd8'),('VP > Left > Modules > Chips','#e3b04b')):
        me=part(n,'whole'); co=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',co); co=co.reshape(-1,3)@AX.T; me.vertices.foreach_set('co',co.ravel()); me.update(); 
        bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm,geom=[v for v in bm.verts if not -.02<v.co.x<.27],context='VERTS'); bm.to_mesh(me); bm.free()
        o=bpy.data.objects.new(n,me); me.materials.append(mat(h)); bpy.context.scene.collection.objects.link(o)
    pv=Vector((0,0,0)); 
    for i in range(20):
        a=Vector((1,rnd.gauss(0,.11),rnd.gauss(0,.11))); tube([pv,pv+a*.31],.00055,BLUE)
    for i in range(6): a=Vector((-1,rnd.gauss(0,.13),rnd.gauss(0,.13))); tube([pv,pv+a*.08],.00055,BLUE)
    d=Vector((1,-.10,.03)); sv=d*.075
    for k in range(9): tube([d*(.004+.0078*k),d*(.0085+.0078*k)],.0011,'#1b2233',0)
    for a in ((1,-.36,.20),(1,-.05,-.19)): tube([sv,sv+Vector(a)*.235],.0017,RASP)
    for a in ((1,-.22,.02),(1,-.13,.10)): tube([sv,sv+Vector(a)*.235],.0012,BLUE)
    ball(pv,.0038,'#1b2233',0); ball(sv,.0038,RASP); save('rare')
def rich():
    rnd=random.Random(3); start((-9.5,-11.5,6.2),(1.1,0,.1),60,-3.1)
    N,M=26,20; s=.235; cx,cz=.25,.15; R=1.55
    for i in range(N):
        for j in range(M):
            y,z=(i-N/2+.5)*s,(j-M/2+.5)*s; r=math.hypot(y-cx,z-cz); hit=abs(r-R)<.13 and rnd.random()<.9 or rnd.random()<.012 or r<.13
            r2=math.hypot(y+2.0,z-1.1); hit2=abs(r2-.72)<.12 and rnd.random()<.88
            box((3+(-.07 if hit or hit2 else 0),y,z),(.16+(.14 if hit or hit2 else 0),s*.86,s*.86),AMB if hit else ORA if hit2 else VIO if (i//4+j//4)%2 else '#8e7fcc')
    box((3.16,0,0),(.12,N*s+.16,M*s+.16),SLA)
    a=Vector((-3.6,cx-.16,cz-.10)); b=Vector((2.9,cx,cz)); tube([a,b],.045,BLUE)
    d2=[Vector((-3.6,-1.7,.72)),Vector((2.9,-2.0,1.1))]; tube(d2,.045,BLUE)
    for (p,q,R_) in ((a+(b-a)*.12,b,R),(d2[0]+(d2[1]-d2[0])*.12,d2[1],.72)):
        me=bpy.data.meshes.new('c'); n=96; V=[tuple(p)]+[(2.86,q.y+R_*math.cos(2*math.pi*k/n),q.z+R_*math.sin(2*math.pi*k/n)) for k in range(n)]; me.from_pydata(V,[],[(0,1+k,1+(k+1)%n) for k in range(n)]); me.shade_smooth(); o=bpy.data.objects.new('c',me); me.materials.append(mat(AMB,.17,1,.5)); o.visible_shadow=False; bpy.context.scene.collection.objects.link(o)
    save('rich')
def ml():
    rnd=random.Random(11); start((-10.6,-12.6,6.7),(.1,0,-.1),60,-2.55)
    X=(-2.6,0,2.6); 
    for x in X:
        for i in range(12): o=box((x,(i-5.5)*.385,0),(.1,.372,4.4),TEAL if i%2 else '#28a9a3',.93)
        box((x,0,2.27),(.2,4.75,.14),'#157470'); box((x,0,-2.27),(.2,4.75,.14),'#157470')
    for i in range(9):
        y0,z0,a,b=rnd.uniform(-.8,.8),rnd.uniform(-.6,.6),rnd.gauss(0,.2),rnd.gauss(0,.17); f=lambda x:(x,y0+a*(x+3.4),z0+b*(x+3.4)); good=i<4
        if abs(f(2.6)[1])>2.1 or abs(f(2.6)[2])>2: continue
        tube([f(-4.3),f(4.3)],.045 if good else .026,RASP if i==0 else BLUE)
        for x in X: p=f(x-.07); ball(p,.12,AMB)
    for x in X:
        for _ in range(9): ball((x-.06,rnd.uniform(-2.1,2.1),rnd.uniform(-2,2)),.085,'#f6d584')
    save('ml')
def dark():
    rnd=random.Random(2); start((-10.4,-12.2,6.5),(.35,0,-.1),58,-2.6); s=.47; N,M=11,10
    hits={(3,8):1.0,(3,7):.45,(4,8):.4,(7,2):.9,(7,3):.4,(8,2):.45}
    for i in range(N):
        for j in range(M):
            h=hits.get((i,j),0); box((3-.3*h,(i-N/2+.5)*s,(j-M/2+.5)*s),(1.1+.6*h,s*.94,s*.94),RASP if h>.8 else ORA if h else AMB if (i+j)%2 else '#f3c55d',1,.02)
    v=Vector((-2.7,.35,-.35)); a=Vector((-6.6,.3,-.5))
    for k in range(13): ball(a+(v-a)*(k/12.6),.062,VIO,.1)
    for i,j in ((3,8),(7,2)): tube([v,(2.15,(i-N/2+.5)*s,(j-M/2+.5)*s)],.055,BLUE)
    ball(v,.13,VIO); save('dark')
if __name__=='__main__':
    for n in sys.argv[1].split(','): globals()[n]()
