"""Bounded binary decoding and glTF 2 checks for a portable, embedded triangle profile.
Unsupported inputs raise explicit errors. This is not a full conformance validator.
"""
import base64
import json
import math
import struct
import numpy as np

DTYPES = {5120:'i1', 5121:'u1', 5122:'<i2', 5123:'<u2', 5125:'<u4', 5126:'<f4'}
SIZES = {'SCALAR':1, 'VEC2':2, 'VEC3':3, 'VEC4':4, 'MAT2':4, 'MAT3':9, 'MAT4':16}
UNSUPPORTED = {'KHR_draco_mesh_compression','EXT_meshopt_compression','KHR_meshopt_compression',
               'EXT_mesh_gpu_instancing','KHR_mesh_quantization','KHR_animation_pointer'}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def item(seq, index, label):
    require(type(index) is int and 0 <= index < len(seq),f'{label} index {index} out of range')
    return seq[index]


def finite_tree(x):
    if isinstance(x, float):
        require(math.isfinite(x),'Nonfinite JSON value')
    elif isinstance(x, dict):
        for v in x.values():
            finite_tree(v)
    elif isinstance(x, list):
        for v in x:
            finite_tree(v)


def parse_glb(raw):
    require(len(raw)>=20,'Truncated header')
    magic,version,size = struct.unpack_from('<4sII',raw)
    require((magic,version,size)==(b'glTF',2,len(raw)), 'Invalid magic, version or length')
    chunks = []
    offset = 12
    while offset < len(raw):
        require(offset+8<=len(raw),'Truncated chunk header')
        n,kind = struct.unpack_from('<I4s',raw,offset)
        offset += 8
        require(n%4==0 and offset+n<=len(raw),'Invalid chunk length/alignment')
        chunks.append((kind,memoryview(raw)[offset:offset+n]))
        offset += n
    keys = [k for k,_ in chunks]
    require(keys[:2]==[b'JSON',b'BIN\0'] and keys.count(b'JSON')==keys.count(b'BIN\0')==1,
            'Expected JSON then one embedded BIN chunk')
    g = json.loads(bytes(chunks[0][1]).decode('utf-8'))
    finite_tree(g)
    require(g.get('asset',{}).get('version')=='2.0','Expected glTF 2.0')
    unsupported = UNSUPPORTED.intersection(g.get('extensionsUsed',[]))
    require(not unsupported,f'Unsupported profile. Inspect an uncompressed, expanded copy first. {sorted(unsupported)}')
    return g, chunks[1][1]


