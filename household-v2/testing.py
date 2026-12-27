"""Material orientation, finish, deformation and format regression checks."""
import unittest
from check import *
from shapes import WOOD,END,Shape
from tempfile import TemporaryDirectory

class Assembly(unittest.TestCase):
    def test_endgrain(self):
        for axis in range(3):
            s=Shape(20)
            d=[21,24,19];d[axis]=300
            s.box([0,0,0],d,[.2,.1,.05])
            self.assertEqual(len(s.groups[END]),2)
            self.assertEqual(len(s.groups[WOOD]),4)
            for v,_ in s.groups[WOOD]:
                self.assertGreater(abs(np.corrcoef(v[:,axis],v[:,6])[0,1]),.99)
            for v,_ in s.groups[END]:
                self.assertGreaterEqual(v[:,6:8].min(),0.)
                self.assertLessEqual(v[:,6:8].max(),1.)
    def test_shaft(self):
        for axis in range(3):
            s=Shape(33)
            pts=np.zeros((3,3));pts[:,axis]=[0,100,201]
            s.cord(pts,9,[.4,.3,.12])
            self.assertEqual(len(s.groups[END]),2)
            for v,_ in s.groups[WOOD]:
                self.assertGreater(abs(np.corrcoef(v[:,axis],v[:,6])[0,1]),.999)
    def test_patina(self):
        with TemporaryDirectory() as folder:
            for i in [17,30,38,39]:
                f=Path(folder)/'demo.glb'
                generate(i,.63,17,False,1.,f)
                original=f.read_bytes()
                self.assertEqual(original,(root/'near'/('%02d.glb'%i)).read_bytes())
                generate(i,.63,17,False,1.,f,True)
                self.assertNotEqual(original,f.read_bytes())
                verify(f,CAT[i-1],False)
    def test_variants(self):
        with TemporaryDirectory() as folder:
            for i in (4,5,8,11,12,13,14,19,21,32):
                for far in (True,False):
                    mm=[]
                    for j,wear in enumerate((.63,.19,.84,.46,.96)):
                        f=Path(folder)/'shape.glb'
                        generate(i,wear,j+17,far,1.,f)
                        mm.append(tuple(verify(f,CAT[i-1],far,1.,wear,j+17)['mm']))
                    self.assertEqual(len(set(mm)),5)
    def test_reproducible(self):
        with TemporaryDirectory() as folder:
            for i in range(1,101):
                for far in [True,False]:
                    f=Path(folder)/'model.glb'
                    generate(i,.63,17,far,1.,f)
                    self.assertEqual(f.read_bytes(),(root/('far' if far else 'near')/('%02d.glb'%i)).read_bytes(),i)
if __name__=='__main__':unittest.main()
