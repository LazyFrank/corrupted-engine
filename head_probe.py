"""Quantify how far a head swap changes the image using two controls."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image
import probe
import engine as e

def main():
    out=Path('measurements')
    out.mkdir(exist_ok=True)
    probe.rows=probe.read_index()
    ids=[75,14,883]
    with ThreadPoolExecutor(3) as pool:
        donor,*controls=list(pool.map(probe.fetch,ids))
    region=e.roi_mask(donor.frames.shape[1:3],(0,0,1,.68))
    stats=[]; deltas=[]
    for c in controls:
        aligned,shift,mae,_=e.phase_align(donor,c,region)
        stats.append(dict(shift=shift,mae=mae,hash=c.digest))
        deltas.append(np.max(np.abs(donor.frames[...,:3].astype(np.int16)-aligned[...,:3]),axis=-1))
    diff=np.minimum(*deltas)
    med=np.median(diff,axis=0)
    Image.fromarray(med.astype('uint8')).save(out/'hood.png')
    result=dict(ids=ids,shape=list(donor.frames.shape),durations=donor.durations,controls=stats,
                donor_hash=donor.digest,above=float(np.mean(med[region]>60)),below=float(np.mean(med[~region]>60)))
    e.write_json(out/'head.json',result)
    print(result)
if __name__=='__main__': main()
