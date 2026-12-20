import unittest
import numpy as np
from validate import reconstruct

class Validation(unittest.TestCase):
    def test_crop_and_alpha(self):
        a=np.full((2,3,4,4),255,np.uint8)
        b=np.zeros_like(a)
        patch=a[:,1:2,2:3].copy()
        patch[1,...,3]=0
        result,score=reconstruct(a,b,patch,(2,1,3,2))
        self.assertEqual(score,dict(before=[255,255],after=[0,255]))
        self.assertEqual(result[0,1,2,0],255)
        self.assertEqual(result[:,0].sum(),0)
        self.assertEqual(b.sum(),0)
