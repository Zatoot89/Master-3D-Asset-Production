#!/usr/bin/env python3
"""Audit embedded GLBs against an optional asset inventory. Python 3.10+ and NumPy."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from geometry import finite_tree, inspect_glb, parse_glb, require
from host import reimport as reopen


def audit(path,reimport=False,spec=None,backend='auto'):
    path = Path(path)
    result = {'file':str(path),'status':'FAIL','structure':'FAIL','contract':'NOT TESTED',
              'reimport':'NOT TESTED','visual':'NOT TESTED','errors':[],'warnings':[]}
    try:
        raw = path.read_bytes()
        result.update(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
        inspect_glb(raw,result,spec)
        if reimport:
            result['reimport'] = 'FAIL'
            try:
                host,details = reopen(path,backend)
            except (FileNotFoundError,ImportError) as exc:
                result['reimport'] = 'NOT TESTED'
                raise ValueError(f'Required re-import unavailable. {exc}') from exc
            result.update(host=host,imported=details)
            require(details['placed_triangles']==result['placed_triangles'],'Placed triangle count changed on import')
            require(details['mesh_instances']>0,'No mesh instances on re-import')
            # Morph, skin and animated positions require evaluated pose comparisons.
            dynamic = result['animations'] or result['skins'] or any('undeformed' in w for w in result['warnings'])
            if not dynamic:
                require(np.allclose(details['bounds_m'],result['bounds_m'],rtol=1e-5,atol=1e-5),
                        'Static world bounds changed on import')
            if host=='Blender' and result['animations']:
                require(details['actions'],'Animation exported but no Blender actions recovered')
            result['reimport'] = 'PASS'
        if not result['errors']:
            result['status']='PASS'
    except Exception as exc:
        result['errors'].append(f'{type(exc).__name__} {exc}')
    return result


def inventory(data):
    finite_tree(data)
    assets = data.get('assets',[data])
    require(isinstance(assets,list) and assets,'Expected at least one asset in the spec')
    result,ids = {},set()
    for spec in assets:
        name,code = spec['file'],spec['id']
        require(isinstance(name,str) and name.endswith('.glb') and '\\' not in name and
                not name.startswith('/') and all(s not in ('','.','..') for s in name.split('/')),
                'Use relative POSIX paths ending in .glb')
        require(code and code not in ids and name not in result,'Duplicate or missing asset ID or path')
        result[name] = spec
        ids.add(code)
    return result


def run(path,spec=None,reimport=False,backend='auto',expected_count=None,strict=False):
    path=Path(path)
    errors,results = [],[]
    root = path if path.is_dir() else path.parent
    paths = (sorted(p for p in root.rglob('*') if p.is_file() and p.suffix.lower()=='.glb')
             if path.is_dir() else [path] if path.is_file() else [])
    matches = {p.relative_to(root).as_posix():p for p in paths}
    specs = {}
    if not paths:
        errors.append('No GLB files found')
    if expected_count is not None and len(paths)!=expected_count:
        errors.append(f'Expected {expected_count} GLBs, found {len(paths)}')
    if spec is not None:
        try:
            specs = inventory(json.loads(Path(spec).read_text(encoding='utf-8')))
            if path.is_file():
                require(len(specs)==1 and Path(next(iter(specs))).name==path.name,
                        'For a single GLB pass a matching single-asset contract')
                specs = {path.name:next(iter(specs.values()))}
            missing = sorted(set(specs)-set(matches))
            extra = sorted(set(matches)-set(specs))
            if missing:
                errors.append('Missing inventory paths '+str(missing))
            if extra:
                errors.append('Unexpected inventory paths '+str(extra))
        except Exception as exc:
            errors.append('Invalid spec. '+str(exc))
    for name,p in matches.items():
        result = audit(p,reimport,specs.get(name),backend)
        result['file'] = name
        if name in specs:
            result['id'] = specs[name]['id']
        if strict and result['warnings']:
            result['errors'].append('Strict mode rejects warnings')
            result['status']='FAIL'
        results.append(result)
    passed = sum(r['status']=='PASS' for r in results)
    return {'scope':'Embedded glTF 2 triangle profile. No full conformance, deformation or visual certification.',
            'total':len(results),'passed':passed,
            'status':'PASS' if not errors and passed==len(results) else 'FAIL',
            'errors':errors,'files':results}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('path',type=Path)
    p.add_argument('--require-reimport',action='store_true')
    p.add_argument('--backend',choices=['auto','blender','trimesh'],default='auto')
    p.add_argument('--expected-count',type=int)
    p.add_argument('--strict',action='store_true',help='Fail if any warning is present')
    p.add_argument('--spec',type=Path)
    p.add_argument('--out',type=Path)
    a = p.parse_args()
    if a.out and (a.out.suffix.lower()!='.json' or a.out.resolve() in
                  {p.resolve() for p in [a.path,a.spec] if p is not None}):
        p.error('Choose an independent .json output')
    report = run(a.path,a.spec,a.require_reimport,a.backend,a.expected_count,a.strict)
    if a.out:
        a.out.parent.mkdir(parents=True,exist_ok=True)
        a.out.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({**{k:v for k,v in report.items() if k!='files'},
        'issues':[{k:r[k] for k in ('file','warnings','errors')} for r in report['files']
                  if r['warnings'] or r['errors']]},indent=2))
    return int(report['status']!='PASS')


if __name__=='__main__':
    raise SystemExit(main())
