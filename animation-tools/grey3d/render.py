"""Blender: draws the baked frames in grey. blender -b --factory-startup -P render.py -- OUT [first last step]"""
# Historical production entry is retired; use signed current studio routes.
raise SystemExit('RETIRED LEGACY MEDIA ENTRY: no current signed studio media route')
import bpy,json,math,sys,random; from mathutils import Vector as X,Matrix as M
A=sys.argv[sys.argv.index('--')+1:]; OUT=A[0]; JOBS=json.load(open(A[1])) if len(A)==2 and A[1].endswith('.json') else None      # JOBS: guides for the artist, people only on white
STEADY=bool(JOBS) or 'steady' in A      # guide pictures are drawn through exactly the camera the movement file states: the grey film's impact shake is left out of them
B=json.load(open('bake.json')); a,b,st=[int(v) for v in A[1:4]] if len(A)>3 else (0,len(B['frames'])-1,1)
bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; co=s.collection; C=lambda p:X((p[0],p[2],p[1]))
def me(op,**k): op(**k); o=bpy.context.object; m=o.data; bpy.data.objects.remove(o); [setattr(p,'use_smooth',True) for p in m.polygons]; return m
cone=me(bpy.ops.mesh.primitive_cone_add,vertices=14,radius1=1,radius2=.78,depth=1); ball=me(bpy.ops.mesh.primitive_uv_sphere_add,segments=16,ring_count=10,radius=1); cube=me(bpy.ops.mesh.primitive_cube_add,size=1); [setattr(p,'use_smooth',False) for p in cube.polygons]
def ob(m,c,name='o'): o=bpy.data.objects.new(name,m.copy()); co.objects.link(o); o.color=(*c,1); return o
def put(o,a,b,r,r2=None): # a bone from a to b
    d=b-a; o.matrix_world=M.Translation((a+b)/2)@d.to_track_quat('Z','Y').to_matrix().to_4x4()@M.Diagonal((r,r2 or r,max(d.length,1e-4),1))
def sph(o,p,r,q=None): o.matrix_world=M.Translation(p)@(q or M.Identity(4))@M.Diagonal((*r,1))
TONE=dict(hero=1.0,ponytail=.80,spiky=.68,topknot=.62,fourth=.56,fifth=.50,younghoon=.42,ancestor=.5); FIG={}
for i in B['h']:
    g=TONE[i]; c=(g,g,g) if i!='ancestor' else (.75,.12,.12); dk=tuple(v*.45 for v in c); FIG[i]={k:ob(cone,c) for k in('spine','belly','Lthigh','Lshin','Lup','Lfore','Rthigh','Rshin','Rup','Rfore','neckb','shl')}
    FIG[i].update({k:ob(ball,c) for k in('head','Lk','Rk','Le','Re','Lh','Rh','pel')}); FIG[i]['nose']=ob(cone,dk); FIG[i].update({k:ob(cube,dk) for k in('Lft','Rft')}); FIG[i]['hair']=[ob(cone,(.1,.1,.1)) for _ in range(9 if B['hair'][i]>.3 else 4 if B['hair'][i] else 0)]; FIG[i]['cap']=ob(ball,(.12,.12,.12))
