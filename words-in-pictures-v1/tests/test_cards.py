import unittest
import tempfile
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from render import *

class Tests(unittest.TestCase):
    data=json.loads(GALLERY.read_text())

    def test_examples(self):
        self.assertEqual(len(self.data),16)
        for k,c in self.data.items():
            p=make(c)
            self.assertTrue(p.rate<=3)
            self.assertTrue(min(a.height for a in p.labels)>H*.04)
            self.assertTrue(min(a.ratio for a in p.labels)>4.5)
            self.assertTrue(all(not overlap(a.box,r[1:]) for r in p.avoid for a in p.labels))
            if k=='2b':self.assertGreater(p.labels[1].box[0],p.labels[3].box[0])

    def test_deadlines(self):
        self.assertEqual(pace([(0,24,3)]),3.)
        with self.assertRaisesRegex(ValueError,'reading time'):pace([(0,40,4),(16,40,3)])
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'out'
            with self.assertRaisesRegex(ValueError,'reading time'):
                render({'1a':dict(self.data['1a'],times=[0,.5,4])},p,{'1a'})
            self.assertFalse(p.exists())
    def test_bounds(self):
        cfg=dict(self.data['1b'],reader=None)
        self.assertEqual(make(cfg).x,320)
        cfg['avoid']=[dict(kind='face',box=[36,70,185,204]),dict(kind='hand',box=[110,230,216,316])]
        self.assertGreater(make(cfg).x,320)
        cfg['avoid'].append(dict(kind='hand',box=[380,30,580,240]))
        with self.assertRaisesRegex(ValueError,'safe area'):make(cfg)
    def test_invalid(self):
        with self.assertRaisesRegex(ValueError,'overflow'):make(dict(self.data['1a'],lines=['too long '*9,'light']))
        with self.assertRaisesRegex(ValueError,'unsupported'):lettering('空','text',36)
        p=Board(self.data['3a'],570,300)
        p.rect(30,30,610,330,INK)
        with self.assertRaisesRegex(ValueError,'small ink'):p.label('SMALL',320,180,14)
        p.label('INK',320,180)
        with self.assertRaisesRegex(ValueError,'collision'):p.label('MORE',320,181)
        with self.assertRaisesRegex(ValueError,'contrast'):p.finish()

if __name__=='__main__':unittest.main()
