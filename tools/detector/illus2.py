from illus import *
Q=dict(s=int(sys.argv[2]) if len(sys.argv)>2 else 40, k=float(sys.argv[3]) if len(sys.argv)>3 else .5)
def begin(*a):
    start(*a); S=bpy.context.scene; S.cycles.samples=Q['s']; S.render.resolution_percentage=int(100*Q['k'])
def cone(p,q,r,h):                                     # arrow head from p to q
    p,q=Vector(p),Vector(q); d=q-p; bpy.ops.mesh.primitive_cone_add(vertices=32,radius1=r,radius2=0,depth=d.length,location=(p+q)/2); o=bpy.context.object; o.rotation_euler=d.to_track_quat('Z','Y').to_euler(); bpy.ops.object.shade_smooth(); o.data.materials.append(mat(h,emit=.15))
def arrow(p,q,r,h):
    p,q=Vector(p),Vector(q); d=(q-p).normalized(); tube([p,q-d*r*5],r,h,.15); cone(q-d*r*5.6,q,r*2.9,h)
def sheet(o,u,v,a,b,h,al):                             # translucent plate centred at o, spanned by u and v
    o,u,v=Vector(o),Vector(u).normalized(),Vector(v).normalized(); n=u.cross(v)*.03; P=[o+u*x+v*y+n*z for z in (-1,1) for x,y in ((a[0],b[0]),(a[1],b[0]),(a[1],b[1]),(a[0],b[1]))]
    me=bpy.data.meshes.new('s'); me.from_pydata([tuple(p) for p in P],[],[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]); ob=bpy.data.objects.new('s',me); me.materials.append(mat(h,al,.35)); bpy.context.scene.collection.objects.link(ob)
    e=P[4:8]; 
    for i in range(4): tube([e[i]-n,e[(i+1)%4]-n],.022,h,.1)
def planes():                                            # the angles of B0 -> K*0 mu+ mu-
    begin((-6.9,-12.4,6.0),(-.1,0,.05),58,-2.5)
    ax=Vector((1,0,0)); f1,f2=math.radians(12),math.radians(76)
    u1=Vector((0,math.cos(f1),math.sin(f1))); u2=Vector((0,math.cos(f2),math.sin(f2)))
    sheet((0,0,0),ax,u1,(-4.1,-.02),(-2.0,2.0),VIO,.42); sheet((0,0,0),ax,u2,(.02,4.1),(-2.0,2.0),AMB,.5)
    tube([(-4.7,0,0),(4.7,0,0)],.035,'#1b2233',0)
    k,m=Vector((-2.0,0,0)),Vector((2.0,0,0)); ball((0,0,0),.34,BLUE,.1); ball(k,.17,VIO,.1); ball(m,.17,AMB,.1)
    a=math.radians(48); d=ax*math.cos(a)+u1*math.sin(a); arrow(k,k-d*2.05,.075,'#5f4fa8'); arrow(k,k+d*1.75,.075,'#5f4fa8')
    a=math.radians(56); d=ax*math.cos(a)+u2*math.sin(a); arrow(m,m+d*2.05,.095,RASP); arrow(m,m-d*2.05,.095,RASP)
    save('rare_planes')
def wave(p,q,n,amp,r,h,up=None,arc=None):
    N=n*24; pts=[]
    for i in range(N+1):
        t=i/N; s=amp*math.sin(2*math.pi*n*t)
        if arc: c,R=arc; th=math.pi*(1-t); pts.append((c[0]+(R+s)*math.cos(th),c[1],c[2]+(R+s)*math.sin(th)))
        else: p_,q_=Vector(p),Vector(q); d=(q_-p_).normalized(); o=d.cross(Vector((0,1,0))).normalized(); pts.append(tuple(p_+(q_-p_)*t+o*s))
    tube(pts,r,h,.15)
