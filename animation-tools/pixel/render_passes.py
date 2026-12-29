"""Blender stage of the pixel pipeline (pix-1).

    blender -b --factory-startup -P pixel/render_passes.py -- JOB.json

Reads a movement file (the same bake the grey renderer reads), a character and world kit, and
a job (frames, canvas, cadence). Builds kit-specific figures and the place, then for every
frame writes two low-resolution pictures with anti-aliasing off:

  id/NNNN.png     who and what is under each pixel: R = entity, G = material, B = part (each k*17)
  light/NNNN.png  form shading of each pixel (white world, world-fixed light)
  shadow/NNNN.png black where a cast shadow falls

and meta.json: camera, sub-pixel remainder, projected face points, actor distances.
Nothing here chooses a colour: colours belong to the palette stage (pixelize.py).
"""
import bpy, json, math, sys, random, os
from mathutils import Vector as X, Matrix as M
from bpy_extras.object_utils import world_to_camera_view

JOB = json.load(open(sys.argv[sys.argv.index('--') + 1]))
B = json.load(open(JOB['bake'])); KIT = json.load(open(JOB['kit'])); OUT = JOB['out']
W, Hh, MG = JOB['width'], JOB['height'], JOB['margin']; RW, RH = W + 2 * MG, Hh + 2 * MG
FR = JOB['frames']            # [{"f": film frame, "pose": {actor: frame to pose from}, "shot": name}]
ENT = JOB['entities']         # actor -> entity number (1..8); 9 place, 10 props, 11 cloth
MAT = KIT['material_ids']     # material name -> number
os.makedirs(OUT + '/id', exist_ok=True); os.makedirs(OUT + '/light', exist_ok=True); os.makedirs(OUT + '/shadow', exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; co = s.collection
C = lambda p: X((p[0], p[2], p[1]))           # movement file is y-up; same mapping as grey3d/render.py
lin = lambda v: v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4
def idcol(e, m, p): return (lin(e * 17 / 255), lin(m * 17 / 255), lin(p * 17 / 255), 1)

def prim(op, **k):
    op(**k); o = bpy.context.object; m = o.data; bpy.data.objects.remove(o)
    for p in m.polygons: p.use_smooth = True
    return m
CONE = {t: prim(bpy.ops.mesh.primitive_cone_add, vertices=12, radius1=1, radius2=t, depth=1) for t in (.6, .8, 1.0, 1.35)}
BALL = prim(bpy.ops.mesh.primitive_uv_sphere_add, segments=14, ring_count=8, radius=1)
bpy.ops.mesh.primitive_cube_add(size=1); _o = bpy.context.object; CUBE = _o.data; bpy.data.objects.remove(_o)

def ob(mesh, e, m, p, name='o', copy=False):
    o = bpy.data.objects.new(name, mesh.copy() if copy else mesh); co.objects.link(o); o.color = idcol(e, MAT[m], p); return o
def put(o, a, b, r, r2=None):
    d = b - a; o.matrix_world = M.Translation((a + b) / 2) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ M.Diagonal((r, r2 or r, max(d.length, 1e-4), 1))
def sph(o, p, r, q=None): o.matrix_world = M.Translation(p) @ (q or M.Identity(4)) @ M.Diagonal((*r, 1))
def box(c, z, e, m, p): o = ob(CUBE, e, m, p); o.matrix_world = M.Translation(c) @ M.Diagonal((*z, 1)); return o

# ---------------------------------------------------------------- figures
PART = dict(torso=1, skirt=2, head=3, hair=4, armL=5, armR=6, legL=7, legR=8, handL=9, handR=10, trim=11, extra=12)
NS, NR = 12, 4
def skirt_mesh():
    me = bpy.data.meshes.new('skirt'); v = [(0, 0, 0)] * (NS * NR); f = []
    for k in range(NR - 1):
        for i in range(NS): a = k * NS + i; b = k * NS + (i + 1) % NS; f.append((a, b, b + NS, a + NS))
    me.from_pydata(v, [], f)
    for p in me.polygons: p.use_smooth = True
    return me
FIG = {}
for a in B['h']:
    if a not in ENT: continue
    k = KIT['actors'][a]; e = ENT[a]; f = {}
    f['spine'] = ob(CONE[.8], e, 'robe', PART['torso']); f['belly'] = ob(CONE[1.0], e, 'robe', PART['torso']); f['shl'] = ob(CONE[1.0], e, 'robe', PART['torso'])
    f['neck'] = ob(CONE[1.0], e, 'skin', PART['head']); f['head'] = ob(BALL, e, 'skin', PART['head']); f['cap'] = ob(BALL, e, 'hair', PART['hair'])
    f['fringe'] = ob(BALL, e, 'hair', PART['hair']); f['knot'] = ob(BALL, e, 'hair', PART['hair'])
    f['hairc'] = [ob(CONE[.6], e, 'hair', PART['hair']) for _ in range(12)]; f['spikes'] = [ob(CONE[.6], e, 'hair', PART['hair']) for _ in range(6)]
    f['skirt'] = ob(skirt_mesh(), e, 'robe', PART['skirt']); f['sash'] = ob(BALL, e, 'sash', PART['trim']); f['tail'] = ob(CONE[.6], e, 'sash', PART['trim'])
    f['collar'] = [ob(CONE[.6], e, 'collar', PART['trim']) for _ in range(2)]; f['wound'] = ob(BALL, e, 'blood', PART['extra'])
    for n in 'LR':
        arm = PART['arm' + n]; leg = PART['leg' + n]
        f[n + 'up'] = ob(CONE[1.0], e, 'robe', arm); f[n + 'band'] = ob(CONE[1.0], e, 'band', arm); f[n + 'fore'] = ob(CONE[.8], e, 'wrap', arm)
        f[n + 'hand'] = ob(BALL, e, 'skin', PART['hand' + n]); f[n + 'thigh'] = ob(CONE[.8], e, 'legs', leg); f[n + 'shin'] = ob(CONE[.8], e, 'shin', leg); f[n + 'foot'] = ob(CUBE, e, 'legs', leg)
    FIG[a] = f

LAG = {}     # cloth memory per actor: hem centre lags the body
def pose(a, j, H, t, dt):
    f = FIG[a]; k = KIT['actors'][a]; p = {q: C(v) for q, v in j.items() if q != 'hair'}
    sp = p['spine'].normalized(); fr = p['chestf'].normalized(); rt = p['chestr'].normalized(); nose = p['nose'].normalized(); face = p['face'].normalized()
    hip = p['hip']; mid = hip + sp * .12 * H; b = k.get('build', 1.0)
    put(f['belly'], hip, mid + sp * .04 * H, .078 * H * b, .064 * H * b); put(f['spine'], p['neck'], mid, .09 * H * b, .078 * H * b); put(f['shl'], p['Lsh'], p['Rsh'], .04 * H)
    put(f['neck'], p['neck'] - sp * .02 * H, p['head'], .026 * H)
    q = nose.to_track_quat('Y', 'Z').to_matrix().to_4x4(); hd = p['head']; up = X((0, 0, 1))
    sph(f['head'], hd, (.049 * H, .058 * H, .065 * H), q)
    sph(f['cap'], hd - nose * .016 * H + up * .02 * H, (.054 * H, .058 * H, .064 * H), q)
    fz = k.get('fringe', 0); f['fringe'].hide_render = fz == 0
    if fz: sph(f['fringe'], hd + nose * .036 * H + up * .045 * H, (.046 * H, .03 * H, .028 * H * fz), q)
    kn = k.get('knot', 0); f['knot'].hide_render = kn == 0
    if kn: sph(f['knot'], hd - nose * .01 * H + up * (.075 + .02 * kn) * H, (.022 * H * kn,) * 3)
    sk = k.get('spikes', 0)
    for i, o in enumerate(f['spikes']):
        o.hide_render = i >= sk
        if i < sk:
            an = (i - (sk - 1) / 2) * .55
            if k.get('spike_mode') == 'locks': d = (-nose * .75 + rt * math.sin(an) * 1.1 - up * .55).normalized(); put(o, hd + d * .035 * H + up * .02 * H, hd + d * k.get('spike_len', .1) * H, .03 * H)
            else: d = (up * math.cos(an) + rt * math.sin(an) - nose * .35).normalized(); put(o, hd + d * .05 * H, hd + d * k.get('spike_len', .125) * H, .024 * H)
    Q = [C(v) for v in j.get('hair', [])]; n = len(Q) - 1; hw = k.get('hair_width', .026)
    for i, o in enumerate(f['hairc']):
        o.hide_render = i >= n
        if i < n: put(o, Q[i], Q[i + 1], hw * H * (1 - .6 * i / max(n, 1)))
    # limbs
    for n_ in 'LR':
        s_, e_, h_ = p[n_ + 'sh'], p[n_ + 'elbow'], p[n_ + 'hand']
        put(f[n_ + 'up'], s_, e_, .037 * H); put(f[n_ + 'fore'], e_, h_, .026 * H if k.get('sleeve', 'wrap') == 'wrap' else .036 * H)
        f[n_ + 'band'].hide_render = not k.get('band_on'); u = (e_ - s_)
        if k.get('band_on'): put(f[n_ + 'band'], s_ + u * .62, s_ + u * .8, .041 * H)
        d = (h_ - e_).normalized(); sph(f[n_ + 'hand'], h_ + d * .02 * H, (.021 * H, .03 * H, .026 * H), d.to_track_quat('Y', 'Z').to_matrix().to_4x4())
        put(f[n_ + 'thigh'], p[n_ + 'hip'], p[n_ + 'knee'], .05 * H); put(f[n_ + 'shin'], p[n_ + 'knee'], p[n_ + 'ankle'], .037 * H)
        sh = (p[n_ + 'knee'] - p[n_ + 'ankle']).normalized(); low = p[n_ + 'ankle'].z < .075 * H; ax = face if low else (face - sh * face.dot(sh)); ax = ax.normalized() if ax.length > .2 else X((0, 0, -1))
        u2 = X((0, 0, 1)) if low else sh; u2 = u2 - ax * u2.dot(ax); u2 = u2.normalized() if u2.length > .1 else X((0, 0, 1)); r2 = ax.cross(u2)
        c = p[n_ + 'ankle'] + ax * .04 * H - u2 * .02 * H; c.z = max(c.z, .02 * H); f[n_ + 'foot'].matrix_world = M.Translation(c) @ M((r2, ax, u2)).transposed().to_4x4() @ M.Diagonal((.05 * H, .14 * H, .04 * H, 1))
    # robe skirt: four rings from waist to hem, wide enough to hold both legs, hem lagging behind the body
    hem = k.get('hem', .5); Lk, Rk = p['Lknee'], p['Rknee']; Lm = Lk.lerp(p['Lankle'], hem); Rm = Rk.lerp(p['Rankle'], hem)
    cm = (Lm + Rm) / 2; st = LAG.get(a)
    if st is None or dt <= 0 or dt > .2: st = dict(c=cm.copy(), v=X((0, 0, 0)))
    else:
        acc = (cm - st['c']) * 220 - st['v'] * 22; st['v'] = st['v'] + acc * dt; st['c'] = st['c'] + st['v'] * dt
        off = st['c'] - cm
        if off.length > .14 * H: st['c'] = cm + off.normalized() * .14 * H
    LAG[a] = st; wind = X((math.sin(t * 2.3 + ENT[a]) * .012 + .018, math.sin(t * 1.7 + ENT[a] * 2) * .008, 0)) * H
    rings = [(mid, None, .092 * H * b, .08 * H * b), (hip - sp * .03 * H, None, .104 * H * b, .09 * H * b), ((Lk + Rk) / 2, (Lk, Rk), .062 * H, .062 * H), (st['c'] + wind, (Lm, Rm), .07 * H, .07 * H)]
    co_ = []
    for ci, (c, legs, ra, rb) in enumerate(rings):
        dn = sp if ci < 2 else (rings[1][0] - c).normalized() if (rings[1][0] - c).length > 1e-3 else sp
        r_ = rt - dn * rt.dot(dn); r_ = r_.normalized() if r_.length > .05 else rt; f_ = dn.cross(r_); f_ = f_ if f_.dot(fr) >= 0 else -f_
        if legs: ra += min(.085 * H, max(abs((q_ - c).dot(r_)) for q_ in legs)); rb += min(.085 * H, max(abs((q_ - c).dot(f_)) for q_ in legs))
        for i in range(NS): th = 2 * math.pi * i / NS; co_ += list(c + r_ * math.cos(th) * ra + f_ * math.sin(th) * rb)
    f['skirt'].data.vertices.foreach_set('co', co_); f['skirt'].data.update()
    sph(f['sash'], mid, (.096 * H * b, .084 * H * b, .022 * H), sp.to_track_quat('Z', 'Y').to_matrix().to_4x4() if abs(sp.z) < .999 else None)
    tl = mid + fr * .078 * H - rt * .03 * H; f['tail'].hide_render = not k.get('sash_tail')
    if k.get('sash_tail'): put(f['tail'], tl, tl - X((0, 0, .2 * H)) + (st['c'] - cm) * .8 + wind, .02 * H)
    for sg, o in zip((-1, 1), f['collar']):
        o.hide_render = not k.get('collar_on')
        if k.get('collar_on'): put(o, mid + sp * .13 * H + fr * .088 * H, p['neck'] + fr * .045 * H + rt * sg * .034 * H, .014 * H)
    f['wound'].hide_render = not k.get('wound')
    if k.get('wound'): sph(f['wound'], hip + sp * .09 * H + fr * .066 * H - rt * .012 * H, (.034 * H, .022 * H, .04 * H))
    # face points for the palette stage (drawn there as pixels, only where this head's skin is on top)
    hr = nose.cross(up); hr = hr.normalized() if hr.length > .1 else rt; hu = hr.cross(nose)
    eye = lambda sgn: hd + nose * .05 * H + hr * sgn * .02 * H + hu * .006 * H
    return dict(eyeL=eye(-1), eyeR=eye(1), mouth=hd + nose * .052 * H - hu * .03 * H, browL=eye(-1) + hu * .014 * H, browR=eye(1) + hu * .014 * H, head=hd, top=hd + hu * .07 * H, nose=nose, hip=hip)

def allo(f): return [o for v in f.values() for o in (v if isinstance(v, list) else [v])]

# ---------------------------------------------------------------- the place
WK = KIT['world']; rnd = random.Random(WK.get('seed', 7)); E_PLACE, E_PROP, E_CLOTH = 9, 10, 11
gx0, gz0, gx1, gz1 = WK['paving_area']; sl = WK['slab']
verts = {1: [], 2: [], 3: []}
x = gx0
while x < gx1:
    z = gz0
    while z < gz1:
        verts[rnd.choice((1, 1, 2, 2, 3))].append((x, z)); z += sl
    x += sl
for tone, lst in verts.items():
    me = bpy.data.meshes.new('pave'); v = []; f = []
    for i, (x, z) in enumerate(lst): v += [(x, z, 0), (x + sl, z, 0), (x + sl, z + sl, 0), (x, z + sl, 0)]; f.append((4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3))
    me.from_pydata(v, [], f); o = bpy.data.objects.new('pave', me); co.objects.link(o); o.color = idcol(E_PLACE, MAT['pave%d' % tone], 1)
box((0, 0, -.06), (600, 600, .1), E_PLACE, 'far', 2)
BAN = []
for p in B['places']:
    if p['kind'] == 'floor': continue
    x0, z0, x1, z1 = p['foot']; h = p['h']; cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    if p['kind'] == 'wall':
        box((cx, cz, h / 2), (x1 - x0, z1 - z0, h), E_PLACE, 'wall', 3); box((cx, cz, h + .15), (x1 - x0, z1 - z0 + .5, .3), E_PLACE, 'cap', 4); box((cx, cz - .05, .25), (x1 - x0, z1 - z0 + .3, .5), E_PLACE, 'cap', 4)
        xx = x0 + 2
        while xx < x1 - 1:
            box((xx, cz, h / 2 + .2), (.7, z1 - z0 + .36, h + .4), E_PLACE, 'cap', 5)
            if int(xx) % 2 == 0: BAN.append((xx + WK['pillar_gap'] / 2, z0 - .12, h - .25))
            xx += WK['pillar_gap']
    elif p['kind'] == 'building':
        box((cx, cz, h / 2), (x1 - x0, z1 - z0, h), E_PLACE, 'wall', 6); box((cx, cz, h * .62), (x1 - x0 + 2.2, z1 - z0 + 2.2, .5), E_PLACE, 'roof', 7); box((cx, cz, h + .3), (x1 - x0 + 3, z1 - z0 + 3, .8), E_PLACE, 'roof', 7); box((cx, cz, h + 1.0), (x1 - x0 + 1, z1 - z0 + 1, .7), E_PLACE, 'roof', 8)
    elif p['kind'] == 'door': box((cx, cz - .06, h / 2), (x1 - x0, z1 - z0, h), E_PLACE, 'wood', 9)
BNX, BNY = 3, 6; BANO = []
for (bx, bz, top) in BAN:
    me = bpy.data.meshes.new('ban'); v = [(0, 0, 0)] * (BNX * BNY); f = [(r * BNX + c, r * BNX + c + 1, (r + 1) * BNX + c + 1, (r + 1) * BNX + c) for r in range(BNY - 1) for c in range(BNX - 1)]
    me.from_pydata(v, [], f); o = bpy.data.objects.new('ban', me); co.objects.link(o); o.color = idcol(E_CLOTH, MAT['banner'], 1); BANO.append((o, bx, bz, top))
def banners(t):
    for n, (o, bx, bz, top) in enumerate(BANO):
        c_ = []
        for r in range(BNY):
            u = r / (BNY - 1); sway = math.sin(t * 2.1 + n * 1.3 + u * 2.2) * .22 * u + .12 * u * u
            for c in range(BNX): c_ += [bx + (c - 1) * .42 + sway * .6, bz - sway * .5 - .02 - .05 * u, top - u * 2.1]
        o.data.vertices.foreach_set('co', c_); o.data.update()
STN = {i: ob(CUBE, E_PROP, 'stone', 1 + n % 3) for n, i in enumerate(B['stones'])}

# ---------------------------------------------------------------- render set-up
s.render.engine = 'BLENDER_WORKBENCH'; d = s.display.shading; s.display.render_aa = 'OFF'
s.view_settings.view_transform = 'Standard'; s.view_settings.look = 'None'; s.render.dither_intensity = 0; s.render.film_transparent = False
w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = False
s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = RW, RH, 100
s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGB'; s.render.image_settings.compression = 15
cd = bpy.data.cameras.new('c'); cd.clip_end = 400; cd.clip_start = .05; cam = bpy.data.objects.new('c', cd); co.objects.link(cam); s.camera = cam
LD = WK.get('light_direction', [.5, .45, .72])
def pass_id(): d.light = 'FLAT'; d.color_type = 'OBJECT'; d.show_shadows = False; d.show_cavity = False; w.color = (0, 0, 0)
def pass_light(shadow=False):
    d.light = 'STUDIO'; d.color_type = 'SINGLE'; d.single_color = (1, 1, 1); d.show_shadows = shadow; d.shadow_intensity = 1.0; d.show_cavity = False
    d.show_specular_highlight = False; d.use_world_space_lighting = True; s.display.light_direction = LD; w.color = (1, 1, 1)
def pass_shadow(): pass_light(True)
def px(p):      # world point -> canvas pixel (x right, y down), margin removed
    v = world_to_camera_view(s, cam, p); return [v.x * RW - MG, (1 - v.y) * RH - MG, v.z]

META = dict(width=W, height=Hh, margin=MG, fps=B['fps'], frames=[]); anchor = None; shot = None; p0 = None; last_t = {}
for n, fr_ in enumerate(FR):
    F = B['frames'][fr_['f']]; t = F['t']; e, l = C(F['eye']), C(F['look'])
    cam.matrix_world = M.Translation(e) @ (l - e).to_track_quat('-Z', 'Y').to_matrix().to_4x4() @ M.Rotation(math.radians(F.get('roll', 0)), 4, 'Z')
    fpx = (W / 2) / math.tan(math.radians(F['fov']) / 2); cd.sensor_fit = 'HORIZONTAL'; cd.angle = 2 * math.atan((RW / 2) / fpx); cd.shift_x = cd.shift_y = 0
    bpy.context.view_layer.update()
    if fr_['shot'] != shot: shot = fr_['shot']; anchor = l.copy(); p0 = px(anchor)     # a world point fixed for the shot
    pt = px(anchor); sx = p0[0] + round(pt[0] - p0[0]); sy = p0[1] + round(pt[1] - p0[1]); rx, ry = pt[0] - sx, pt[1] - sy
    # move the picture by the remainder with lens shift (no change of perspective), so the place stays on whole pixels
    cd.shift_x = rx / RW; cd.shift_y = -ry / RW; bpy.context.view_layer.update(); chk = px(anchor)
    if abs(chk[0] - sx) > .02 or abs(chk[1] - sy) > .02:
        cd.shift_x = -rx / RW; cd.shift_y = ry / RW; bpy.context.view_layer.update(); chk = px(anchor)
    snap_err = max(abs(chk[0] - sx), abs(chk[1] - sy))
    row = dict(f=fr_['f'], t=t, shot=shot, sub=[rx, ry], snap_err=snap_err, focal_px=fpx, actors={}, cam=dict(eye=list(e), look=list(l), fov=F['fov']))
    for a, f in FIG.items():
        src = B['frames'][fr_['pose'].get(a, fr_['f'])]; on = a in src['J']
        for o in allo(f): o.hide_render = not on
        if not on: continue
        ts = src['t']; fp = pose(a, src['J'][a], B['h'][a], ts, ts - last_t.get(a, ts)); last_t[a] = ts
        dist = (fp['head'] - e).length; toc = (e - fp['head']).normalized()
        row['actors'][a] = dict(pose_from=fr_['pose'].get(a, fr_['f']), dist=dist, facing=fp['nose'].dot(toc), headpx=.06 * B['h'][a] * fpx / max(dist, .1),
                                **{q: px(fp[q]) for q in ('eyeL', 'eyeR', 'mouth', 'browL', 'browR', 'head', 'top', 'hip')})
    for i, o in STN.items():
        x, y, z, r = F['st'][i]; sz = B['stones'][i]
        o.matrix_world = M.Translation((x, z, y)) @ M.Rotation(math.radians(r), 4, 'Y') @ M.Rotation(math.radians(r * .6), 4, 'Z') @ M.Diagonal((sz[0], sz[2], sz[1], 1))
    banners(t)
    mw = cam.matrix_world; row['cam'].update(right=list(mw.col[0].xyz), up=list(mw.col[1].xyz), fwd=list(-mw.col[2].xyz), anchor_px=[sx, sy])
    for nm, fn in (('id', pass_id), ('light', pass_light), ('shadow', pass_shadow)):
        fn(); s.render.filepath = '%s/%s/%04d.png' % (OUT, nm, fr_['f']); bpy.ops.render.render(write_still=True)
    META['frames'].append(row)
json.dump(META, open(OUT + '/meta.json', 'w'))
print('PIXPASS done', len(FR), 'frames')