def hide(o,h): o.hide_render=h
def pose(i,j,H):
    f=FIG[i]; p={k:C(v) for k,v in j.items() if k!='hair'}; sp=p['spine']; R=p['chestr']; mid=p['hip']+sp*.12*H
    put(f['belly'],p['hip'],mid+sp*.04*H,.075*H,.062*H); put(f['spine'],p['neck'],mid,.085*H,.075*H); put(f['shl'],p['Lsh'],p['Rsh'],.036*H); sph(f['pel'],p['hip'],(.078*H,.072*H,.06*H)); put(f['neckb'],p['neck']-sp*.02*H,p['head'],.028*H)
    q=p['nose'].to_track_quat('Y','Z').to_matrix().to_4x4(); sph(f['head'],p['head'],(.047*H,.058*H,.068*H),q); put(f['nose'],p['head']+p['nose']*.05*H,p['head']+p['nose']*.08*H-X((0,0,.012*H)),.011*H); sph(f['cap'],p['head']-p['nose']*.014*H+X((0,0,.018*H)),(.052*H,.056*H,.062*H),q); f['cap'].hide_render=i=='ancestor'
    for n in 'LR':
        put(f[n+'thigh'],p[n+'hip'],p[n+'knee'],.052*H); put(f[n+'shin'],p[n+'knee'],p[n+'ankle'],.036*H); sph(f[n+'k'],p[n+'knee'],(.04*H,)*3); put(f[n+'up'],p[n+'sh'],p[n+'elbow'],.032*H); put(f[n+'fore'],p[n+'elbow'],p[n+'hand'],.026*H); sph(f[n+'e'],p[n+'elbow'],(.027*H,)*3); d=(p[n+'hand']-p[n+'elbow']).normalized(); sph(f[n+'h'],p[n+'hand']+d*.02*H,(.02*H,.03*H,.026*H),d.to_track_quat('Y','Z').to_matrix().to_4x4())
        sh=(p[n+'knee']-p[n+'ankle']).normalized(); fw=p['face']; low=p[n+'ankle'].z<.075*H; ax=fw if low else (fw-sh*fw.dot(sh)); ax=ax.normalized() if ax.length>.2 else X((0,0,-1)); up=X((0,0,1)) if low else sh; up=(up-ax*up.dot(ax)); up=up.normalized() if up.length>.1 else X((0,0,1)); rt=ax.cross(up); m=M((rt,ax,up)).transposed().to_4x4(); c=p[n+'ankle']+ax*.04*H-up*.02*H; c.z=max(c.z,.02*H); f[n+'ft'].matrix_world=M.Translation(c)@m@M.Diagonal((.05*H,.14*H,.038*H,1))
    if 'hair' in j:
        Q=[C(v) for v in j['hair']]; n=len(Q)-1
        for k in range(n): put(f['hair'][k],Q[k],Q[k+1],(.024 if n>4 else .03)*H*(1-.65*k/n))
def boxo(c,z,g): o=ob(cube,(g,g,g)); o.matrix_world=M.Translation(c)@M.Diagonal((*z,1)); return o
boxo((0,0,-.05),(260,260,.1),.92)
for k in range(-30,31): boxo((k*2,0,.001),(.035,80,.004),.7); boxo((0,k*2,.001),(120,.035,.004),.7)
for p in B['places']:
    if p['kind']=='floor': continue
    x0,z0,x1,z1=p['foot']; h=p['h']; g=.3 if p['kind']=='door' else .62; boxo(((x0+x1)/2,(z0+z1)/2-(.05 if g<.5 else 0),h/2),(x1-x0,z1-z0,h),g)
    if p['kind']=='building': boxo(((x0+x1)/2,(z0+z1)/2,h*.62),(x1-x0+2,z1-z0+2,.5),.36); boxo(((x0+x1)/2,(z0+z1)/2,h+.3),(x1-x0+2.6,z1-z0+2.6,.8),.36)
STN={i:ob(cube,(.4,.4,.4)) for i in B['stones']}
RED=(.85,.1,.1); rings=[]
for k in range(14):
    bpy.ops.mesh.primitive_torus_add(major_radius=1,minor_radius=.02,major_segments=64); o=bpy.context.object; o.color=(*RED,1); rings.append(o)
