"""Test the frozen pilot masks against independent positives and matched negatives."""
import concurrent.futures as futures
from pathlib import Path
import json,random,subprocess,re,io
import numpy as np
from PIL import Image
from probe import read_index
from engine import VISUAL,write_json

PILOT=Path('data/pilot')
TESTS=[('Ears','Earring',1390),('Smoke','Cigarette',960)]

def select(rows,key,value,n=24):
    ids=sorted(i for i in rows if i not in (1390,617,960,225))
    pos=[i for i in ids if rows[i]['traits'][key]==value]
    random.Random(42).shuffle(pos)
    neg={i for i in ids if rows[i]['traits'][key]=='None'}
    pairs=[]
    for i in pos:
        a=rows[i]['traits']
        def distance(j):
            b=rows[j]['traits']
            return sum(dict(Type=30,Glitch=16,Skin=5,Background=3).get(k,1) for k in VISUAL if k!=key and a[k]!=b[k]),j
        j=min(neg,key=distance);neg.remove(j)
        pairs.append([i,j])
        if len(pairs)==n:break
    return pairs

def masks(token):
    r=json.loads((PILOT/'results.json').read_text())[str(token)]
    x,y,right,bottom=r['crop_xyxy']
    sheet=np.asarray(Image.open(PILOT/f'patch-{token}.png').convert('RGBA'))
    tiles=sheet.reshape(4,bottom-y,4,right-x,4).transpose(0,2,1,3,4).reshape(16,bottom-y,right-x,4)
    return (x,y,right,bottom),tiles

def score(target,tiles):
    # Equal frame weighting, evaluated at every visible pixel of the donor.
    errors=np.zeros((16,16));exact=[];identical=[]
    for i,tile in enumerate(tiles):
        mask=tile[:,:,3]>0
        diff=np.abs(target[:,mask].astype(np.int16)-tile[mask,:3])
        errors[i]=np.roll(diff.mean(axis=(1,2)),-i)
        exact.append(float(np.all(diff[i]==0,axis=1).mean()))
        identical.append(bool(np.any(np.all(diff==0,axis=(1,2)))))
    means=errors.mean(axis=0)
    return dict(mae=round(float(means[0]),3),best=round(float(means.min()),3),
                offset=int(means.argmin()),exact=round(float(np.mean(exact)),6),
                identicalFrames=sum(identical),frameMAE=errors[:,0].round(3).tolist())

def inspect(row,tests):
    cid=row['image'].removeprefix('ipfs://')
    if not re.fullmatch('[A-Za-z0-9]+',cid):raise ValueError('Invalid CID')
    raw=subprocess.run(['ipfs','cat',cid],capture_output=True,check=True,timeout=70).stdout
    with Image.open(io.BytesIO(raw)) as im:
        if im.format!='GIF' or im.size!=(960,960) or im.n_frames!=16:raise ValueError('Unexpected geometry')
        frames=np.empty((16,960,960,3),dtype=np.uint8)
        for i in range(16):
            im.seek(i)
            if im.info.get('duration')!=50: raise ValueError('Unexpected timing')
            frames[i]=np.asarray(im.convert('RGB'))
    from registration import align
    output={}
    for key,(box,tiles) in tests.items():
        x,y,r,b=box
        output[key]=score(frames[:,y:b,x:r],tiles)
        output[key]['position']=align(frames,box,tiles)
        output[key]['type']=row['traits']['Type']
    return output

def main():
    rows={r['id']:r for r in read_index().values()}
    groups={};jobs={};results={};errors={}
    for key,value,token in TESTS:
        pairs=select(rows,key,value)
        groups[value]=dict(pairs=pairs,donor=token,trait=key)
        model=masks(token)
        for pair in pairs:
            for i in pair:jobs.setdefault(i,{})[value]=model
    for attempt in range(2):
        with futures.ThreadPoolExecutor(8) as pool:
            todo={pool.submit(inspect,rows[i],tests):i for i,tests in jobs.items() if i not in results}
            for f in futures.as_completed(todo):
                i=todo[f]
                try:results[i]=f.result()
                except Exception as exc:errors[i]=type(exc).__name__
                print('Progress',len(results),'/',len(jobs),flush=True)
    for value,g in groups.items():
        g['scores']={i:r[value] for i,r in results.items() if value in r}
        g['matches']=[[k for k in VISUAL if k!=g['trait'] and rows[a]['traits'][k]!=rows[b]['traits'][k]] for a,b in g['pairs']]
    write_json('batch/reuse.json',dict(groups=groups,missing={i:v for i,v in errors.items() if i not in results}))
if __name__=='__main__':main()