class Decode:
    def __init__(self,g,b):
        self.g = g
        self.b = b
        self.access = g.get('accessors',[])
        self.views = g.get('bufferViews',[])
        self.data = []
        buffers = g.get('buffers',[])
        require(len(buffers)==1 and 'uri' not in buffers[0], 'Require one embedded buffer')
        size = buffers[0]['byteLength']
        require(type(size) is int and 0<size<=len(b)<=size+3, 'BIN length mismatch')
        for i,v in enumerate(self.views):
            start,length = v.get('byteOffset',0),v['byteLength']
            require(v['buffer']==0 and type(start) is type(length) is int
                    and start>=0 and length>0 and start+length<=size, f'bufferView {i} beyond buffer')
            if 'byteStride' in v:
                stride = v['byteStride']
                require(type(stride) is int and 4<=stride<=252 and not stride%4,
                        f'Invalid stride for bufferView {i}')
        budget = 0
        for i,a in enumerate(self.access):
            count,typ,ct = a['count'],a['type'],a['componentType']
            require(type(count) is int and count>0 and typ in SIZES and ct in DTYPES,
                    f'Invalid accessor {i} format')
            require(not typ.startswith('MAT') or ct==5126, 'Only FLOAT matrices are supported')
            dt,n = np.dtype(DTYPES[ct]),SIZES[typ]
            budget += count*n*dt.itemsize
            require(budget<=1024**3,'Decoded attributes exceed 1 GiB. Audit smaller batches.')
            if 'bufferView' in a:
                arr = self.read(a,count,dt,n,f'accessor {i}')
            else:
                require(a.get('byteOffset',0)==0, f'Offset without view in accessor {i}')
                arr = np.zeros((count,n),dt)
            if 'sparse' in a:
                sp = a['sparse']
                m = sp['count']
                idx = sp['indices']
                require(type(m) is int and 0<m<=count and idx['componentType'] in (5121,5123,5125),
                        f'Bad sparse metadata in accessor {i}')
                ids = self.read(idx,m,np.dtype(DTYPES[idx['componentType']]),1,'sparse indices')[:,0]
                require(ids[-1]<count and np.all(ids[1:]>ids[:-1]),'Invalid sparse index order or range')
                arr = arr.copy()
                arr[ids] = self.read(sp['values'],m,dt,n,'sparse values')
            require(np.isfinite(arr).all(), f'Nonfinite binary values in accessor {i}')
            for key,fn in [('min',np.min),('max',np.max)]:
                if key in a:
                    require(len(a[key])==n and np.allclose(fn(arr,axis=0),a[key],rtol=2e-5,atol=1e-7),
                            f'Incorrect {key} for accessor {i}')
            if a.get('normalized',False):
                require(ct in (5120,5121,5122,5123), 'Illegal normalized component type')
                arr = np.maximum(-1.,arr.astype(np.float32)/np.iinfo(dt).max)
            self.data.append(arr)

    def read(self,a,count,dt,n,label):
        v = item(self.views,a['bufferView'],label+'.bufferView')
        size,off = dt.itemsize,a.get('byteOffset',0)
        step = v.get('byteStride',size*n)
        start = v.get('byteOffset',0)+off
        require(type(off) is int and off>=0 and off%size==start%size==0 and step>=size*n
                and off+step*(count-1)+size*n<=v['byteLength'],f'{label} out of range or unaligned')
        return np.ndarray((count,n),dt,buffer=self.b,offset=start,strides=(step,size))

    def get(self,i,label,kind=None,types=None):
        a = item(self.access,i,label)
        require(kind is None or a['type']==kind,f'{label} requires {kind}')
        require(types is None or a['componentType'] in types,f'{label} component type is invalid')
        return self.data[i]

    def resources(self):
        for im in self.g.get('images',[]):
            if 'uri' in im:
                require(im['uri'].startswith('data:image/') and ';base64,' in im['uri'],
                        'Require embedded image. External path found.')
                payload = base64.b64decode(im['uri'].split(',',1)[1],validate=True)
                require(len(payload)>0,'Empty image')
            else:
                item(self.views,im['bufferView'],'image.bufferView')
                require('mimeType' in im,'Missing image MIME type')
        for tex in self.g.get('textures',[]):
            ext = tex.get('extensions',{})
            links = [tex] + [v for v in ext.values() if isinstance(v,dict)]
            sources = [v['source'] for v in links if 'source' in v]
            require(sources,'Missing image source')
            for src in sources:
                item(self.g.get('images',[]),src,'texture.source')
            if 'sampler' in tex:
                item(self.g.get('samplers',[]),tex['sampler'],'texture.sampler')


def transform(n):
    if 'matrix' in n:
        require(not {'translation','rotation','scale'}.intersection(n),'Conflicting matrix and TRS')
        m = np.array(n['matrix'],float).reshape(4,4).T
        require(np.allclose(m[3],[0,0,0,1]),'Invalid affine transform')
        return m
    x,y,z,w = n.get('rotation',[0,0,0,1])
    require(abs(x*x+y*y+z*z+w*w-1)<.002,'Rotation is not a unit quaternion')
    m = np.eye(4)
    m[:3,:3] = [[1-2*y*y-2*z*z,2*x*y-2*z*w,2*x*z+2*y*w],
                 [2*x*y+2*z*w,1-2*x*x-2*z*z,2*y*z-2*x*w],
                 [2*x*z-2*y*w,2*y*z+2*x*w,1-2*x*x-2*y*y]]
    m[:3,:3] *= np.array(n.get('scale',[1,1,1]),float).reshape(1,3)
    m[:3,3] = np.array(n.get('translation',[0,0,0]),float).reshape(3)
    return m