arcs=[[ob(cone,RED) for _ in range(5)] for _ in range(4)]
glow=ob(ball,(.75,.9,1)); beam=ob(me(bpy.ops.mesh.primitive_cone_add,vertices=20,radius1=1,radius2=.12,depth=1),(.75,.9,1)); burst=ob(ball,(1,.55,.6)); rnd=random.Random(3); drops=[(ob(ball,RED),rnd.uniform(-17,-5),rnd.uniform(9,17),rnd.uniform(5,10),rnd.uniform(.05,.16)) for _ in range(70)]; dust=[(ob(ball,(.8,.8,.82)),rnd.random(),rnd.random(),rnd.random()) for _ in range(40)]
s.render.engine='BLENDER_WORKBENCH'; d=s.display.shading; d.light='STUDIO'; d.color_type='OBJECT'; d.show_shadows=True; d.shadow_intensity=.35; d.show_cavity=True; s.display.light_direction=(.45,.35,.82); s.display.render_aa='8'; s.view_settings.view_transform='Standard'
w=bpy.data.worlds.new('w'); s.world=w; w.color=(.35,.38,.43); s.render.resolution_x,s.render.resolution_y=1280,720; s.render.image_settings.file_format='JPEG'; s.render.image_settings.quality=94
cd=bpy.data.cameras.new('c'); cd.clip_end=300; cd.clip_start=.05; cam=bpy.data.objects.new('c',cd); co.objects.link(cam); s.camera=cam
def allo(f): return [v for k,v in f.items() if k!='hair']+f['hair']
KEEP={o.name for f in FIG.values() for o in ([v for k,v in f.items() if k!='hair']+f['hair'])}
if JOBS and not JOBS[0].get('plate'): w.color=(1,1,1); d.show_shadows=False; w.use_nodes=False
for n in (range(len(JOBS)) if JOBS else range(a,b+1,st)):
    JB=JOBS[n] if JOBS else None; F=JB['frame'] if JB else B['frames'][n]; t=F['t']; e,l=C(F['eye']),C(F['look']); sk=.05*max(0,1-(t-23)/.7) if 23<=t<23.7 and not STEADY else 0; e=e+X((sk*math.sin(n*2.1),0,sk*math.cos(n*2.9))); cam.matrix_world=M.Translation(e)@(l-e).to_track_quat('-Z','Y').to_matrix().to_4x4()@M.Rotation(math.radians(F.get('roll',0)),4,'Z'); cd.angle=math.radians(F['fov'])
    for i,f in FIG.items():
        on=i in F['J']; [hide(o,not on) for o in allo(f)]
        if on: pose(i,F['J'][i],B['h'][i])
    for i,o in STN.items(): x,y,z,r=F['st'][i]; o.matrix_world=M.Translation((x,z,y))@M.Rotation(math.radians(r),4,'Y')@M.Rotation(math.radians(r*.6),4,'Z')@M.Diagonal((B['stones'][i][0],B['stones'][i][2],B['stones'][i][1],1))
    grow=3+3.2*min(1,max(0,(t-10.2)/4))+3.5*min(1,max(0,(t-14.8)/8)); die=max(0,1-(t-22.6)/2.6) if t>22.6 else 1
    for k,o in enumerate(rings): r=grow*(.45+.4*((k*.37+t*.22)%1)+.02*k); o.matrix_world=M.Translation((9,5,.4+.62*k+.12*math.sin(k*2+t*3)))@M.Rotation(.06*math.sin(t+k),4,'X')@M.Diagonal((r,r,2.2,1)); hide(o,die<=.02 or k>14*die)
    for k,ar in enumerate(arcs):
        for m_,o in enumerate(ar): q=lambda u:X((9+math.cos(k*1.57+u*.22+t*2.4)*(grow+1.5+u*.7),5+math.sin(k*1.57+u*.22+t*2.4)*(grow+1.5+u*.7),.3+.18*u)); put(o,q(m_),q(m_+1),.05*(1-m_/6)); hide(o,t>22.2)
    c=X((-9.5,-4.5,5.2)); v=X((9,5,.5)); hide(glow,True); hide(beam,not 21.05<=t<21.75); u=min(1,(t-21.05)/.12); u>0 and put(beam,c,c+(v-c)*u,1.5); hide(burst,not 21.55<=t<23.0); q=max(0,t-21.55); sph(burst,v,(.4+11*(1-math.exp(-q*4)),)*3) ; burst.color=(1,.6+.4*min(1,q),.65+.35*min(1,q),1)
    for o,x,z,h0,r in drops: y=h0-4.9*max(0,t-22.1)**2; hide(o,not 21.9<=t<24); sph(o,X((x,z,max(y,.02))),(r,r,r*(2.4 if y>.1 else .25)))
    for o,p,q,r in dust:  # landing dust and the pull dragging grit to the right
        if 13.3<=t<21.5: k=(t*(.35+.3*p)+q)%1; pos=X((-23+q*7+k*11,.6+4.4*r,.05+.5*k*p)); z=.014+.022*k
        elif 23.85<=t<26: k=(t-23.85)/2.15; pos=X((-30+q*9-k*1.5,.5+4.5*r,.08+.7*k*p)); z=(.06+.22*k)*(1-k*.8)
        else: z=0
        if 24.0<=t<25.2: k=(t-24)/1.2; pos=X((-13+q*20-k*(.6+p),3+9*r,.1+.9*p+.25*k)); z=.05+.12*p+.05*k      # haze drifting away from where the disc died
        hide(o,z==0); z and sph(o,pos,(z*1.5,z,z*.7))
    if JB and JB.get('plate'): [hide(o,True) for f in FIG.values() for o in allo(f)]; [hide(o,True) for o in rings+[q for a_ in arcs for q in a_]+[beam,burst,glow]+[q[0] for q in drops]+[q[0] for q in dust]+list(STN.values())]
    elif JB: [hide(o,True) for o in co.objects if o.type=='MESH' and o.name not in KEEP]; [hide(o,True) for i,f in FIG.items() if i not in JB['who'] for o in allo(f)]
    s.render.filepath=JB['out'] if JB else f'{OUT}/{n:04d}.jpg'; bpy.ops.render.render(write_still=True)
