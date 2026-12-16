"""Decode a movie and test requested delivery properties. Requires FFmpeg and FFprobe."""
import argparse
import hashlib
import json
import subprocess
from fractions import Fraction
from pathlib import Path


def probe(path, width, height, fps, frames=None, audio=False, motion=False):
    result = {'status':'FAIL','file':path.name,'errors':[],'sync':'NOT TESTED','visual':'NOT TESTED'}
    try:
        meta = json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams',
                          '-of','json',str(path.resolve())]))
        v = next(s for s in meta['streams'] if s['codec_type']=='video')
        sounds = [s for s in meta['streams'] if s['codec_type']=='audio']
        # Decode audio, when present, in the same process. Frame hashes refer to video only.
        cmd = ['ffmpeg','-v','error','-xerror','-i',str(path.resolve()),'-map','0:v:0',
               '-fps_mode','passthrough','-f','framehash','-hash','sha256','-']
        if sounds:
            cmd.extend(['-map','0:a','-f','null','-'])
        output = subprocess.check_output(cmd,text=True)
        rows = [line.split(',') for line in output.splitlines() if line and not line.startswith('#')]
        hashes = [row[-1].strip() for row in rows]
        measured = Fraction(v['avg_frame_rate'])
        pts = [int(row[2]) for row in rows]
        distinct = len(set(hashes))
        result.update(width=v['width'],height=v['height'],fps=str(measured),codec=v['codec_name'],
                      decoded_frames=len(rows),distinct_frames=distinct,audio_streams=len(sounds),
                      consecutive_repeats=sum(a==b for a,b in zip(hashes,hashes[1:])),
                      duration_s=float(v.get('duration',len(rows)/measured)),
                      decoded_sequence_sha256=hashlib.sha256(''.join(hashes).encode()).hexdigest())
        tests = [(len(rows)>0,'No decoded frames'),(width==v['width'] and height==v['height'],'Wrong raster'),
                 (Fraction(fps)==measured,'Wrong frame rate'),(not audio or sounds,'Missing audio'),
                 (frames is None or len(rows)==frames,'Wrong frame count'),
                 (not motion or distinct>1,'Frozen video'),
                 (all(b>a for a,b in zip(pts,pts[1:])),'Non-increasing decoded timestamps')]
        result['errors']=[error for ok,error in tests if not ok]
        if not result['errors']:
            result['status']='PASS'
    except Exception as e:
        result['errors'].append(f'{type(e).__name__} {e}')
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('path',type=Path)
    p.add_argument('--width',type=int,default=1920)
    p.add_argument('--height',type=int,default=1080)
    p.add_argument('--fps',default='60',help='Integer or fraction, for example 30000/1001')
    p.add_argument('--frames',type=int)
    p.add_argument('--require-audio',action='store_true')
    p.add_argument('--require-motion',action='store_true',help='Reject a single repeated decoded image')
    p.add_argument('--out',type=Path)
    a=p.parse_args()
    data=probe(a.path,a.width,a.height,a.fps,a.frames,a.require_audio,a.require_motion)
    text=json.dumps(data,indent=2)+'\n'
    if a.out:
        if a.out.suffix.lower()!='.json' or a.out.resolve()==a.path.resolve():
            p.error('Choose a separate JSON report')
        a.out.parent.mkdir(parents=True,exist_ok=True)
        a.out.write_text(text,encoding='utf-8')
    print(text)
    return int(data['status']!='PASS')


if __name__=='__main__':
    raise SystemExit(main())