def hierarchy(g):
    nodes = g.get('nodes',[])
    parents = {}
    for i,n in enumerate(nodes):
        for ch in n.get('children',[]):
            item(nodes,ch,'node.children')
            require(ch not in parents,f'Node {ch} has repeated parent')
            parents[ch] = i
        if 'mesh' in n:
            item(g['meshes'],n['mesh'],'node.mesh')
        if 'skin' in n:
            item(g.get('skins',[]),n['skin'],'node.skin')
        if 'camera' in n:
            item(g.get('cameras',[]),n['camera'],'node.camera')
    transforms = {}
    def walk(roots):
        todo = [(i,np.eye(4)) for i in roots]
        while todo:
            i,t = todo.pop()
            require(i not in transforms,'Cycle or duplicate scene entry')
            n = item(nodes,i,'scene node')
            transforms[i] = t @ transform(n)
            require(np.isfinite(transforms[i]).all(),'Nonfinite node transform')
            todo.extend((c,transforms[i]) for c in n.get('children',[]))
    scenes = g.get('scenes',[])
    for s in scenes:
        for i in s.get('nodes',[]):
            item(nodes,i,'scene root')
            require(i not in parents,'Scene root is another node’s child')
    main = item(scenes,g.get('scene',0),'scene')
    walk(main.get('nodes',[]))
    active = transforms.copy()
    walk([i for i in range(len(nodes)) if i not in parents and i not in transforms])
    require(len(transforms)==len(nodes),'Cyclic node hierarchy')
    return active


def texture_slots(material):
    p = material.get('pbrMetallicRoughness',{})
    for obj,names in [(p,['baseColorTexture','metallicRoughnessTexture']),
                      (material,['normalTexture','occlusionTexture','emissiveTexture'])]:
        for name in names:
            if name in obj:
                yield obj[name]


def uv_set(tex):
    return 'TEXCOORD_'+str(tex.get('extensions',{}).get('KHR_texture_transform',{}).get(
        'texCoord',tex.get('texCoord',0)))


def geometry(g,dec,transforms,report):
    meshes,nodes,mats = g.get('meshes',[]),g['nodes'],g.get('materials',[])
    require(meshes,'No mesh geometry')
    for mat in mats:
        for tex in texture_slots(mat):
            item(g.get('textures',[]),tex['index'],'material.texture')
    primitives = []
    unique = placed = instances = degenerates = 0
    for i,mesh in enumerate(meshes):
        result = []
        require(mesh.get('primitives'),f'Mesh {i} has no primitives')
        for prim in mesh['primitives']:
            require(prim.get('mode',4)==4,'Profile requires TRIANGLES')
            attrs = prim['attributes']
            p = dec.get(attrs['POSITION'],'POSITION','VEC3',[5126])
            require('min' in dec.access[attrs['POSITION']] and 'max' in dec.access[attrs['POSITION']],
                    f'Missing bounds on mesh {i}')
            for key,idx in attrs.items():
                data = dec.get(idx,key)
                require(len(data)==len(p),f'{key} vertex count mismatch')
                if key.startswith('TEXCOORD_'):
                    dec.get(idx,key,'VEC2',[5121,5123,5126])
                if key=='NORMAL':
                    dec.get(idx,key,'VEC3',[5126])
                    require(np.allclose(np.linalg.norm(data,axis=1),1,atol=.005),f'Mesh {i} invalid normals')
            for target in prim.get('targets',[]):
                for key,idx in target.items():
                    require(len(dec.get(idx,key,'VEC3',[5126]))==len(p),'Morph target count mismatch')
            if 'indices' in prim:
                a = prim['indices']
                require(not dec.access[a].get('normalized'),'Indices cannot be normalized')
                idx = dec.get(a,'indices','SCALAR',[5121,5123,5125])[:,0]
            else:
                idx = np.arange(len(p))
            require(len(idx)>0 and len(idx)%3==0 and idx.max()<len(p), f'Mesh {i} invalid triangle index or count')
            idx = idx.reshape(-1,3)
            bad = 0
            for block in range(0,len(idx),65536):
                tri = p[idx[block:block+65536]].astype(float)
                area = np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
                bad += int(np.count_nonzero(~np.any(area,axis=1)))
            require(bad<len(idx),f'Mesh {i} has a fully degenerate primitive')
            degenerates += bad
            if 'material' in prim:
                mat = item(mats,prim['material'],'primitive.material')
                for tex in texture_slots(mat):
                    require(uv_set(tex) in attrs,f'Mesh {i} texture references missing {uv_set(tex)}')
            unique += len(idx)
            result.append((p,idx,prim))
        primitives.append(result)

    low = np.full(3,np.inf)
    high = -low
    groups = {}
    for i,t in transforms.items():
        n = nodes[i]
        groups.setdefault(n.get('name',''),[]).append(i)
        if 'mesh' not in n:
            continue
        require(np.linalg.matrix_rank(t[:3,:3])==3,'Collapsed mesh transform')
        instances += 1
        for p,idx,_ in primitives[n['mesh']]:
            placed += len(idx)
            xyz = p @ t[:3,:3].T + t[:3,3]
            require(np.isfinite(xyz).all(),'Nonfinite placed vertices')
            low = np.minimum(low,xyz.min(axis=0))
            high = np.maximum(high,xyz.max(axis=0))
    require(placed>0,'Default scene has no placed triangles')
    report.update(unique_triangles=unique,placed_triangles=placed,mesh_instances=instances,
                  degenerate_triangles=degenerates,bounds_m=[low.tolist(),high.tolist()],
                  dimensions_m_xyz=(high-low).tolist(),node_names=sorted(n for n in groups if n),
                  material_names=[x.get('name','') for x in mats])
    if degenerates:
        report['warnings'].append(f'{degenerates} zero-area triangles. Inspect before release.')
    if any(n.get('skin') is not None or 'weights' in n for n in nodes) or any(
            'targets' in prim for m in meshes for prim in m['primitives']):
        report['warnings'].append('Bounds use undeformed positions. Inspect evaluated skinned or morphed bounds separately.')
    return primitives,groups


