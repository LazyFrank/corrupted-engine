import copy, io, json, tempfile, unittest
from pathlib import Path
import numpy as np
from PIL import Image
import engine as e

EXAMPLE=Path(__file__).resolve().parents[1]/'examples'/'verified-333.json'

def row(i, **changes):
    r=e.parse_metadata(i,json.loads(EXAMPLE.read_text())); r['traits'].update(changes); return r

def clips():
    n,h,w=4,48,48
    base=np.zeros((n,h,w,4),np.uint8); base[...,3]=255; base[...,:3]=70
    # Distinct phase signature outside trait ROI.
    for i in range(n): base[i,:10,:10,:3]=40+i*50
    donor=base.copy()
    for i in range(n): donor[i,20:27,20+i:28+i,:3]=[220,140,20]
    return e.Clip(donor,[100]*n,0,'donor'), e.Clip(np.roll(base,1,axis=0),[100]*n,0,'control'),base

class EngineTests(unittest.TestCase):
    def test_metadata(self):
        r=row(333); self.assertEqual(r['traits']['Head'],'Vampire Hair'); self.assertEqual(len(r['traits']),16)
        self.assertEqual(e.inventory({'333':r})['indexed'],1); self.assertFalse(e.inventory({'333':r})['complete'])
    def test_matching(self):
        rows={'1':row(1,Head='Hood',Rarity='Rare'),'2':row(2,Head='None',Rarity='Common'),'3':row(3,Head='None',Skin='Light')}
        self.assertEqual(e.match_pairs(rows,'Head')['Hood'],[{'donor':1,'control':2,'other_differences':[]}])
        self.assertEqual(len(e.match_pairs(rows,'Head',max_other=1)['Hood']),2)
    def test_recovery_and_recomposition(self):
        d,c,base=clips(); region=e.roi_mask((48,48),(.3,.3,.75,.75))
        patch,report=e.recover(d,[c],region); self.assertEqual(report['controls'][0]['phase_offset'],3)
        self.assertEqual(report['controls'][0]['outside_mean_absolute_rgb'],0)
        self.assertTrue((patch[...,3]>0).any()); self.assertFalse((patch[:,~region,3]>0).any())
        with tempfile.TemporaryDirectory() as temp:
            out=Path(temp)/'layer'; e.save_patch(out,patch,report); restored,m=e.load_patch(out)
            np.testing.assert_array_equal(restored,patch)
            result=e.compose(e.Clip(base,[100]*4,0,'base'),[(restored,m)])
            np.testing.assert_array_equal(result,d.frames)
            gif=Path(temp)/'result.gif'; e.export_gif(gif,result,[100]*4); decoded=e.decode_gif(gif.read_bytes())
            np.testing.assert_array_equal(decoded.frames,result)
    def test_reject_confounded_controls(self):
        d,c,_=clips(); c.frames[:,:12,:,0]=255
        with self.assertRaises(ValueError): e.recover(d,[c],e.roi_mask((48,48),(.3,.3,.75,.75)),max_outside=2)
    def test_reject_wrong_timing(self):
        d,c,_=clips(); c.durations=[40,100,100,100]
        with self.assertRaises(ValueError): e.recover(d,[c],e.roi_mask((48,48),(.3,.3,.75,.75)))
    def test_gif_disposal(self):
        f0=Image.new('RGB',(40,40),'red'); f1=Image.new('RGB',(40,40),'blue'); b=io.BytesIO()
        f0.save(b,format='GIF',save_all=True,append_images=[f1],duration=[80,120],loop=0,disposal=2)
        decoded=e.decode_gif(b.getvalue()); self.assertEqual(decoded.durations,[80,120]); self.assertEqual(decoded.frames.shape,(2,40,40,4)); self.assertEqual(tuple(decoded.frames[1,0,0]),(0,0,255,255))

if __name__=='__main__': unittest.main()
