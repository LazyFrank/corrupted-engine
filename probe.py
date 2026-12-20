"""Measure matched loops and save difference masks only. Runs against a temporary Kubo node."""
import concurrent.futures, subprocess, json
from pathlib import Path
import engine as e
import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation, binary_closing, label

def isolate(a,b,shift,box):
    """Experimental accessory crop. Keep regions connected to a persistent change."""
    x,y,x2,y2=box
    left=a.frames[:,y:y2,x:x2].copy()
    right=np.roll(b.frames[:,y:y2,x:x2],shift,axis=0)
    delta=np.abs(left[...,:3].astype(np.int16)-right[...,:3]).max(axis=3)
    stable=np.median(delta,axis=0)>70
    blobs,count=label(binary_closing(stable,iterations=2))
    if not count: raise ValueError('No persistent component')
    core=blobs==(1+np.argmax(np.bincount(blobs.ravel())[1:]))
    support=binary_dilation(core,iterations=10)
    for frame,d in zip(left,delta):
        components,n=label(binary_closing((d>42)&support,iterations=2))
        selected=np.unique(components[core])
        keep=np.isin(components,selected[selected>0]) & support
        frame[~keep]=0
    return left


def read_index():
    data=e.load_json('data/collection.json')
    return {str(i):dict(id=i,name=f'Corrupted Punks #{i}',image=uri,traits=dict(zip(data['keys'],traits,strict=True))) for i,uri,*traits in data['rows']}

def fetch(token):
    cid=rows[str(token)]['image'].split('/')[-1]
    data=subprocess.run(['ipfs','cat',cid],capture_output=True,check=True,timeout=230).stdout
    c=e.decode_gif(data)
    print('Decoded',token,c.frames.shape,c.durations,flush=True)
    return c

def analyze(a,b,roi):
    mask=e.roi_mask(a.frames.shape[1:3],roi)
    aligned,shift,error,scores=e.phase_align(a,b,mask)
    delta=np.max(np.abs(a.frames[...,:3].astype(np.int16)-aligned[...,:3]),axis=-1)
    med=np.median(delta,axis=0)
    report=dict(durations=a.durations,control_durations=b.durations,shape=list(a.frames.shape),
                aligned_phase=shift,outside_mae=error,phase_scores=scores,
                median_inside=float(np.median(med[mask])),median_outside=float(np.median(med[~mask])),
                changed_inside=float(np.mean(med[mask]>60)),changed_outside=float(np.mean(med[~mask]>60)),
                donor_hash=a.digest,control_hash=b.digest)
    return report,med

if __name__=='__main__':
    rows=read_index()
    pairs=[(1390,617,(.05,.32,.48,.86)),(960,225,(.43,.08,1,.92))]
    out=Path('measurements');out.mkdir(exist_ok=True)
    e.write_json(out/'inventory.json',e.inventory(rows))
    results={}
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        jobs={n:pool.submit(fetch,n) for n in (1390,617,960,225)}
        for i,j,roi in pairs:
            try:
                report,med=analyze(jobs[i].result(),jobs[j].result(),roi)
                Image.fromarray(med.astype('uint8')).save(out/f'difference-{i}-{j}.png')
                box=(216,598,293,704) if i==1390 else (600,674,900,808)
                patch=isolate(jobs[i].result(),jobs[j].result(),report['aligned_phase'],box)
                report['crop_xyxy']=box
                from validate import evaluate
                report["reconstruction"]=evaluate(out,i,jobs[i].result(),jobs[j].result(),patch,box,report["aligned_phase"])
                report['visible_pixels']=np.count_nonzero(patch[...,3],axis=(1,2)).tolist()
                if min(report['visible_pixels'])==0: raise ValueError('Empty frame')
                sheet=np.vstack([np.hstack(patch[k:k+4]) for k in range(0,16,4)])
                Image.fromarray(sheet).save(out/f'patch-{i}.png')
                results[str(i)]=report
                print('Measurement',i,report,flush=True)
            except Exception as exc:
                results[str(i)]={'error':str(exc)}
                print('Failed pair',i,repr(exc),flush=True)
            e.write_json(out/'results.json',results)
    if any('error' in r for r in results.values()): raise SystemExit(1)
