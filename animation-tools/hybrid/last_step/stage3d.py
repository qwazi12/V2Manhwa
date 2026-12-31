"""BLENDER STAGE. blender -b --python stage3d.py -- movement.json camera.json preview_dir
Stands the baked movement in a 3D world, films it with real perspective cameras, writes what each camera sees
(for the drawing stage) and renders a grey preview. Cameras are functions of time, so every frame rate shares them."""
import bpy, json, sys, math, os
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view as see
mv, out, prev = sys.argv[sys.argv.index('--') + 1:]; M = json.load(open(mv)); F, HZ = M['frames'], M['hz']
S = lambda u: (lambda v: v * v * (3 - 2 * v))(min(1, max(0, u))); L = lambda a, b, u: a + (b - a) * u
# name, from, to, (centre x, centre y, width of view in metres, roll) at start and end, follow
SHOTS = [('A', 0, 2.0, (-.35, 1.02, 5.3, 0), (-.25, .98, 4.7, 0), 'run'), ('B', 2.0, 2.62, (.62, .36, 2.1, 4), (.30, .40, 2.3, 6), None), ('C', 2.62, 3.08, (2.62, .82, 3.4, -3), (2.50, .80, 3.3, -4), None),
         ('N', 3.08, 3.5, (0, 0, 1, 0), (0, 0, 1, 0), 'art'), ('T', 3.5, 4.0, (.62, .98, 4.3, -3), (.50, .95, 4.1, -4), None), ('D', 4.0, 5.6, (.50, .95, 4.1, -4), (.22, .82, 3.5, -2), None),
         ('E', 5.6, 7.0, (0, 0, 1, 0), (0, 0, 1, 0), 'art'), ('F', 7.0, 8.6, (.20, .80, 3.9, 5), (.95, .95, 3.6, 1), None), ('G', 8.6, 10.01, (1.08, 1.27, 2.6, 0), (1.05, 1.32, 2.3, 0), None)]
sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 50; cam.data.sensor_width = 36; cam.data.clip_end = 2000
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 960, 540, 100
def aim(t, f):
    n, a, b, p, q, how = next(s for s in SHOTS if s[1] <= t < s[2]); u = S((t - a) / (b - a)) if n not in 'A' else (t - a) / (b - a); x, y, w, r = (L(i, j, u) for i, j in zip(p, q))
    if how == 'run': x += 7.97 - 2.75 * t
    k = 0
    for at, size in ((M['events']['catch'], .035), (4.88, .03), (8.02, .012)):
        d = t - at
        if d > 0: k += size * math.exp(-d * 9) * math.sin(d * 70)
    y += k; x += k * .4
    cam.matrix_world = Matrix.Translation((x, -w * 50 / 36, y)) @ Matrix.Rotation(math.radians(90), 4, 'X') @ Matrix.Rotation(math.radians(r), 4, 'Z'); return n
def px(p): v = see(sc, cam, Vector(p)); return [round(v.x * 960, 3), round((1 - v.y) * 540, 3)]
T = []
for i, f in enumerate(F):
    n = aim(i / HZ, f); bpy.context.view_layer.update(); T.append(dict(shot=n, o=px((0, 0, 0)), x=px((1, 0, 0)), far=px((0, 45, 8)), farx=px((10, 45, 8))))
json.dump(dict(shots=[[s[0], s[1], min(s[2], 10)] for s in SHOTS], cam=T), open(out, 'w'))
# grey preview, 24 a second
def mat(n, c): m = bpy.data.materials.new(n); m.diffuse_color = (*c, 1); return m
MH, MP, MD = mat('H', (.25, .32, .5)), mat('P', (.55, .3, .25)), mat('deck', (.5, .5, .52)); B = {}
def ob(kind, name, m, r):
    (bpy.ops.mesh.primitive_cylinder_add if kind == 'c' else bpy.ops.mesh.primitive_uv_sphere_add)(radius=r, **(dict(depth=1) if kind == 'c' else {})); o = bpy.context.object; o.name = name; o.data.materials.append(m); B[name] = o; return o
bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.scale = (16, 2.2, .8); o.location = (8, .3, -.4); o.data.materials.append(MD)
SEG = [('hip', 'neck', .13, 0), ('sh', 'elbR', .055, -.2), ('elbR', 'handR', .045, -.2), ('sh', 'elbL', .055, .2), ('elbL', 'handL', .045, .2), ('hip', 'kneeR', .085, -.1), ('kneeR', 'ankR', .06, -.1), ('hip', 'kneeL', .085, .1), ('kneeL', 'ankL', .06, .1)]
for w, m in (('H', MH), ('P', MP)):
    for k, (a, b, r, z) in enumerate(SEG): ob('c', f'{w}{k}', m, r)
    ob('s', w + 'head', m, .13)
def pose(f):
    for w in 'HP':
        J = f[w]
        for k, (a, b, r, z) in enumerate(SEG):
            p, q = Vector((J[a][0], z, J[a][1])), Vector((J[b][0], z, J[b][1])); d = q - p; o = B[f'{w}{k}']; o.matrix_world = Matrix.Translation((p + q) / 2) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Diagonal((1, 1, d.length, 1))
        h = J['head']; B[w + 'head'].location = (J['neck'][0] - math.sin(h) * .2, 0, J['neck'][1] + math.cos(h) * .2)
sc.render.engine = 'BLENDER_WORKBENCH'; sc.display.shading.color_type = 'MATERIAL'; sc.display.shading.show_shadows = True; sc.render.image_settings.file_format = 'JPEG'; os.makedirs(prev, exist_ok=True)
for k in range(240):
    i = k * HZ // 24; n = aim(i / HZ, F[i])
    if n in 'NE': cam.matrix_world = Matrix.Translation((.4, -4.5, .95)) @ Matrix.Rotation(math.radians(90), 4, 'X')
    pose(F[i]); sc.render.filepath = f'{prev}/{k:04d}.jpg'; bpy.ops.render.render(write_still=True)