def rig(g,dec):
    nodes = g.get('nodes',[])
    for skin in g.get('skins',[]):
        joints = skin['joints']
        require(joints and len(set(joints))==len(joints),'Missing or duplicated skin joints')
        for i in joints:
            item(nodes,i,'skin.joint')
        if 'skeleton' in skin:
            item(nodes,skin['skeleton'],'skin.skeleton')
        if 'inverseBindMatrices' in skin:
            matrices = dec.get(skin['inverseBindMatrices'],'inverse bind matrices','MAT4',[5126])
            require(len(matrices)>=len(joints),'Missing inverse bind matrices')
    for n in nodes:
        if 'skin' not in n:
            continue
        joint_count = len(g['skins'][n['skin']]['joints'])
        for prim in g['meshes'][n['mesh']]['primitives']:
            attrs = prim['attributes']
            js = {k[7:] for k in attrs if k.startswith('JOINTS_')}
            ws = {k[8:] for k in attrs if k.startswith('WEIGHTS_')}
            require('0' in js and js==ws,'Unpaired skin joints and weights')
            total = 0
            for suffix in js:
                j = dec.get(attrs['JOINTS_'+suffix],'joints','VEC4',[5121,5123])
                w = dec.get(attrs['WEIGHTS_'+suffix],'weights','VEC4',[5121,5123,5126])
                require(j.dtype.kind=='u' and j.max()<joint_count and w.min()>=0 and w.max()<=1,
                        'Invalid skin joint or weight')
                total = total + w.astype(float).sum(axis=1)
            require(np.allclose(total,1,atol=.002),'Skin weights must sum to 1 per vertex')


def clips(g,dec):
    result = []
    for anim in g.get('animations',[]):
        tracks = set()
        start, end = math.inf, 0
        require(anim.get('channels'),'Animation has no channels')
        for channel in anim['channels']:
            sampler = item(anim['samplers'],channel['sampler'],'animation.sampler')
            target = channel['target']
            node = item(g['nodes'],target['node'],'animation.target')
            path = target['path']
            key = (target['node'],path)
            require(key not in tracks and 'matrix' not in node, 'Duplicate channel or matrix target')
            tracks.add(key)
            kind = {'rotation':'VEC4','translation':'VEC3','scale':'VEC3','weights':'SCALAR'}[path]
            time = dec.get(sampler['input'],'animation input','SCALAR',[5126])[:,0]
            require(time[0]>=0 and np.all(np.diff(time)>0),'Non-increasing or negative animation time')
            start,end = min(start,float(time[0])),max(end,float(time[-1]))
            values = dec.get(sampler['output'],'animation output',kind,[5126])
            interpolation = sampler.get('interpolation','LINEAR')
            require(interpolation in ('STEP','LINEAR','CUBICSPLINE'),'Unsupported interpolation')
            cubic = interpolation=='CUBICSPLINE'
            n = 1 if path!='weights' else len(g['meshes'][node['mesh']]['primitives'][0]['targets'])
            require(len(values)==len(time)*n*(3 if cubic else 1),'Wrong keyframe count')
            if path=='rotation':
                keys = values[1::3] if cubic else values
                require(np.allclose(np.linalg.norm(keys,axis=1),1,atol=.002),'Non-unit animation quaternion')
        result.append(dict(name=anim.get('name',''),channels=len(tracks),start_s=start,end_s=end,
                           duration_s=end-start))
    return result


