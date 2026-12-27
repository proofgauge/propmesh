"""Isolated regressions for the shot optimizer. No external GLB required."""
import tempfile,json,unittest
from pathlib import Path
import numpy as np
from glb import File,Writer
from sweep import Sweep
from diet import optimize,faces_kept,cost_tags
from draw import Render
from profile_cut import profile

CAM=dict(width=320,height=180,near=.1,far=20,frames=[
    dict(eye=[0,1,0],target=[0,1,-5],hfov=52),
    dict(eye=[1,1,0],target=[1,1,-5],hfov=52)],
    sun=[1,.35,0],shadow=[0,1,-5,18])
X=np.float32([[-.41,-.35,0],[.41,-.35,0],[0,.51,0]])
F=np.array([[0,1,2]],'u4')


def fixture(path):
    w=Writer()
    d=w.doc
    for key in ('textures','images'):del d[key]
    d['materials']=[dict(name='Cloth'),dict(name='Distinct')]
    d['nodes']=[dict(name='Root',translation=[0.,1.,0.],children=[1,2,3,4,5])]
    d['scenes'][0]['nodes']=[0]
    for j,x in enumerate((0,1.5,8,-16,-1.6)):
        a={'POSITION':w.add(X,True),'NORMAL':w.add(np.float32([[0,0,1]]*3))}
        d['meshes'].append(dict(primitives=[dict(attributes=a,indices=w.add(F,index=True),material=int(j==4))]))
        d['nodes'].append(dict(mesh=j,name='Test '+str(j),translation=[x,2.1 if j==2 else 0,-5],scale=[-1 if j==1 else 1,1,1]))
    w.save(path)


class Tests(unittest.TestCase):
    def test_sweep(self):
        path=Sweep(CAM,(np.array([-25,-2,-20]),np.array([12,8,0])))
        self.assertEqual(path.classify(np.array([3.,1.,-5.]),np.eye(3)*.01)[0],'visible')
        self.assertEqual(path.classify(np.array([5.,2.,-5.]),np.eye(3)*.01)[0],'shadow')
        self.assertEqual(path.classify(np.array([-15.,1.,-5.]),np.eye(3)*.01)[0],'outside')
        self.assertEqual(path.classify(np.array([1.,1.,2.]),np.eye(3)*.01)[0],'outside')
        self.assertRaises(ValueError,Sweep,dict(CAM,sun=[0.,0.,0.]),(np.zeros(3),np.ones(3)))

    def test_back(self):
        eye=np.array([0,0,1])
        f=np.concatenate([F,F[:,::-1]])
        self.assertEqual(faces_kept(X,f,[(eye,eye,eye,'visible')]).tolist(),[True,False])
        self.assertTrue(faces_kept(X,f,[(eye,eye,-eye,'visible')]).all())

    def test_costs(self):
        self.assertNotIn('hair',cost_tags({'name':'Chair'},{},{}))
        self.assertIn('hair',cost_tags({},dict(name='Hair.01'),{}))
        self.assertIn('transparent',cost_tags({},{},dict(alphaMode='MASK')))
        self.assertIn('nap',cost_tags({},{},dict(extensions={'KHR_materials_sheen':{}})))

    def test_output(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            src,dst=root/'a.glb',root/'b.glb'
            fixture(src)
            data=src.read_bytes()
            self.assertRaises(ValueError,optimize,src,CAM,src)
            stats=optimize(src,CAM,dst,bake=True)
            self.assertEqual(data,src.read_bytes())
            self.assertEqual(stats['distinct_source_shapes'],2)
            self.assertEqual(stats['objects_after'],4)
            self.assertEqual(stats['meshes_after'],2)
            file=File(dst)
            self.assertTrue(all(w[1,3]==(3.1 if file.doc["nodes"][i]["name"]=="Test 2" else 1.) for i,m,w in file.objects))
            self.assertTrue(all(np.array_equal(X,file.data(p['attributes']['POSITION']))
                for m in file.doc['meshes'] for p in m['primitives']))
            a,b=Render(src,CAM),Render(dst,CAM)
            for f in range(2):
                original=a.frame(f).copy()
                b.load(dst.with_suffix('.shadow.npz'))
                self.assertTrue(np.array_equal(original,b.frame(f,reuse=True)))
            changed=Render(dst,dict(CAM,sun=[-.82,1,0]))
            self.assertRaises(ValueError,changed.load,dst.with_suffix('.shadow.npz'))
            profile(src,CAM,dst,[1],True)
            self.assertTrue(dst.with_suffix('.objects.csv').exists())
            c=optimize(src,dict(CAM,conservative=True),dst)
            self.assertEqual(c['tri_before'],c['tri_after'])


if __name__=='__main__':unittest.main()
