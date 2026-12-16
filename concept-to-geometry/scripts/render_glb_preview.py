#!/usr/bin/env python3
"""Render a GLB after import. Use --view sheet for hero, front, side and rear views."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from host import blender


def sheet(outputs,path,w,h):
    from PIL import Image,ImageDraw,ImageFont
    base = Image.new('RGB',(w*2+36,h*2+116),'#102134')
    draw = ImageDraw.Draw(base)
    try:
        font=ImageFont.truetype('DejaVuSans.ttf',18)
    except OSError:
        font=ImageFont.load_default()
    for i,(name,file) in enumerate(outputs.items()):
        x,y = 12+(i%2)*(w+12),12+(i//2)*(h+52)
        im = Image.open(file).convert('RGB')
        if im.size!=(w,h):
            raise ValueError('Wrong inspection render dimensions')
        base.paste(im,(x,y))
        draw.text((x+8,y+h+8),name.upper(),fill='#BBF4E7',font=font)
    base.save(path)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('glb',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--view',choices=['hero','front','side','back','left','top','sheet'],default='hero')
    p.add_argument('--width',type=int,default=960,help='Single view width')
    p.add_argument('--height',type=int,default=720,help='Single view height')
    p.add_argument('--up',choices=['y','z'],default='y')
    p.add_argument('--backend',choices=['auto','blender','vtk'],default='auto')
    p.add_argument('--frame',type=int,default=0)
    p.add_argument('--fps',type=int,default=60)
    p.add_argument('--samples',type=int,default=16)
    p.add_argument('--threads',type=int,default=4)
    p.add_argument('--transparent',action='store_true')
    a=p.parse_args()
    if not a.glb.is_file() or a.output.suffix.lower()!='.png' or min(a.width,a.height)<64:
        p.error('Require input file, output PNG, and dimensions >=64')
    if min(a.samples,a.threads,a.fps)<1 or (a.view=='sheet' and a.transparent):
        p.error('Positive samples, threads and fps required. Sheet background is opaque.')
    # Preflight path references before opening an embedded GLB with a native importer.
    from audit_glb import audit
    result = audit(a.glb)
    if result['status']!='PASS':
        p.error('GLB preflight failed. '+' '.join(result['errors']))
    use_blender = a.backend=='blender' or (a.backend=='auto' and (os.environ.get('BLENDER') or shutil.which('blender')))
    views = ['hero','front','side','back'] if a.view=='sheet' else [a.view]
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        outputs={v:str(Path(tmp)/(v+'.png')) for v in views}
        if use_blender:
            blender(a.glb,a.frame,a.fps,renders=outputs,width=a.width,height=a.height,up=a.up,
                    samples=a.samples,threads=a.threads,transparent=a.transparent)
        else:
            if a.frame or a.transparent or a.view in ('left','top'):
                p.error('Selected options require Blender')
            for v,out in outputs.items():
                subprocess.run([sys.executable,str(Path(__file__).with_name('vtk_preview.py')),
                                str(a.glb),out,'--width',str(a.width),'--height',str(a.height),
                                '--up',a.up,'--view',v],check=True,timeout=300)
        for file in outputs.values():
            if not Path(file).read_bytes().startswith(b'\x89PNG\r\n\x1a\n'):
                raise RuntimeError('PNG output missing')
        if len(views)>1:
            sheet(outputs,a.output,a.width,a.height)
        else:
            shutil.copyfile(outputs[views[0]],a.output)
    print('Blender' if use_blender else 'VTK',a.output)


if __name__=='__main__':
    main()
