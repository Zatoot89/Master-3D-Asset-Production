"""Build Pip, an original articulated studio robot, in a clean Blender process.

blender -b -t 6 --factory-startup --python-exit-code 1 -P build_pip.py -- OUTPUT
Coordinates in the design functions are in design units. The root converts to meters.
Front is Blender -Y, exported as glTF +Z. The floor is Blender Z=0.
"""
import argparse
import math
import sys
from math import sin, cos, pi, radians
from pathlib import Path
import bpy
from mathutils import Vector

C = bpy.context
S = C.scene
X = (0, pi / 2, 0)
F = (pi / 2, 0, 0)
O = (0, 0, 0)
FPS = 60
LAST = 180


def linear(code):
    v = [int(code[i:i+2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x < .04045 else ((x + .055) / 1.055) ** 2.4 for x in v) + (1,)


def paint(name, code, rough=.34, metal=0, glow=0, coat=0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value = m.diffuse_color = linear(code)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    if 'Coat Weight' in p.inputs:
        p.inputs['Coat Weight'].default_value = coat
    if glow:
        p.inputs['Emission Color'].default_value = linear(code)
        p.inputs['Emission Strength'].default_value = glow
    return m


def put(obj, name, parent, pos, mat=None, rot=O):
    obj.name = name
    obj.parent = parent
    obj.location = pos
    obj.rotation_euler = rot
    if mat:
        obj.data.name = name
        obj.data.materials.append(mat)
        for f in obj.data.polygons:
            f.use_smooth = True
    return obj


def joint(name, parent=None, pos=O):
    obj = bpy.data.objects.new(name, None)
    C.collection.objects.link(obj)
    obj.empty_display_type = 'PLAIN_AXES'
    obj.empty_display_size = .09
    return put(obj, name, parent, pos)


def oval(name, parent, pos, radii, mat, rot=O, n=32):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=n, ring_count=n // 2)
    obj = put(C.object, name, parent, pos, mat, rot)
    obj.scale = radii
    return obj


def cylinder(name, parent, pos, r, depth, mat, rot=O, edge=.012, n=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=n, radius=r, depth=depth)
    obj = put(C.object, name, parent, pos, mat, rot)
    if edge:
        b = obj.modifiers.new('Rolled edge', 'BEVEL')
        b.width = min(edge, depth * .45, r * .55)
        b.segments = 4
        b.harden_normals = True
        obj.modifiers.new('Panel normals', 'WEIGHTED_NORMAL')
    return obj


def rim(name, parent, pos, r, radius, mat, rot=O):
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=radius,
                                    major_segments=56, minor_segments=12)
    return put(C.object, name, parent, pos, mat, rot)


def shell(name, parent, pos, size, mat, power=3.4, dome=3.1, rot=O,
          taper=0.0, rings=20, sides=48):
    """Loft a superellipsoid in the XY plane. Pole triangles avoid repeated vertices."""
    def sp(v, p):
        return math.copysign(abs(v)**(2/p), v) if abs(v) > 1e-10 else 0
    x, y, z = [e * .5 for e in size]
    verts, faces = [(0, 0, -z)], []
    for i in range(1, rings):
        angle = pi * (i/rings - .5)
        h, a = sp(sin(angle), dome), sp(cos(angle), dome)
        for j in range(sides):
            t = 2 * pi * j / sides
            verts.append((x * a * sp(cos(t), power) * (1 - taper*h),
                          y * a * sp(sin(t), power), z*h))
    verts.append((0, 0, z))
    for j in range(sides):
        k = (j + 1) % sides
        faces.append((0, k+1, j+1))
        for i in range(rings - 2):
            p = 1 + i * sides
            faces.append((p+j, p+k, p+k+sides, p+j+sides))
        p = 1 + (rings-2) * sides
        faces.append((len(verts)-1, p+j, p+k))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    C.collection.objects.link(ob)
    return put(ob, name, parent, pos, mat, rot)


def trace(name, parent, points, thickness, mat):
    cr = bpy.data.curves.new(name, 'CURVE')
    cr.dimensions = '3D'
    cr.bevel_depth = thickness
    cr.bevel_resolution = 4
    cr.use_fill_caps = True
    cr.resolution_u = 8
    spl = cr.splines.new('POLY')
    spl.points.add(len(points) - 1)
    for p, co in zip(spl.points, points):
        p.co = (*co, 1)
    ob = bpy.data.objects.new(name, cr)
    C.collection.objects.link(ob)
    ob.name, ob.parent = name, parent
    cr.materials.append(mat)
    for i, co in enumerate([points[0], points[-1]]):
        oval(name + str(i), parent, co, (thickness,) * 3, mat, n=16)
    return ob


def make(scale, color):
    cream = paint('Porcelain', 'FFF3D9', .28, coat=.18)
    orange = paint('Clementine', color, .28, .12, coat=.28)
    navy = paint('Midnight enamel', '183147', .3, .45)
    dark = paint('Joint rubber', '142535', .48)
    gold = paint('Honey brass', 'FFBB5C', .25, .76)
    glass = paint('Visor', '061B2B', .24, .22, coat=.13)
    cyan = paint('Lagoon LED', '55F6FD', .24, .05, 2.3)
    amber = paint('Pilot flame', 'FF8842', .25, .1, 1.35)
    teal = paint('Ocean lacquer', '12838D', .29, .34)
    root = joint('Pip')
    root.scale = (scale,) * 3
    head = joint('HeadPivot', root, (0, 0, 1.79))
    shell('Helmet', head, O, (1.48, 1.066, .995), cream, 3.35, 3, F,
          rings=36, sides=80)
    # Gasket, rolled trim, then a dark convex lens. Each remains replaceable.
    shell('FaceSeal', head, (0, -.326, -.012), (1.385, .920, .44), navy,
          3.25, 2.7, F, rings=28, sides=72)
    shell('FaceRim', head, (0, -.361, -.012), (1.336, .879, .412), gold,
          3.28, 2.75, F, rings=28, sides=72)
    shell('FaceGlass', head, (0, -.386, -.012), (1.290, .831, .413), glass,
          3.25, 2.9, F, rings=32, sides=80)
    # The visible surfaces sit just ahead of the convex lens.
    eyes = []
    for s, side in [(-1, 'L'), (1, 'R')]:
        eye = joint('Blink_' + side, head, (s*.246, -.593, .033))
        eye.rotation_euler[2] = s*.057
        shell('Eye_' + side, eye, O, (.124, .243, .046), cyan, 2.4, 2.5, F, rings=16, sides=32)
        eyes.append(eye)
        for j in range(3):
            x = .339+j*.044
            shell('Blush_%s%d' % (side, j), head, (s*x, -.577+j*.007, -.126),
                  (.027, .056, .017), amber, 2.6, 2, (pi/2, .32, s*.17), rings=10, sides=16)
        # Coaxial ear assembly and perforated rear grille
        rot = (0, s*pi/2, 0)
        for nm, x, rad, length, mat in [
            ('Coupler', .720, .303, .10, dark), ('EarTrim', .759, .283, .093, gold),
            ('EarCup', .802, .260, .135, orange), ('EarPort', .868, .169, .034, navy),
            ('EarHub', .886, .115, .032, teal), ('EarLamp', .906, .046, .022, cyan)]:
            cylinder(nm+'_'+side, head, (s*x, 0, -.028), rad, length, mat, rot, .028)
        rim('EarHalo_'+side, head, (s*.888, 0, -.028), .133, .009, gold, rot)
        for j in range(3):
            shell('RearSlot_%s%d' % (side,j), head, (s*.315, .482, -.080+j*.072),
                  (.158,.035,.04), navy, 3, 2.3, (pi/2, 0, s*-.14), rings=10, sides=20)
    smile = [(t*.119, -.591, -.179+.065*t*t) for t in [i / 16 for i in range(-16, 17)]]
    trace('Smile', head, smile, .019, cyan)
    aerial = joint('Aerial', head, (.36, .035, .456))
    aerial.rotation_euler[1] = .32
    cylinder('WhipSocket', aerial, (0,0,.03), .099, .115, navy, edge=.022)
    cylinder('WhipRing', aerial, (0,0,.091), .08, .032, gold)
    cylinder('Whip', aerial, (0,0,.189), .023, .196, gold)
    oval('Beacon', aerial, (0,0,.30), (.091,)*3, orange)
    rim('BeaconBand', aerial, (0,0,.30), .089, .009, amber)
    cylinder('Neck', root, (0,0,1.245), .170, .286, dark)
    for i in range(3):
        cylinder('Collar%d' % i, root, (0,0,1.186+.05*i), .207-i*.01, .031, gold if i==1 else navy)
    shell('Torso', root, (0,0,.807), (.87,.698,.830), cream, 2.45, 2.7,
          taper=-.10, sides=64, rings=32)
    cylinder('Waist', root, (0,0,.426), .266, .112, navy, edge=.033)
    cylinder('Belt', root, (0,0,.465), .284, .04, orange)
    for nm, y, r, length, mat in [
        ('ChestTrim', -.328, .221, .080, orange), ('Dial', -.371, .181, .055, navy),
        ('Lens', -.402, .119, .046, teal), ('Core', -.426, .052, .022, cyan)]:
        cylinder(nm, root, (0,y,.84), r, length, mat, F, .017)
    rim('Aperture', root, (0,-.402,.84), .146, .011, gold, F)
    for j in range(7):
        t = (j-3) * .37
        oval('Light%d'%j, root, (.145*sin(t),-.411,.84+.145*cos(t)), (.012,)*3, cyan, n=12)
    shell('PowerCell', root, (0,.312,.815), (.488,.168,.508), teal, 3.6, 3.1)
    for j in range(4):
        shell('Cooling%d'%j, root, (0,.397,.742+.058*j), (.296,.027,.026), navy, 3, 3, rings=10, sides=20)
    arms = []
    for s, side in [(-1, 'L'), (1, 'R')]:
        x = s*.224
        cylinder('Ankle_'+side, root, (x,0,.357), .104,.256, dark)
        cylinder('AnkleTrim_'+side, root, (x,0,.33), .135,.049, gold)
        sole = shell('Sole_'+side, root, (x,-.056,.058), (.406,.56,.116), navy, 3.35, 4.9)
        # Keep a real support patch under each boot instead of one pole at floor level.
        for v in sole.data.vertices:
            if v.co.z < -.0565:
                v.co.z = -.058
        sole.data.update()
        shell('Boot_'+side, root, (x,-.059,.19), (.412,.56,.256), orange, 3, 2.68)
        shell('Toe_'+side, root, (x,-.177,.205), (.376,.365,.222), cream, 2.9, 2.45)
        a = joint('Shoulder_'+side, root, (s*.452,0,1.007))
        oval('ShoulderBearing_'+side, a, O, (.15,)*3, dark)
        cylinder('UpperLink_'+side, a, (0,0,-.198), .102, .326, gold)
        shell('Pauldron_'+side, a, (0,0,-.126), (.30,.332,.323), orange, 2.1, 2.65)
        b = joint('Elbow_'+side, a, (0,0,-.370))
        oval('Bearing_'+side, b, O, (.128,)*3, dark)
        cylinder('ForeLink_'+side,b,(0,0,-.161),.096,.313,navy)
        shell('Sleeve_'+side,b,(0,0,-.183),(.26,.286,.239),cream,2.1,2.8)
        cylinder('Cuff_'+side,b,(0,0,-.281),.138,.07,teal,edge=.02)
        cylinder('CuffTrim_'+side,b,(0,0,-.307),.127,.031,gold)
        c = joint('Wrist_'+side,b,(0,0,-.339))
        oval('WristBall_'+side,c,O,(.074,)*3,dark,n=24)
        shell('Palm_'+side,c,(0,0,-.09),(.241,.157,.2),navy,2.55,2.5)
        for i in [-1,0,1]:
            shell('Finger_%s%d'%(side,i+1), c, (i*.085,0,-.202+abs(i)*.019),
                  (.079,.119,.16), orange, 2.1, 2.5, (0,-i*.115,0), rings=12, sides=20)
        shell('Thumb_'+side,c,(-s*.119,-.042,-.108),(.1,.121,.163),orange,2.1,2.4,(0,s*.576,0),
              rings=14,sides=24)
        arms.append((a,b,c))
    return root, head, eyes, arms

def animate(head, eyes, arms):
    def pose(obj, f, xyz):
        obj.rotation_euler = [radians(v) for v in xyz]
        obj.keyframe_insert('rotation_euler', frame=f)
    # A root at the feet, physical pivots at the bearings and no torso scaling.
    for f, values in [(0,(-3,-5,-9)), (20,(3,-1,5)), (46,(-5,-8,13)),
                      (80,(-3,-5,10)), (103,(1,0,3)), (126,(-6,6,-10)),
                      (146,(4,2,-6)), (166,(-4,-5,-9)), (180,(-3,-5,-9))]:
        pose(head, f, values)
    for eye in eyes:
        for f, z in [(0,1),(16,1),(20,.08),(22,.08),(27,1),(117,1),(121,.08),(123,.08),(129,1),(180,1)]:
            eye.scale = (1,1,z)
            eye.keyframe_insert('scale', frame=f)
    a,b,c = arms[0]
    for f, rot in [(0,16),(32,23),(95,19),(135,13),(180,16)]:
        pose(a,f,(-6,rot,0))
    b.rotation_euler = (radians(-20),radians(-11),0)
    c.rotation_euler = (0,radians(4),radians(-20))
    a,b,c = arms[1]
    for f, ang, bend, wave in [(0,20,1,-4),(15,15,-4,-7),(33,72,44,9),
                              (48,85,68,9),(63,79,54,-6),(78,85,68,9),
                              (93,79,54,-6),(109,85,68,9),(130,60,33,7),
                              (152,17,-3,-4),(166,22,2,-4),(180,20,1,-4)]:
        pose(a, f, (-9,-ang,0))
        pose(b, f, (-13,-bend,0))
        pose(c, f, (0,-wave,0))


def studio(scale, width, height, samples):
    S.render.engine = 'CYCLES'
    S.cycles.samples = samples
    S.cycles.adaptive_threshold = .012
    S.cycles.use_denoising = False
    S.cycles.max_bounces = 4
    S.cycles.sample_clamp_indirect = 2.0
    S.cycles.diffuse_bounces = 2
    S.cycles.glossy_bounces = 3
    S.render.image_settings.color_mode = 'RGB'
    S.render.image_settings.compression = 15
    S.render.resolution_x, S.render.resolution_y = width, height
    S.render.resolution_percentage = 100
    S.render.image_settings.file_format = 'PNG'
    S.world = bpy.data.worlds.new('Cyclorama')
    S.world.use_nodes = True
    bg = S.world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value = (.28,.38,.50,1)
    bg.inputs['Strength'].default_value = .48
    try:
        S.view_settings.look = 'AgX - Medium High Contrast'
    except TypeError:
        pass
    # Seamless background and lights belong to the editable stage only.
    track = [(-80,0),(2,0)] + [(2+4*sin(i*pi/40),4-4*cos(i*pi/40)) for i in range(1,21)] + [(6,45)]
    me = bpy.data.meshes.new('Sweep')
    me.from_pydata([(x*scale,y*scale,z*scale) for y,z in track for x in [-60,60]],
                   [],[(i,i+1,i+3,i+2) for i in range(0,2*len(track)-2,2)])
    obj = bpy.data.objects.new('Backdrop',me)
    C.collection.objects.link(obj)
    put(obj, 'Sweep',None,O,paint('Deep ocean','254459',.75))
    def point(obj, pos, target):
        obj.location = Vector(pos)*scale
        obj.rotation_euler = (Vector(target)*scale - obj.location).to_track_quat('-Z','Y').to_euler()
    for n,pos,w,power,rgb,tgt in [
        ('Key',(-3.9,-4,5.8),4.1,540,(1,.82,.64),(0,0,1.25)),
        ('Fill',(4.6,-3,3.2),3.4,345,(.64,.84,1),(0,0,1.45)),
        ('Edge',(1.8,2,4.4),2.5,620,(1,.69,.40),(0,0,1.4)),
        ('Strip',(-3.5,1.6,3.2),2.6,480,(.42,.82,1),(0,0,1)),
        ('Pool',(-1,1.8,2.8),3.4,240,(.34,.85,.98),(0,4,.7))]:
        bpy.ops.object.light_add(type='AREA')
        ob = C.object
        ob.name = n
        ob.data.shape = 'DISK'
        ob.data.size = w*scale
        ob.data.energy = power*scale**2
        ob.data.color = rgb
        point(ob,pos,tgt)
    bpy.ops.object.camera_add()
    cam = C.object
    S.camera = cam
    cam.name = 'Portrait'
    cam.data.lens = 65
    cam.data.clip_start = scale*.035
    cam.data.clip_end = scale*150
    dist = 6.3 * max(1, width/height)
    point(cam, (.346*dist,-.91*dist,1.37+.216*dist),(.06,0,1.37))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('output', type=Path)
    ap.add_argument('--scale',type=float,default=.14)
    ap.add_argument('--accent',default='FF6824')
    ap.add_argument('--hero',action='store_true')
    ap.add_argument('--samples',type=int,default=32)
    ap.add_argument('--width',type=int,default=1920)
    ap.add_argument('--height',type=int,default=1080)
    args = ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    if not .01 <= args.scale <= 10 or len(args.accent) != 6 or min(args.width,args.height)<64 or args.samples<1:
        ap.error('Use scale .01–10, six hex digits, dimensions >=64 and positive samples')
    out = args.output.resolve()
    out.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    global S
    S = C.scene
    S.render.fps, S.frame_start, S.frame_end = FPS, 0, LAST
    S.unit_settings.system = 'METRIC'
    root, head, eyes, arms = make(args.scale, args.accent)
    animate(head, eyes, arms)
    S.frame_set(0)
    bpy.ops.object.select_all(action='DESELECT')
    for ob in [root, *root.children_recursive]:
        ob.select_set(True)
    C.view_layer.objects.active = root
    opts = dict(filepath=str(out/'Pip.glb'),export_format='GLB',use_selection=True,
                export_yup=True,export_animations=True,export_force_sampling=True,
                export_frame_range=True,export_animation_mode='ACTIVE_ACTIONS',
                export_nla_strips_merged_animation_name='Greeting',export_apply=True)
    if 'FINISHED' not in bpy.ops.export_scene.gltf(**opts):
        raise RuntimeError('GLB export failed')
    studio(args.scale, args.width, args.height, args.samples)
    S.frame_set(48)
    S.render.filepath = '//frames/Pip_'
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Pip.blend'), compress=True)
    if args.hero:
        S.render.filepath = str(out/'Pip.png')
        bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    main()
