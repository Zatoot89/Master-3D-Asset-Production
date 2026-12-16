"""Isolate each native import in a new process and require fresh evidence."""
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path


def blender(path,frame=0,fps=60,**options):
    program = os.environ.get('BLENDER') or shutil.which('blender')
    if not program:
        raise FileNotFoundError('Set BLENDER or put blender on PATH')
    with tempfile.TemporaryDirectory() as folder:
        request,result = Path(folder)/'job.json',Path(folder)/'result.json'
        request.write_text(json.dumps(dict(path=str(path.resolve()),frame=frame,fps=fps,**options)),
                           encoding='utf-8')
        cmd = [program,'-b','-t',str(options.get('threads',4)),'--factory-startup',
               '--disable-autoexec','--python-exit-code','1','-P',
               str(Path(__file__).with_name('blender_host.py').resolve()),'--',str(request),str(result)]
        process = subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=3600)
        if process.returncode or not result.is_file():
            raise RuntimeError('Blender failure\n'+process.stdout.decode(errors='replace')[-1100:])
        return json.loads(result.read_text(encoding='utf-8'))


def reimport(path,method):
    if method=='blender' or (method=='auto' and (os.environ.get('BLENDER') or shutil.which('blender'))):
        return 'Blender',blender(path)
    import numpy as np
    import trimesh
    scene = trimesh.load(path,force='scene',process=False)
    if scene.bounds is None or not np.isfinite(scene.bounds).all():
        raise ValueError('Nonfinite or missing bounds on re-import')
    placed = 0
    for node in scene.graph.nodes_geometry:
        T,name = scene.graph[node]
        mesh = scene.geometry[name]
        if not isinstance(mesh,trimesh.Trimesh) or not len(mesh.faces) or not (
                np.isfinite(T).all() and np.isfinite(mesh.vertices).all()
                and mesh.faces.min()>=0 and mesh.faces.max()<len(mesh.vertices)):
            raise ValueError('Invalid triangle mesh on re-import')
        placed += len(mesh.faces)
    return 'trimesh',{'version':trimesh.__version__,'mesh_instances':len(scene.graph.nodes_geometry),
                       'placed_triangles':placed,'bounds_m':scene.bounds.tolist()}