def contract(g,dec,spec,report,primitives,groups,world):
    checks = []
    def test(ok,label):
        if not ok:
            report['errors'].append(label)
        checks.append({'check':label,'status':'PASS' if ok else 'FAIL'})

    tol = spec.get('tolerance_m',.001)
    require(type(tol) in (int,float) and tol>=0 and math.isfinite(tol),'Invalid tolerance_m')
    for name in spec.get('parts',[]):
        test(len(groups.get(name,[]))==1,f'One active node named {name}')
    for mat in spec.get('materials',[]):
        test(report['material_names'].count(mat)==1,f'One material named {mat}')
    for key in ('placed_triangles','unique_triangles','bytes','materials','degenerate_triangles'):
        if 'max_'+key in spec:
            limit = spec['max_'+key]
            test(report[key]<=limit,f'{key} <= {limit}')
    if 'dimensions_m_xyz' in spec:
        nominal = np.array(spec['dimensions_m_xyz'],float)
        require(nominal.shape==(3,) and np.all(nominal>0),'Invalid dimensions_m_xyz')
        test(np.allclose(report['dimensions_m_xyz'],nominal,atol=tol,rtol=0),
             f'Dimensions {nominal.tolist()} m within {tol} m')
    if 'ground_y_m' in spec:
        test(abs(report['bounds_m'][0][1]-spec['ground_y_m'])<=tol,
             f"Ground Y = {spec['ground_y_m']} m within {tol} m")
    for name,expected in spec.get('origins_m',{}).items():
        ids = groups.get(name,[])
        test(len(ids)==1 and len(expected)==3 and np.allclose(world[ids[0]][:3,3],expected,atol=tol,rtol=0),
             f'Pivot {name} at {expected} m')
    for clip in spec.get('clips',[]):
        if isinstance(clip,str):
            clip = {'name':clip}
        match = [c for c in report['clips'] if c['name']==clip['name']]
        test(len(match)==1 and ('duration_s' not in clip or
             abs(match[0]['duration_s']-clip['duration_s'])<.001),f'Clip {clip}')
    if spec.get('require_skin'):
        test(any('skin' in g['nodes'][i] for i in world),'Active skin binding')
    if 'screen' in spec:
        sc = spec['screen']
        ids = groups.get(sc['node'],[])
        require(len(ids)==1,'Expected one screen node')
        i = ids[0]
        node = g['nodes'][i]
        prims = primitives[node['mesh']]
        require(len(prims)==1,'Screen profile expects one UV-mapped display primitive')
        p,idx,prim = prims[0]
        mat = item(g.get('materials',[]),prim.get('material'),'screen material')
        test(mat.get('name')==sc['material'],'Screen material binding')
        tex = mat['pbrMetallicRoughness']['baseColorTexture']
        uv = dec.get(prim['attributes'][uv_set(tex)],'UV','VEC2')
        t = world[i]
        xyz = p @ t[:3,:3].T + t[:3,3]
        tri = xyz[idx]
        normals = np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        test(np.all(normals[:,2]>0),'Display faces +Z')
        span = np.ptp(xyz,axis=0)
        test(span[1]>0 and abs(span[0]/span[1]-sc.get('aspect',16/9))<.002,
             'Screen aspect in frontal projection')
        expected = (xyz[:,:2]-xyz[:,:2].min(axis=0))/np.maximum(span[:2],1e-15)
        expected[:,1] = 1-expected[:,1]
        test(np.allclose(expected,uv,atol=.001),'Unmirrored full-frame UV layout')
    require(checks,'Empty audit contract. Add at least one measurable criterion.')
    report['checks'] = checks


def inspect_glb(raw,report,spec=None):
    g,b = parse_glb(raw)
    for key in ('meshes','nodes','materials','images','skins','animations','cameras'):
        report[key] = len(g.get(key,[]))
    report['extensions_used'] = g.get('extensionsUsed',[])
    dec = Decode(g,b)
    dec.resources()
    world = hierarchy(g)
    primitives,groups = geometry(g,dec,world,report)
    rig(g,dec)
    report['clips'] = clips(g,dec)
    report['structure'] = 'PASS'
    if spec is not None:
        report['contract'] = 'FAIL'
        contract(g,dec,spec,report,primitives,groups,world)
        if not report['errors']:
            report['contract'] = 'PASS'
