import unittest
import numpy as np
from registration import align
from reuse import masks,score,select,read_index

class Registration(unittest.TestCase):
    def test_offset_and_identity(self):
        box,tiles=masks(1390)
        x,y,r,b=box
        frames=np.zeros((16,960,960,3),np.uint8)
        frames[:,y-24:b-24,x+32:r+32]=tiles[:,:,:,:3]
        fit=align(frames,box,tiles)
        self.assertEqual((fit['dx'],fit['dy'],fit['moved']),(32,-24,0))
        self.assertGreater(fit['fixed'],0)
        self.assertEqual(score(tiles[:,:,:,:3],tiles)['identicalFrames'],16)
    def test_controls(self):
        rows={v['id']:v for v in read_index().values()}
        for k,v in [('Smoke','Cigarette'),('Ears','Earring')]:
            pairs=select(rows,k,v)
            ids={i for p in pairs for i in p}
            self.assertEqual(len(ids),48)
            self.assertFalse(ids.intersection({1390,617,960,225}))
            for a,b in pairs:
                self.assertEqual(rows[a]['traits'][k],v)
                self.assertEqual(rows[b]['traits'][k],'None')
