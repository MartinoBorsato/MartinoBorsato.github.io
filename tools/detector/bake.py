from model import *
from mathutils import Vector
import struct
t0=time.time(); obs=build(); S=bpy.context.scene
LIM={'muon':3,'iron':.8,'yoke':.55,'coil':.5,'ecal':.6,'ecal2':.6,'ecal3':.6,'hcal':.6,'hcal2':.6,'rich2':.6,'rich':1.5,'track':2.6,'track2':1.2,'mirror':.6,'pipe':1,'steel':.5,'silicon':1,'gold':1}
for o in obs:
    bm=bmesh.new(); bm.from_mesh(o.data); L=LIM.get(o['key'],.4)
    for _ in range(7):
        e=[x for x in bm.edges if x.calc_length()>L]
        if not e: break
        bmesh.ops.subdivide_edges(bm,edges=e,cuts=1,use_grid_fill=False); bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>3])
    sharp=[x for x in bm.edges if len(x.link_faces)!=2 or x.calc_face_angle(0)>math.radians(28)]
    bmesh.ops.split_edges(bm,edges=sharp); bm.to_mesh(o.data); bm.free()
# floor: a fine grid that only receives the shadow
bpy.ops.mesh.primitive_grid_add(x_subdivisions=170,y_subdivisions=110,size=1,location=(10.5,1.5,-5.62)); fl=bpy.context.object; fl.scale=(34,22,1); bpy.ops.object.transform_apply(location=True,scale=True); fl['key']='floor'
bm=bmesh.new(); bm.from_mesh(fl.data); bmesh.ops.triangulate(bm,faces=bm.faces[:]); bm.to_mesh(fl.data); bm.free()
PAL['floor']='#ffffff'
from collections import Counter
cc=Counter()
for o in obs: cc[o['key']]+=len(o.data.polygons)
print('verts by key',dict(cc))
print('verts',sum(len(o.data.vertices) for o in obs),'tris',sum(len(o.data.polygons) for o in obs))
S.render.engine='CYCLES'; S.cycles.samples=int(sys.argv[1]); S.cycles.use_denoising=False; S.cycles.max_bounces=5; S.view_settings.view_transform='Standard'
w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1); w.node_tree.nodes['Background'].inputs[1].default_value=.62
l=bpy.data.lights.new('s','SUN'); l.energy=1.75; l.angle=.22; q=bpy.data.objects.new('s',l); q.rotation_euler=(Vector((0,0,0))-Vector((-7,-9,12))).to_track_quat('-Z','Y').to_euler(); S.collection.objects.link(q)
for k,h in PAL.items():
    m=bpy.data.materials.new(k); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=hexc(h); b.inputs['Roughness'].default_value=1; b.inputs['Specular IOR Level'].default_value=0
allo=obs+[fl]
for o in allo:
    o.data.materials.clear(); o.data.materials.append(bpy.data.materials[o['key']]); a=o.data.color_attributes.new('L','FLOAT_COLOR','POINT'); o.data.color_attributes.active_color=a; o.data.color_attributes.render_color_index=0
bpy.ops.object.select_all(action='DESELECT')
S.render.bake.target='VERTEX_COLORS'; S.render.bake.use_pass_color=False; S.render.bake.use_pass_direct=True; S.render.bake.use_pass_indirect=True
def bake():
    r=[]
    for o in allo:
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o; bpy.ops.object.bake(type='DIFFUSE',pass_filter={'DIRECT','INDIRECT'},target='VERTEX_COLORS',use_clear=True)
        A=o.data.color_attributes['L']; L=np.empty(len(A.data)*4,np.float32); A.data.foreach_get('color',L); r.append(L.reshape(-1,4)[:,:3].copy())
    return r
L1=bake()
for o in obs: o.data.flip_normals()                     # sheets are lit from either side, solids only from outside: keep the brighter
L2=bake()
LL=[np.maximum(x,y) if o is not fl else x for o,x,y in zip(allo,L1,L2)]
out={}
for i,o in enumerate(allo):
    n=len(o.data.vertices); co=np.empty(n*3,np.float32); o.data.vertices.foreach_get('co',co); L=LL[i]; t=np.empty(len(o.data.polygons)*3,np.int32); o.data.polygons.foreach_get('vertices',t)
    out[f'{i}|{o["key"]}|p']=co.reshape(-1,3).astype(np.float32); out[f'{i}|{o["key"]}|l']=L.astype(np.float32); out[f'{i}|{o["key"]}|t']=t.reshape(-1,3).astype(np.uint32)
np.savez('/home/claude/geo/baked.npz',**out); print('done',time.time()-t0); fl_=L; print('floor light',fl_[:,:3].min(),fl_[:,:3].max())
