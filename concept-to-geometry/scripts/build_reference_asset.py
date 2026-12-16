"""Build an editable-width monitor with a replaceable 16:9 display. Python + Pillow."""
import argparse
import io
import json
import math
import struct
from pathlib import Path
from PIL import Image, ImageDraw


def artwork():
    im = Image.new('RGB', (960, 540), '#0B2137')
    d = ImageDraw.Draw(im)
    for x in range(0,960,60):
        d.line((x,0,x,540), fill='#13344D',width=2)
    for y in range(0,540,60):
        d.line((0,y,960,y),fill='#13344D',width=2)
    d.rounded_rectangle((44,45,915,494),radius=28,fill='#122C43',outline='#285470',width=3)
    d.ellipse((86,89,121,124),fill='#FFA861')
    d.rounded_rectangle((146,96,320,117),radius=10,fill='#C4F8F3')
    for j in range(3):
        d.rounded_rectangle((772+j*40,96,794+j*40,117),radius=10,fill='#286584')
    for i,h in enumerate([56,91,79,145,111,182,165,206,173,245]):
        x = 88+i*80
        d.rounded_rectangle((x,433-h,x+48,433),radius=9,fill='#49D7CC' if i<9 else '#FF9756')
    return im


def panel(w,h,d,r,center,segments=10):
    """Rounded prism with separate cap and side normals. Dimensions along X, Y, Z."""
    ring = []
    for i,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        for j in range(segments+1):
            t = math.pi/2*(i+j/segments)
            u,v = math.cos(t),math.sin(t)
            ring.append(((w/2-r)*sx+r*u,(h/2-r)*sy+r*v,u,v))
    n = len(ring)
    xyz, norm, idx = [], [], []
    for z,s in [(-d/2,-1),(d/2,1)]:
        for x,y,u,v in ring:
            xyz.append([x,y,z])
            norm.append([u,v,0])
    for j in range(n):
        k=(j+1)%n
        idx.extend([j,k,n+k,j,n+k,n+j])
    for z,s in [(-d/2,-1),(d/2,1)]:
        root = len(xyz)
        xyz.append([0,0,z])
        norm.append([0,0,s])
        for j,(x,y,_,_) in enumerate(ring):
            xyz.append([x,y,z])
            norm.append([0,0,s])
            a,b=root+1+j,root+1+(j+1)%n
            idx.extend([root,a,b] if s==1 else [root,b,a])
    return xyz,norm,idx,center