def penguin():                                           # b -> s l l through a loop
    begin((-4.4,-12.4,3.9),(-.05,0,-.1),58,-2.55); z=.35; R=1.5
    def line(p,q,h,at=.55): tube([p,q],.1,h,.12); p,q=Vector(p),Vector(q); d=(q-p).normalized(); c=p+(q-p)*at; cone(c-d*.24,c+d*.3,.27,h)
    line((-4.2,0,z),(-R,0,z),BLUE); line((-R,0,z),(R,0,z),TEAL,.32); line((R,0,z),(4.2,0,z),'#4f7bea'); wave(0,0,6,.17,.085,VIO,arc=((0,0,z),R))
    v=(.75,0,-1.05); wave((.0,0,z),v,3,.15,.085,AMB); line(v,(4.1,-.5,-1.15),RASP); line((3.7,.5,-2.15),v,RASP,.45)
    for p in ((-R,0,z),(R,0,z),(0,0,z),v): ball(p,.17,'#1b2233',0)
    save('rare_penguin')
def net():                                               # a stream of collisions, a network, the few that are kept
    rnd=random.Random(4); begin((-5.6,-12.6,4.6),(-.55,0,-.12),58,-2.2)
    L=[(-1.75,[(y,zz) for y in (-1.2,0,1.2) for zz in (-1.35,-.45,.45,1.35)]),(.05,[(y,zz) for y in (-.65,.65) for zz in (-.95,0,.95)]),(1.75,[(0,-.45),(0,.45)])]
    for (x0,A),(x1,B) in zip(L,L[1:]):
        for a in A:
            for b in B:
                if rnd.random()<.62: tube([(x0,*a),(x1,*b)],.013,'#8fa3b8',0)
    hot=[((-1.75,-1.2,1.35),(.05,-.65,.95)),((-1.75,-1.2,-.45),(.05,-.65,0)),((-1.75,0,.45),(.05,-.65,.95)),((.05,-.65,.95),(1.75,0,.45)),((.05,-.65,0),(1.75,0,.45))]
    for p,q in hot: tube([p,q],.045,AMB,.3)
    H={p for h in hot for p in h}
    for x,A in L:
        for a in A: on=(x,*a) in H; ball((x,*a),.25 if on else .21,AMB if on else TEAL,.1)
    def cube(c,q,h,r):
        o=box((0,0,0),(q,q,q),h,1,q*.09); o.location=c; o.rotation_euler=r
    P=[]
    while len(P)<44:                                   # no two cubes touch
        x=-4.75+2.45*rnd.random(); w=.62+.1*(-2.3-x); c=(x,max(-1.7,min(1.7,rnd.gauss(0,w))),max(-1.45,min(1.45,rnd.gauss(0,w*.85))))
        if all(math.dist(c,p)>.42 for p in P): P.append(c); cube(c,.25,rnd.choice(['#b9c1cd','#a7b1c0','#cdd3dc']),[rnd.uniform(-.5,.5) for _ in range(3)])
    for x,r in ((2.75,.25),(3.75,.6)): cube((x,0,.45),.46,RASP,(r,.3,r+.2))
    save('ml_net')
def boxes():                                             # rings found and framed by the network
    rnd=random.Random(9); begin((-8.6,-11.2,5.2),(1.2,0,.0),58,-3.0); N,M,s=30,22,.215
    R=[(-1.55,.75,1.05),(1.35,1.05,.72),(.75,-1.0,.95),(-1.9,-1.35,.6)]
    for i in range(N):
        for j in range(M):
            y,z=(i-N/2+.5)*s,(j-M/2+.5)*s; h=any(abs(math.hypot(y-a,z-b)-r)<.12 for a,b,r in R) and rnd.random()<.92 or rnd.random()<.01
            box((1.6+(-.06 if h else 0),y,z),(.14+(.12 if h else 0),s*.86,s*.86),AMB if h else TEAL if (i+j)%2 else '#28a9a3')
    box((1.75,0,0),(.12,N*s+.16,M*s+.16),SLA)
    for a,b,r in R:
        q=r+.24; P=[(1.12,a-q,b-q),(1.12,a+q,b-q),(1.12,a+q,b+q),(1.12,a-q,b+q)]
        for k in range(4): tube([P[k],P[(k+1)%4]],.05,RASP,.15); ball(P[k],.05,RASP,.15)
    save('ml_boxes')
if __name__=='__main__':
    for n in sys.argv[1].split(','): globals()[n]()
