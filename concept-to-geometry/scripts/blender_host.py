"""Internal Blender runner for re-import, evaluated bounds and inspection cameras."""
import json
import math
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector


def imported(path, fps, frame):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps = fps
    if 'FINISHED' not in bpy.ops.import_scene.gltf(filepath=str(path)):
        raise ValueError('Blender import failed')
    scene.frame_set(frame)
    deps = bpy.context.evaluated_depsgraph_get()
    count = triangles = 0
    lower,upper = np.full(3,np.inf),np.full(3,-np.inf)
    corners = []
    for ob in scene.objects:
        if ob.type != 'MESH':
            continue
        ev = ob.evaluated_get(deps)
        T = np.array(ev.matrix_world)
        geo = ev.data
        xyz = np.empty(len(geo.vertices)*3,dtype=np.float32)
        geo.vertices.foreach_get('co',xyz)
        world = xyz.reshape(-1,3) @ T[:3,:3].T + T[:3,3]
        if not len(world) or not len(geo.loop_triangles) or not np.isfinite(world).all():
            raise ValueError('Empty or nonfinite mesh '+ob.name)
        count += 1
        triangles += len(geo.loop_triangles)
        lower,upper = np.minimum(lower,world.min(axis=0)),np.maximum(upper,world.max(axis=0))
        corners.extend(ev.matrix_world @ Vector(c) for c in ev.bound_box)
    if not triangles:
        raise ValueError('No imported triangles')
    def to_glb(v):
        return [float(v[0]),float(v[2]),float(-v[1])]
    p,q = to_glb(lower),to_glb(upper)
    info = {'version':bpy.app.version_string,'mesh_instances':count,'placed_triangles':triangles,
            'bounds_m': [list(map(min, p,q)),list(map(max, p,q))],
            'frame':frame,'fps':fps,'actions':sorted(a.name for a in bpy.data.actions),
            'materials':sorted(m.name for m in bpy.data.materials)}
    return scene,info,corners


def render(scene,options,corners):
    # Imported cameras and lights do not control the inspection lighting.
    for obj in scene.objects:
        if obj.type=='LIGHT':
            obj.hide_render=True
    w,h = options['width'],options['height']
    scene.render.engine='CYCLES'
    scene.cycles.samples=options['samples']
    scene.cycles.max_bounces=4
    scene.cycles.use_denoising=False
    scene.cycles.sample_clamp_indirect=2
    scene.render.resolution_x=w
    scene.render.resolution_y=h
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGBA' if options['transparent'] else 'RGB'
    scene.render.film_transparent=options['transparent']
    scene.world=bpy.data.worlds.new('Inspection')
    scene.world.use_nodes=True
    bg=scene.world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value=(.32,.39,.50,1)
    bg.inputs['Strength'].default_value=.58
    # Keep a dark inspection backdrop while retaining useful reflections.
    tree=scene.world.node_tree
    switch=tree.nodes.new('ShaderNodeMixRGB')
    switch.inputs[1].default_value=(.32,.39,.50,1)
    switch.inputs[2].default_value=(.037,.064,.104,1)
    rays=tree.nodes.new('ShaderNodeLightPath')
    tree.links.new(rays.outputs['Is Camera Ray'],switch.inputs[0])
    tree.links.new(switch.outputs[0],bg.inputs['Color'])
    lower = Vector([min(c[j] for c in corners) for j in range(3)])
    upper = Vector([max(c[j] for c in corners) for j in range(3)])
    center = (lower+upper)*.5
    radius = max((upper-lower).length/2,.00001)
    def axes(p):
        x,y,z=p
        # Coordinates are expressed as right, up, toward the viewer in glTF.
        return Vector((x,-z,y)) if options['up']=='y' else Vector((x,y,z))
    for pos, watts, color in [((-2.8,3.1,2.9),410,(1,.88,.75)),
                              ((3,1.2,2.4),260,(.75,.9,1)),((1,2.5,-2.6),550,(1,.93,.82))]:
        bpy.ops.object.light_add(type='AREA',location=center+axes(pos)*radius)
        ob=bpy.context.object
        ob.data.energy=watts*radius**2
        ob.data.shape='DISK'
        ob.data.size=2.7*radius
        ob.data.color=color
        ob.rotation_euler=(center-ob.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.object.camera_add()
    cam=bpy.context.object
    scene.camera=cam
    cam.data.type='ORTHO'
    cam.data.sensor_fit='HORIZONTAL'
    cam.data.clip_start=radius*.01
    cam.data.clip_end=radius*12
    for view,out in options['renders'].items():
        direction = axes({'hero':(.72,.38,1.5),'front':(0,0,1),'back':(0,0,-1),
                          'side':(1,0,0),'left':(-1,0,0),'top':(0,1,0)}[view]).normalized()
        up = axes((0,1,0)) if view!='top' else axes((0,0,-1))
        right = up.cross(direction).normalized()
        up = direction.cross(right).normalized()
        from mathutils import Matrix
        cam.rotation_euler=Matrix([right,up,direction]).transposed().to_euler()
        u,v = ([axis.dot(c-center) for c in corners] for axis in [right,up])
        cam.location=(center + direction*4*radius + right*(min(u)+max(u))/2 + up*(min(v)+max(v))/2)
        cam.data.ortho_scale=max(max(u)-min(u), (max(v)-min(v))*w/h)*1.13
        scene.render.filepath=out
        bpy.ops.render.render(write_still=True)


if __name__=='__main__':
    request,output = [Path(p) for p in sys.argv[sys.argv.index('--')+1:]]
    job = json.loads(request.read_text(encoding='utf-8'))
    scene,report,corners = imported(job['path'],job['fps'],job['frame'])
    if job.get('renders'):
        render(scene,job,corners)
    output.write_text(json.dumps(report),encoding='utf-8')
