"""Quick numerical tests, independent of the path tracer."""
from pathlib import Path
import tempfile
import unittest
import numpy as np

import fusion as f
import passes
import steady


def plane(h=12,w=26):
    return dict(z=np.ones((h,w),'f'),flow=np.zeros((h,w,4),'f'),
                rgb=np.full((h,w,3),.12,'f'),albedo=np.full((h,w,3),.6,'f'),
                normal=np.tile(np.float32([0,0,1]),(h,w,1)),index=np.ones((h,w),'u2'))


class TestTransport(unittest.TestCase):
    def test_flow_and_occlusion(self):
        a,b=plane(),plane()
        a['flow'][:,:,0]=2
        a['flow'][:,:,1]=1
        b['flow'][:,:,2]=2
        b['flow'][:,:,3]=1
        dst,valid=f.route(a,b,-1)
        self.assertEqual(int(valid.sum()),24*11)
        self.assertEqual(dst[1,1],3)
        b['index'][0,3]=2
        self.assertFalse(f.route(a,b,-1)[1][1,1])
        self.assertFalse(f.route(b,a,1)[1][0,3])

    def test_gates(self):
        for k,bad in [('flow',5),('z',.2),('albedo',1.0),('normal',0)]:
            a,b=plane(),plane()
            b[k].fill(bad)
            self.assertFalse(f.route(a,b,1)[1].any(),k)
        a,b=plane(),plane()
        a['receiver']=a['index']>0
        b['receiver']=~a['receiver']
        self.assertFalse(f.route(a,b,-1)[1].any())

    def test_material_survives(self):
        a=plane()
        a['albedo'][:,::2]=(.4,.03,.1)
        a['rgb']=.2*a['albedo']
        g=f.prepare(a,None,[],7)
        got,_=f.resolve(1,{0:g,1:g,2:g})
        np.testing.assert_allclose(got,a['rgb'],atol=2.e-6)

    def test_nonrecursive(self):
        jobs={i:f.prepare(plane(),None,[],5) for i in range(5)}
        got=f.resolve(2,jobs)[0]
        f.resolve(1,jobs)
        again=f.resolve(2,jobs)[0]
        np.testing.assert_array_equal(got,again)

    def test_sky(self):
        a=plane()
        a['albedo'][:]=0
        a['rgb'][:,::2]=.5
        g=f.prepare(a,None,[],6)
        result,_=f.resolve(0,{0:g})
        np.testing.assert_array_equal(result,g['rgb'])

    def test_silhouette_inside_unchanged(self):
        a=plane()
        a['rgb'][:,:13]=.9
        a['receiver']=a['index']==0
        a['z'][:,:13]=.4
        result=f.silhouettes(a['rgb'],a)
        np.testing.assert_array_equal(result[:,:12],a['rgb'][:,:12])
        np.testing.assert_array_equal(result[:,14:],a['rgb'][:,14:])
        self.assertTrue((result[:,12:14]!=a['rgb'][:,12:14]).all())

    def test_sparse_support(self):
        a,r=plane(),plane()
        def support():
            return f.paired_support(a,r,a['index']>0,7)
        np.testing.assert_allclose(support(),.21)
        a['rgb'][:]=.85
        np.testing.assert_allclose(support(),1.,atol=1e-5)

    def test_projection_identity(self):
        import projection
        a=plane(33,31)
        a['albedo'][:,::2]=(.4,.12,.07)
        a['rgb']=a['albedo']*.2
        mat=np.eye(4)
        mat[3,3]=0
        mat[3,2]=-1
        mat[2,3]=-1
        camera=dict(world=np.eye(4).tolist(),p=mat.tolist())
        plate=dict(a,meta=dict(anchor=1,frames={'1':camera}))
        data=projection.prepare(a,1,plate,5)
        np.testing.assert_allclose(data['factor']*data['light'],a['rgb'],atol=1e-5)
        self.assertTrue(np.isfinite(data['light']).all())

    def test_response(self):
        x=f.display(np.float32([-.05,0,.0031308,.5,1.,2.]))
        self.assertEqual(list(x),[0,0,10,188,255,255])

    def test_cache(self):
        with tempfile.TemporaryDirectory() as td:
            dest=Path(td)/'frame.npz'
            a=plane()
            passes.pack(dest,a)
            b=passes.load(dest)
            for k in a:
                np.testing.assert_allclose(b[k],a[k],atol=.0005)
            self.assertFalse(dest.with_suffix('.partial').exists())

    def test_incomplete_header(self):
        with tempfile.TemporaryDirectory() as td:
            dest=Path(td)/'bad.exr'
            dest.write_bytes(bytes(16))
            self.assertRaises(ValueError,passes.read,dest)

    def test_span(self):
        p=steady.arguments(['scene.blend','--frames','3-7','--out','out'])
        self.assertEqual((p.first,p.last),(3,7))


if __name__=='__main__':
    unittest.main()
