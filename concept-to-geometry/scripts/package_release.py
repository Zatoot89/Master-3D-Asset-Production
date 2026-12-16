"""Archive an explicitly listed set of project files, restore and re-import every GLB."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import zipfile
from audit_glb import inventory,run


def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as source:
        for chunk in iter(lambda:source.read(1024*1024),b''):
            h.update(chunk)
    return h.hexdigest()


def build(root,out):
    root,out=root.resolve(),out.resolve()
    if out.exists() or out.is_relative_to(root) or out.suffix.lower()!='.zip':
        raise ValueError('Choose a new ZIP outside the release tree')
    manifest=root/'manifest.json'
    data=json.loads(manifest.read_text(encoding='utf-8'))
    specs=inventory(data)
    files=['manifest.json',*specs,*data.get('include',[])]
    if len(set(n.casefold() for n in files))!=len(files):
        raise ValueError('Duplicate or case-colliding path')
    hashes={}
    for n in sorted(files):
        path=root/n
        if (not n or '\\' in n or ':' in n or any(x.startswith('.') or not x for x in n.split('/'))
            or n.casefold() in ('checksums.json','geometry.json') or path.resolve()!=path
            or not path.is_file() or path.suffix.lower() in ('.pyc','.pem','.key','.blend1')):
            raise ValueError('Unsafe, reserved or missing release path '+n)
        hashes[n]=digest(path)
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as folder:
        temp=Path(folder)/'stage.zip'
        restore=Path(folder)/'restore'
        with zipfile.ZipFile(temp,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
            for n in sorted(hashes):
                z.write(root/n,root.name+'/'+n)
            z.writestr(root.name+'/checksums.json',json.dumps(hashes,indent=2)+'\n')
        with zipfile.ZipFile(temp) as z:
            if z.testzip():
                raise ValueError('CRC failure')
            z.extractall(restore)
        restored=restore/root.name
        if any(digest(restored/n)!=h for n,h in hashes.items()):
            raise ValueError('Restored bytes differ from input')
        report=run(restored,restored/'manifest.json',reimport=True,expected_count=len(specs))
        if report['status']!='PASS':
            raise ValueError('Restored audit failed '+str(report['errors'])+
                             str([r['errors'] for r in report['files'] if r['errors']]))
        with zipfile.ZipFile(temp,'a',compression=zipfile.ZIP_DEFLATED) as z:
            z.writestr(root.name+'/geometry.json',json.dumps(report,indent=2)+'\n')
        with zipfile.ZipFile(temp) as z:
            if z.testzip() or len(z.namelist())!=len(hashes)+2:
                raise ValueError('Final archive integrity failure')
        with out.open('xb') as dst,temp.open('rb') as src:
            shutil.copyfileobj(src,dst)
    return {'status':'PASS','models':report['passed'],'source_files':len(hashes),
            'sha256':digest(out),'scope':'Archive checksums, restore and mesh re-import'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    print(json.dumps(build(a.root,a.output),indent=2))
