"""Local 3D production controls. Run doctor, review a GLB, or compare two exports."""
import argparse
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent


def write(path,data):
    path.write_text(json.dumps(data,indent=2,allow_nan=False)+'\n',encoding='utf-8')


def doctor():
    programs = {k:bool(os.environ.get('BLENDER') and Path(os.environ['BLENDER']).is_file())
                if k=='blender' and os.environ.get('BLENDER') else bool(shutil.which(k))
                for k in ['blender','godot','ffmpeg','ffprobe']}
    modules = {m:importlib.util.find_spec(m) is not None for m in ['numpy','PIL','trimesh','vtk']}
    print(json.dumps({'python':sys.version.split()[0], 'programs':programs,'modules':modules,
                      'scope':'Discovery only. Run a small export/import before promising results.'},indent=2))
    return 0


def compare(old,new,tolerance,allow_growth):
    from audit_glb import audit
    a,b = audit(old),audit(new)
    errors = a['errors']+b['errors']
    if errors:
        return dict(status='FAIL',errors=errors)
    from collections import Counter
    def loss(key):
        return list((Counter(a[key])-Counter(b[key])).elements())
    removed_nodes,removed_mats = loss('node_names'),loss('material_names')
    if removed_nodes:
        errors.append('Removed named nodes')
    if removed_mats:
        errors.append('Removed material names')
    before,after = ({c['name']:c['duration_s'] for c in r['clips']} for r in [a,b])
    lost = [k for k,v in before.items() if k not in after or abs(v-after[k])>.001]
    if lost:
        errors.append('Removed or retimed clips')
    if b['skins']<a['skins']:
        errors.append('Fewer skin bindings')
    delta = max(abs(x-y) for p,q in zip(a['bounds_m'],b['bounds_m']) for x,y in zip(p,q))
    growth = 100*(b['placed_triangles']/a['placed_triangles']-1)
    if delta>tolerance:
        errors.append('Rest bounds moved beyond tolerance')
    if growth>allow_growth+1e-8:
        errors.append('Triangle growth exceeds allowance')
    return {'status':'FAIL' if errors else 'PASS','errors':errors,'old_sha256':a['sha256'],
            'new_sha256':b['sha256'],'removed_nodes':removed_nodes,'removed_materials':removed_mats,
            'lost_or_retimed_clips':lost,'max_bounds_delta_m':delta,'triangle_growth_pct':growth,
            'bytes_delta':b['bytes']-a['bytes'],'visual':'NOT TESTED'}


def review(a):
    from audit_glb import run
    if not a.model.is_file() or a.model.suffix.lower()!='.glb':
        raise ValueError('Review one GLB. Use audit_glb.py for directories.')
    folder=a.output.resolve()
    folder.mkdir(exist_ok=False,parents=True)
    qa=run(a.model,a.spec,True,a.backend,1,a.strict)
    write(folder/'geometry.json',qa)
    result={'geometry':qa['status'],'godot':'NOT TESTED','motion':'NOT TESTED',
            'inspection_sheet':'NOT TESTED','visual':'NOT TESTED','errors':[]}
    try:
        if qa['status']!='PASS':
            raise ValueError('See geometry.json for details')
        if a.godot or a.motion:
            exe=shutil.which('godot')
            if not exe:
                raise FileNotFoundError('Godot required for requested native test')
            out=folder/'godot.json'
            cmd=[exe,'--headless','--script',str(HERE/'godot_probe.gd'),'--',str(a.model.resolve()),str(out)]
            if a.motion:
                cmd.append(str(a.motion.resolve()))
            task=subprocess.run(cmd,capture_output=True,timeout=240)
            if not out.exists():
                raise RuntimeError('Godot report missing. '+task.stderr.decode(errors='replace')[-600:])
            gd=json.loads(out.read_text(encoding='utf-8'))
            result['godot'],result['motion']=gd['status'],gd['motion']
            if task.returncode or gd['status']!='PASS' or (a.motion and gd['motion']!='PASS'):
                raise ValueError('See godot.json for details')
            if gd['placed_triangles']!=qa['files'][0]['placed_triangles']:
                result['godot']='FAIL'
                raise ValueError('Triangle count changed in Godot')
        if a.sheet:
            result['inspection_sheet']='FAIL'
            subprocess.run([sys.executable,str(HERE/'render_glb_preview.py'),str(a.model),
                            str(folder/'views.png'),'--view','sheet','--width',str(a.size),
                            '--height',str(a.size),'--frame',str(a.frame),'--samples',str(a.samples),
                            '--fps',str(a.fps)],check=True)
            result['inspection_sheet']='PASS'
    except Exception as e:
        result['errors'].append(str(e))
    result['status']='FAIL' if result['errors'] else 'PASS'
    result['scope']='Only requested automated checks. Inspect actual renders separately.'
    write(folder/'review.json',result)
    print(json.dumps(result,indent=2))
    return int(result['status']!='PASS')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='operation',required=True)
    sub.add_parser('doctor')
    r=sub.add_parser('review')
    r.add_argument('model',type=Path)
    r.add_argument('output',type=Path,help='Fresh evidence folder')
    r.add_argument('--spec',type=Path)
    r.add_argument('--backend',choices=['auto','blender','trimesh'],default='auto')
    r.add_argument('--strict',action='store_true')
    r.add_argument('--godot',action='store_true')
    r.add_argument('--motion',type=Path,help='Rigid motion contract. Implies --godot.')
    r.add_argument('--sheet',action='store_true')
    r.add_argument('--size',type=int,default=512)
    r.add_argument('--samples',type=int,default=12)
    r.add_argument('--frame',type=int,default=0)
    r.add_argument('--fps',type=int,default=60)
    d=sub.add_parser('compare')
    d.add_argument('old',type=Path)
    d.add_argument('new',type=Path)
    d.add_argument('--tolerance-m',type=float,default=.001)
    d.add_argument('--growth-pct',type=float,default=10)
    d.add_argument('--out',type=Path)
    a=p.parse_args()
    if a.operation=='doctor':
        return doctor()
    if a.operation=='review':
        return review(a)
    data=compare(a.old,a.new,a.tolerance_m,a.growth_pct)
    if a.out:
        if a.out.suffix.lower()!='.json' or a.out.resolve() in (a.old.resolve(),a.new.resolve()):
            p.error('Use an independent JSON output')
        a.out.parent.mkdir(parents=True,exist_ok=True)
        write(a.out,data)
    print(json.dumps(data,indent=2))
    return int(data['status']!='PASS')


if __name__=='__main__':
    raise SystemExit(main())