def build(width, image):
    if not math.isfinite(width) or not .2 <= width <= 2:
        raise ValueError('width must be 0.20 to 2.00 m')
    scale = width/.60
    blob = bytearray()
    g = dict(asset={'version':'2.0','generator':'CGPF monitor'},scene=0,
             scenes=[{'nodes':[0]}],nodes=[{'name':'desk_monitor','children':[]}],
             meshes=[], accessors=[], bufferViews=[], materials=[])
    def view(data):
        blob.extend(b'\0' * (-len(blob)%4))
        g['bufferViews'].append(dict(buffer=0,byteOffset=len(blob),byteLength=len(data)))
        blob.extend(data)
        return len(g['bufferViews'])-1

    def array(rows, kind):
        indices = kind=='SCALAR'
        values = rows if indices else [x for row in rows for x in row]
        fmt = 'H' if indices else 'f'
        raw = struct.pack('<%s%s'%(len(values),fmt), *values)
        a = dict(bufferView=view(raw),componentType=5123 if indices else 5126,
                 count=len(rows),type=kind)
        if kind=='VEC3':
            a.update(min=list(map(min,zip(*rows))),max=list(map(max,zip(*rows))))
        g['accessors'].append(a)
        return len(g['accessors'])-1

    def mat(name, rgb, metal=0, rough=.38):
        g['materials'].append(dict(name=name,pbrMetallicRoughness=dict(
            baseColorFactor=[*rgb,1],metallicFactor=metal,roughnessFactor=rough)))
        return len(g['materials'])-1

    def part(name, mat_id, geometry, uv=None):
        xyz, normals, indices, pos = geometry
        attrs = dict(POSITION=array([[x*scale for x in v] for v in xyz],'VEC3'),
                     NORMAL=array(normals,'VEC3'))
        if uv is not None:
            attrs['TEXCOORD_0'] = array(uv,'VEC2')
        prim = dict(attributes=attrs,indices=array(indices,'SCALAR'),material=mat_id)
        g['nodes'][0]['children'].append(len(g['nodes']))
        g['nodes'].append(dict(name=name,mesh=len(g['meshes']),translation=[v*scale for v in pos]))
        g['meshes'].append(dict(name=name,primitives=[prim]))

    graphite = mat('housing_graphite',[.043,.061,.079],.37)
    metal = mat('stand_metal',[.32,.38,.43],.71,.27)
    trim = mat('polished_trim',[.54,.27,.11],.78,.24)
    dark = mat('bezel_black',[.009,.014,.023])
    # Rotate the plinth's rounded outline onto the ground plane.
    xyz,norm,faces,_ = panel(.34,.23,.018,.029,(0,0,0))
    flat = lambda rows: [(x,-z,y) for x,y,z in rows]
    part('base',metal,(flat(xyz),flat(norm),faces,[0,.009,0]))
    part('stand',metal,panel(.061,.286,.041,.009,[0,.155,-.055]))
    part('mount',graphite,panel(.119,.091,.039,.012,[0,.295,-.0345]))
    part('housing',graphite,panel(.6,.35,.033,.017,[0,.315,0]))
    part('lip',trim,panel(.596,.346,.003,.016,[0,.315,.017]))
    part('bezel',dark,panel(.592,.342,.003,.015,[0,.315,.019]))
    w,h=.28,.28*9/16
    surf = ([(-w,-h,0),(w,-h,0),(w,h,0),(-w,h,0)],[(0,0,1)]*4,
            [0,1,2,0,2,3],[0,.315,.02065])
    encoded = io.BytesIO()
    image.save(encoded,format='PNG')
    g['images']=[dict(bufferView=view(encoded.getvalue()),mimeType='image/png',name='screen_content')]
    g['textures']=[{'source':0}]
    screen = mat('screen_content',[1,1,1],rough=.55)
    g['materials'][screen]['pbrMetallicRoughness']['baseColorTexture']={'index':0}
    g['materials'][screen].update(emissiveTexture={'index':0},emissiveFactor=[.4]*3)
    part('screen',screen,surf,[(0,1),(1,1),(1,0),(0,0)])
    g['buffers']=[dict(byteLength=len(blob))]
    blob.extend(b'\0' * (-len(blob)%4))
    doc = json.dumps(g,separators=(',',':'),allow_nan=False).encode()
    doc += b' ' * (-len(doc)%4)
    header = struct.pack('<4sIII4s',b'glTF',2,28+len(doc)+len(blob),len(doc),b'JSON')
    raw = header + doc + struct.pack('<I4s',len(blob),b'BIN\0') + blob
    spec = dict(id='desk_monitor',asset_id='desk_monitor',file='desk_monitor.glb',
                dimensions_m_xyz=[round(x*scale,8) for x in [.60,.490,.23]],
                tolerance_m=.0002, ground_y_m=0, pivot='base center',
                parts=[n['name'] for n in g['nodes']],materials=[m['name'] for m in g['materials']],
                screen={'node':'screen','material':'screen_content','aspect':16/9},
                max_placed_triangles=2000, max_bytes=1000000, housing_width_m=width,
                units='m',up='+Y',front='+Z',screen_material='screen_content',
                bounds_m=[[-width/2,0,-.115*scale],[width/2,.49*scale,.115*scale]])
    return raw,spec


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    p.add_argument('--width',type=float,default=.6, help='Housing width in meters')
    p.add_argument('--image',type=Path,help='Local 16:9 artwork')
    a = p.parse_args()
    image = Image.open(a.image).convert('RGB') if a.image else artwork()
    if image.width*9 != image.height*16:
        p.error('Use a 16:9 image to avoid stretching')
    raw,spec = build(a.width,image)
    a.output.mkdir(parents=True,exist_ok=True)
    image.save(a.output/'screen_content.png')
    (a.output/spec['file']).write_bytes(raw)
    (a.output/'monitor_spec.json').write_text(json.dumps(spec,indent=2)+'\n',encoding='utf-8')
    print(a.output/spec['file'])


if __name__=='__main__':
    main()
