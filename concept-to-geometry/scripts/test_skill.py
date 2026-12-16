"""Offline self-test for the portable GLB profile. Run with Python, NumPy and Pillow."""
import json
import struct
import tempfile
import unittest
from pathlib import Path
import numpy as np
from audit_glb import audit,run
from build_reference_asset import artwork,build
from geometry import parse_glb
from studio import compare


def write_glb(path,g,b):
    doc=json.dumps(g,separators=(',',':')).encode()
    doc+=b' '*(-len(doc)%4)
    path.write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(doc)+len(b),len(doc),b'JSON')+
                     doc+struct.pack('<I4s',len(b),b'BIN\0')+b)


class GLB(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pic=artwork()
        cls.raw,cls.spec=build(.60,cls.pic)

    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory=Path(temp.name)
        self.model=self.directory/'desk_monitor.glb'
        self.model.write_bytes(self.raw)
        self.g,raw=parse_glb(self.raw)
        self.b=bytearray(raw)

    def rejected(self,fragment,spec=None):
        write_glb(self.model,self.g,self.b)
        report=audit(self.model,spec=spec)
        self.assertEqual(report['status'],'FAIL',report)
        self.assertIn(fragment,str(report['errors']))

    def offset(self,i):
        a=self.g['accessors'][i]
        return self.g['bufferViews'][a['bufferView']]['byteOffset']+a.get('byteOffset',0)

    def animation(self):
        length=self.g['buffers'][0]['byteLength']
        self.b=self.b[:length]+bytearray((-length)%4)
        def add(data,kind,count):
            self.g['bufferViews'].append(dict(buffer=0,byteLength=len(data)*4,byteOffset=len(self.b)))
            self.b.extend(struct.pack('<%df'%len(data),*data))
            self.g['accessors'].append(dict(bufferView=len(self.g['bufferViews'])-1,
                                          type=kind,componentType=5126,count=count))
            return len(self.g['accessors'])-1
        times=add([0,1],'SCALAR',2)
        moves=add([0,0,0,1,0,0],'VEC3',2)
        self.g['animations']=[dict(name='Slide',samplers=[dict(input=times,output=moves)],
                                   channels=[dict(sampler=0,target=dict(node=0,path='translation'))])]
        self.g['buffers'][0]['byteLength']=len(self.b)
        return times

    def test_monitor_and_screen(self):
        result=audit(self.model,spec=self.spec)
        self.assertEqual(result['status'],'PASS',result)
        self.assertEqual(result['reimport'],'NOT TESTED')
        self.assertEqual(result['visual'],'NOT TESTED')
        self.assertEqual(result['mesh_instances'],7)

    def test_scale_and_compare(self):
        path=self.directory/'larger.glb'
        enlarged,spec=build(1.2,self.pic)
        path.write_bytes(enlarged)
        self.assertEqual(audit(path,spec=spec)['status'],'PASS')
        self.assertEqual(compare(self.model,path,.001,10)['status'],'FAIL')
        self.assertEqual(compare(self.model,self.model,.001,10)['status'],'PASS')

    def test_inventory(self):
        path=self.directory/'test.json'
        path.write_text(json.dumps(self.spec))
        self.assertEqual(run(self.directory,path,expected_count=1)['status'],'PASS')
        self.assertEqual(run(self.directory,path,expected_count=2)['status'],'FAIL')
        (self.directory/'extra.glb').write_bytes(self.raw)
        self.assertEqual(run(self.directory,path)['status'],'FAIL')

    def test_truncated(self):
        self.model.write_bytes(self.raw[:-5])
        self.assertEqual(audit(self.model)['status'],'FAIL')

    def test_binary_nan(self):
        struct.pack_into('<f',self.b,self.offset(0),float('nan'))
        self.rejected('Nonfinite binary')

    def test_invalid_face(self):
        struct.pack_into('<H',self.b,self.offset(2),65534)
        self.rejected('invalid triangle index')

    def test_illegal_stride(self):
        self.g['bufferViews'][0]['byteStride']=8
        self.rejected('unaligned')

    def test_view_overrun(self):
        self.g['accessors'][0]['count']+=1
        self.rejected('out of range')

    def test_external_image(self):
        self.g['images'][0]['uri']='relative.jpg'
        self.rejected('embedded image')

    def test_orphan_scene(self):
        self.g['scenes'][0]['nodes']=[]
        self.rejected('no placed triangles')

    def test_cycle(self):
        self.g['nodes'][1]['children']=[0]
        self.rejected('child')

    def test_duplicate_child(self):
        self.g['nodes'][0]['children'].append(2)
        self.rejected('repeated parent')

    def test_instances(self):
        self.g['nodes'].append({'mesh':0,'translation':[1,0,0]})
        self.g['nodes'][0]['children'].append(len(self.g['nodes'])-1)
        write_glb(self.model,self.g,self.b)
        r=audit(self.model)
        self.assertGreater(r['placed_triangles'],r['unique_triangles'])

    def test_missing_material(self):
        self.g['materials'][0]['name']='renamed'
        self.rejected('One material named',self.spec)

    def test_missing_part(self):
        self.g['nodes'][1]['name']='renamed'
        self.rejected('One active node named base',self.spec)

    def test_ground_drift(self):
        self.g['nodes'][0]['translation']=[0,.02,0]
        self.rejected('Ground Y',self.spec)

    def test_budget(self):
        self.rejected('placed_triangles <=',{**self.spec,'max_placed_triangles':1})

    def test_mirrored_uv(self):
        a=self.g['meshes'][-1]['primitives'][0]['attributes']['TEXCOORD_0']
        struct.pack_into('<f',self.b,self.offset(a),1.)
        self.rejected('UV layout',self.spec)

    def test_screen_reversed(self):
        a=self.g['meshes'][-1]['primitives'][0]['indices']
        struct.pack_into('<HHH',self.b,self.offset(a),2,1,0)
        self.rejected('faces +Z',self.spec)

    def test_animation(self):
        self.animation()
        write_glb(self.model,self.g,self.b)
        report=audit(self.model,spec={'clips':[dict(name='Slide',duration_s=1)]})
        self.assertEqual(report['status'],'PASS',report)

    def test_missing_clip(self):
        self.rejected('Clip',{'clips':['Missing']})

    def test_broken_time_order(self):
        idx=self.animation()
        struct.pack_into('<ff',self.b,self.offset(idx),1.,.5)
        self.rejected('animation time')

    def test_skin_weights(self):
        # Append vertex sets to the display only.
        for key,code,raw in [('JOINTS_0',5121,bytes(16)),('WEIGHTS_0',5126,bytes(64))]:
            self.g['bufferViews'].append(dict(buffer=0,byteOffset=len(self.b),byteLength=len(raw)))
            self.b.extend(raw)
            self.g['accessors'].append(dict(bufferView=len(self.g['bufferViews'])-1,componentType=code,
                                           type='VEC4',count=4))
            self.g['meshes'][-1]['primitives'][0]['attributes'][key]=len(self.g['accessors'])-1
        self.g['buffers'][0]['byteLength']=len(self.b)
        self.g['nodes'][-1]['skin']=0
        self.g['skins']=[dict(joints=[1])]
        self.rejected('sum to 1')
        self.b[-64:]=np.array([[1,0,0,0]]*4,dtype='<f4').tobytes()
        write_glb(self.model,self.g,self.b)
        self.assertEqual(audit(self.model,spec={'require_skin':True})['status'],'PASS')


if __name__=='__main__':
    unittest.main(verbosity=2)
