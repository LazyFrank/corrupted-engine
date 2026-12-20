#!/usr/bin/env python3
"""Metadata-guided animated trait recovery. Original image bytes stay in memory."""
from __future__ import annotations
import argparse, collections, concurrent.futures, hashlib, io, json, os, re, sys, time
from dataclasses import dataclass
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
import numpy as np
from PIL import Image, ImageSequence
from scipy.ndimage import binary_opening, binary_closing, label, binary_dilation

ROOT = 'QmYRWWbTCrbWNyu37RxCmXggom3nm8HkKKC34YUdyjNLDe'
COUNT = 1420
DEFAULT_GATEWAYS = ['https://ipfs.io/ipfs/{path}']
VISUAL = ('Type','Skin','Head','Eyes','Beard','Mouth','Ears','Neck','Smoke','Nose','Mask','Detail','Background','Glitch')
DERIVED = {'Rarity','Trait Count'}
NONE = 'None'
# Broad *normalized* regions, intentionally editable. Validate against real frames.
ROIS = {'Head':(0,0,1,.76),'Eyes':(.15,.15,.87,.67),'Beard':(.10,.40,.95,1),'Mouth':(.15,.40,.90,.88),
        'Ears':(0,.15,.65,.85),'Neck':(0,.55,1,1),'Smoke':(0,0,1,1),'Nose':(.26,.25,.9,.75),
        'Mask':(0,.05,1,.95),'Detail':(0,0,1,1),'Background':(0,0,1,1),'Type':(0,0,1,1),
        'Skin':(0,0,1,1),'Glitch':(0,0,1,1)}

def write_json(path, obj):
    p=Path(path); p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_suffix(p.suffix+'.tmp'); tmp.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n'); tmp.replace(p)

def load_json(path): return json.loads(Path(path).read_text())

def fetch(path, gateways, limit=24*1024*1024):
    path=path.removeprefix('ipfs://').removeprefix('ipfs/')
    if not re.fullmatch(r'[A-Za-z0-9]+(?:/[A-Za-z0-9._-]+)*',path) or '..' in path.split('/'):
        raise ValueError('Unsupported IPFS path')
    errors=[]
    for gateway in gateways:
        url=gateway.format(path=path)
        for attempt in range(2):
            try:
                with urlopen(Request(url,headers={'User-Agent':'CorruptedEngine/0.1 (metadata research)'}), timeout=25) as resp:
                    b=resp.read(limit+1)
                if len(b)>limit: raise ValueError('Response exceeds memory limit')
                return b
            except HTTPError as e:
                errors.append(f'{url}: HTTP {e.code}')
                if e.code not in (429,500,502,503,504): break
                time.sleep(min(10,2**attempt))
            except (OSError,ValueError) as e:
                errors.append(f'{url}: {e}')
                if attempt==0: time.sleep(1)
    raise RuntimeError('; '.join(errors))

def parse_metadata(token, obj):
    if not isinstance(obj,dict) or not isinstance(obj.get('image'),str) or not obj['image'].startswith('ipfs://'):
        raise ValueError('Expected IPFS image URI')
    attrs={}
    for a in obj['attributes']:
        key=a['trait_type']; value=str(a['value'])
        if key in attrs: raise ValueError(f'Duplicate trait {key}')
        attrs[key]=value
    missing=set(VISUAL)-attrs.keys()
    if missing: raise ValueError(f'Missing visual trait fields: {missing}')
    return {'id':int(token),'image':obj['image'],'name':obj.get('name'), 'traits':attrs}

def inventory(rows):
    counts=collections.defaultdict(collections.Counter)
    for r in rows.values():
        for k,v in r['traits'].items(): counts[k][v]+=1
    return {'indexed':len(rows),'expected':COUNT,'complete':len(rows)==COUNT,
            'trait_counts':{k:dict(v.most_common()) for k,v in sorted(counts.items())},
            'distinct_image_uris':len({r['image'] for r in rows.values()})}

def match_pairs(rows, target, value=None, baseline=NONE, max_other=0):
    # Exact matching includes all unknown metadata categories unless explicitly nonvisual.
    # Near matches are discovery evidence only, never automatic extraction inputs.
    groups=collections.defaultdict(list)
    candidates=[r for r in rows.values() if r['traits'].get(target) not in (None,baseline) and (value is None or r['traits'][target]==value)]
    controls=[r for r in rows.values() if r['traits'].get(target)==baseline]
    if max_other==0:
        def sig(r): return tuple(sorted((k,v) for k,v in r['traits'].items() if k!=target and k not in DERIVED))
        lookup=collections.defaultdict(list)
        for b in controls: lookup[sig(b)].append(b)
        for a in candidates:
            for b in lookup[sig(a)]: groups[a['traits'][target]].append({'donor':a['id'],'control':b['id'],'other_differences':[]})
    else:
        for a in candidates:
            for b in controls:
                keys=(set(a['traits'])|set(b['traits']))-{target}-DERIVED
                mismatch=sorted(k for k in keys if a['traits'].get(k)!=b['traits'].get(k))
                if len(mismatch)<=max_other:
                    groups[a['traits'][target]].append({'donor':a['id'],'control':b['id'],'other_differences':mismatch})
    return {k:sorted(v,key=lambda p:(len(p['other_differences']),p['donor'],p['control'])) for k,v in sorted(groups.items())}

@dataclass
class Clip:
    frames: np.ndarray
    durations: list[int]
    loop: int
    digest: str

def decode_gif(data):
    with Image.open(io.BytesIO(data)) as im:
        if im.format!='GIF': raise ValueError(f'Expected GIF, got {im.format}')
        if im.width*im.height*im.n_frames>38_000_000 or im.n_frames>120:
            raise ValueError('Decoded image exceeds memory guard')
        frames=[]; durations=[]; loop=im.info.get('loop',0)
        # Pillow seeks and applies GIF disposal before RGBA conversion.
        for frame in ImageSequence.Iterator(im):
            frames.append(np.asarray(frame.convert('RGBA')).copy()); durations.append(max(10,int(frame.info.get('duration',100))))
    return Clip(np.stack(frames),durations,loop,hashlib.sha256(data).hexdigest())

def clip_for(rows,token,gateways):
    return decode_gif(fetch(rows[str(token)]['image'],gateways))

def roi_mask(shape,roi):
    h,w=shape; x0,y0,x1,y1=roi
    if not (0<=x0<x1<=1 and 0<=y0<y1<=1): raise ValueError('Invalid normalized ROI')
    m=np.zeros((h,w),bool); m[int(y0*h):int(np.ceil(y1*h)),int(x0*w):int(np.ceil(x1*w))]=True; return m

def phase_align(donor, control, region):
    if donor.frames.shape!=control.frames.shape: raise ValueError('Frame count or geometry mismatch; manual review needed')
    outside=~region
    if outside.mean()<.08: raise ValueError('Need stable pixels outside ROI for automatic phase alignment')
    # Score temporal offsets on pixels outside trait area, using downsampled grid.
    mask=outside[::4,::4]; a=donor.frames[:,::4,::4,:3].astype(np.float32)[:,mask]
    b=control.frames[:,::4,::4,:3].astype(np.float32)[:,mask]
    scores=[]
    for s in range(len(a)):
        scores.append(float(np.mean(np.abs(a-np.roll(b,s,axis=0)))))
    s=int(np.argmin(scores)); return np.roll(control.frames,s,axis=0),s,scores[s],scores

def difference_mask(a,b,region,threshold=30,min_area=8):
    # Conservative replacement patches, not a claim to recover latent alpha.
    delta=np.max(np.abs(a.astype(np.int16)-b.astype(np.int16)),axis=-1)
    masks=[]
    for df in delta:
        m=(df>=threshold)&region
        m=binary_closing(m,iterations=1)&region
        lab,n=label(m); sizes=np.bincount(lab.ravel()); sizes[0]=0
        m=(sizes[lab]>=min_area)&region
        masks.append(m)
    return np.stack(masks)

def recover(donor,controls,region,threshold=30,consensus=.67,max_outside=22):
    if not controls: raise ValueError('At least one control required')
    all_masks=[]; diagnostics=[]
    for c in controls:
        aligned,s,error,scores=phase_align(donor,c,region)
        if np.roll(np.array(c.durations),s).tolist()!=donor.durations:
            raise ValueError('Frame timing differs; manual temporal alignment required')
        if error>max_outside: raise ValueError(f'Outside-region mean RGB difference {error:.2f} exceeds {max_outside}; likely confound')
        all_masks.append(difference_mask(donor.frames,aligned,region,threshold))
        diagnostics.append({'phase_offset':s,'outside_mean_absolute_rgb':error,'phase_scores':scores,'control_sha256':c.digest})
    support=np.mean(all_masks,axis=0); mask=support>=consensus
    out=donor.frames.copy(); out[...,3]=np.where(mask,out[...,3],0); out[~mask]=0
    return out,{'method':'observed RGBA replacement patch; hidden pixels and true alpha unrecoverable',
                'donor_sha256':donor.digest,'control_count':len(controls),'controls':diagnostics,
                'threshold':threshold,'consensus':consensus,'roi_pixel_fraction':float(region.mean()),
                'changed_pixel_fraction':float(mask.mean()),'classification':'experimental','frame_durations_ms':donor.durations}

def save_patch(folder,frames,report):
    if not np.any(frames[...,3]): raise ValueError('No supported changed pixels; refusing empty patch')
    out=Path(folder); out.mkdir(parents=True,exist_ok=False)
    for i,arr in enumerate(frames): Image.fromarray(arr).save(out/f'{i:04}.png')
    write_json(out/'manifest.json',report)

def load_patch(folder):
    p=Path(folder); manifest=load_json(p/'manifest.json'); frames=[]
    for i in range(len(manifest['frame_durations_ms'])):
        with Image.open(p/f'{i:04}.png') as im: frames.append(np.asarray(im.convert('RGBA')).copy())
    return np.stack(frames),manifest

def compose(base,patches):
    # Compatible additive/no-trait base only. Existing obstructing traits cannot be removed with a patch.
    result=base.frames.copy()
    for frames,m in patches:
        if frames.shape!=result.shape or m['frame_durations_ms']!=base.durations:
            raise ValueError('Patch geometry/timing incompatible')
        for i in range(len(result)):
            result[i]=np.asarray(Image.alpha_composite(Image.fromarray(result[i]),Image.fromarray(frames[i])))
    return result

def export_gif(path,frames,durations,loop=0):
    ims=[Image.fromarray(x).convert('RGB') for x in frames]
    ims[0].save(path,save_all=True,append_images=ims[1:],duration=durations,loop=loop,disposal=2,optimize=False)

def cmd_scan(a):
    rows=load_json(a.index) if Path(a.index).exists() else {}
    failures={}; tokens=[i for i in range(a.start,a.end+1) if str(i) not in rows]
    # Fail fast on a blocked gateway, don't issue 1420 failed requests.
    if tokens:
        try: rows[str(tokens[0])]=parse_metadata(tokens[0],json.loads(fetch(f'{ROOT}/{tokens[0]}',a.gateway,limit=128*1024))); tokens=tokens[1:]; write_json(a.index,rows)
        except Exception as e:
            write_json(a.index,rows); print(f'Gateway preflight failed: {e}',file=sys.stderr); return 2
    def task(i): return i,parse_metadata(i,json.loads(fetch(f'{ROOT}/{i}',a.gateway,limit=128*1024)))
    with concurrent.futures.ThreadPoolExecutor(max_workers=a.workers) as pool:
        for off in range(0,len(tokens),40):
            futures={pool.submit(task,i):i for i in tokens[off:off+40]}
            for f in concurrent.futures.as_completed(futures):
                try: i,r=f.result(); rows[str(i)]=r
                except Exception as e: failures[str(futures[f])]=str(e)
            write_json(a.index,rows); print(f'Indexed {len(rows)}/{COUNT}; failed {len(failures)}',flush=True)
            if len(failures)>=40 and len(failures)>len(rows): break
    write_json(a.index,rows); write_json(a.report,inventory(rows)); write_json(a.errors,failures)
    return 0 if not failures else 1

def cmd_import(a):
    rows=load_json(a.index) if Path(a.index).exists() else {}
    folder=Path(a.directory); failures={}
    for p in folder.iterdir():
        if not p.is_file() or not p.stem.isdecimal(): continue
        i=int(p.stem)
        if not 1<=i<=COUNT: continue
        try: rows[str(i)]=parse_metadata(i,load_json(p))
        except Exception as exc: failures[str(i)]=str(exc)
    write_json(a.index,rows); write_json(a.report,inventory(rows)); write_json(a.errors,failures)
    print(f'Imported index: {len(rows)}/{COUNT}; {len(failures)} invalid metadata files'); return 0 if len(rows)==COUNT and not failures else 1

def cmd_plan(a):
    rows=load_json(a.index); ranks=[]
    for trait in VISUAL:
        if trait in ('Type','Skin','Background','Glitch'): continue
        for value,pairs in match_pairs(rows,trait).items():
            grouped=collections.defaultdict(list)
            for p in pairs: grouped[p['donor']].append(p['control'])
            best=sorted(grouped.items(),key=lambda x:(-len(x[1]),x[0]))[0]
            ranks.append({'trait':trait,'value':value,'exact_pairs':len(pairs),'distinct_donors':len(grouped),
                'suggested_donor':best[0],'suggested_controls':best[1][:3], 'all_pairs':pairs})
    ranks.sort(key=lambda x:(-len(x['suggested_controls']),-x['distinct_donors'],-x['exact_pairs'],x['trait'],x['value']))
    write_json(a.output,{'indexed':len(rows),'collection_complete':len(rows)==COUNT,'ranked_experiments':ranks})
    print(f'{len(ranks)} trait values with exact matched controls across {len(rows)} indexed tokens'); return 0

def cmd_pairs(a):
    rows=load_json(a.index); matched=match_pairs(rows,a.trait,a.value,a.baseline,a.near)
    write_json(a.output,{'trait':a.trait,'baseline':a.baseline,'indexed':len(rows),'pairs':matched}); print({k:len(v) for k,v in matched.items()}); return 0

def cmd_inspect(a):
    rows=load_json(a.index); c=clip_for(rows,a.token,a.gateway)
    print(json.dumps({'id':a.token,'shape':list(c.frames.shape),'durations_ms':c.durations,'loop':c.loop,'sha256':c.digest},indent=2)); return 0

def cmd_extract(a):
    rows=load_json(a.index); donor=rows[str(a.donor)]; r=donor['traits']; value=r[a.trait]
    if a.trait in ('Type','Skin','Background','Glitch'):
        raise ValueError('Global/base traits need a separate recovery model; additive extractor does not support them')
    if value==a.baseline: raise ValueError('Donor must contain target trait')
    for i in a.controls:
        b=rows[str(i)]['traits']; keys=(set(r)|set(b))-{a.trait}-DERIVED
        if b.get(a.trait)!=a.baseline or any(r.get(k)!=b.get(k) for k in keys):
            raise ValueError(f'Control {i} is not an exact metadata match')
    if not 1<=len(set(a.controls))==len(a.controls)<=3: raise ValueError('Use 1–3 unique controls to bound memory')
    d=clip_for(rows,a.donor,a.gateway); controls=[clip_for(rows,i,a.gateway) for i in a.controls]
    roi=a.roi or ROIS[a.trait]; region=roi_mask(d.frames.shape[1:3],roi)
    patch,report=recover(d,controls,region,a.threshold,a.consensus,a.max_outside)
    report.update({'trait':a.trait,'value':value,'baseline':a.baseline,'donor':a.donor,'control_ids':a.controls,'normalized_roi':roi,
                   'compatible_traits':{k:v for k,v in r.items() if k not in DERIVED|{a.trait}},'source_uri':donor['image']})
    save_patch(a.output,patch,report); print(json.dumps(report,indent=2)); return 0

def cmd_render(a):
    rows=load_json(a.index); base=rows[str(a.base)]; patches=[load_patch(p) for p in a.patch]
    seen=set()
    for _,m in patches:
        t=m['trait']; mismatch=[k for k,v in m['compatible_traits'].items() if base['traits'].get(k)!=v]
        if t in seen or base['traits'].get(t)!=m['baseline']: raise ValueError(f'Base lacks required baseline for {t} or duplicate layer')
        if mismatch and not a.experimental: raise ValueError(f'{t}: donor context differs in {mismatch}; use --experimental only for manual review')
        seen.add(t)
    c=clip_for(rows,a.base,a.gateway); output=compose(c,patches); export_gif(a.output,output,c.durations,c.loop); print(f'Wrote {a.output}; experimental composite, not original artwork'); return 0

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--gateway',action='append',help='IPFS gateway template containing {path}; default ipfs.io'); p.add_argument('--index',default='work/index.json'); s=p.add_subparsers(dest='cmd',required=True)
    scan=s.add_parser('scan'); scan.add_argument('--start',type=int,default=1); scan.add_argument('--end',type=int,default=COUNT); scan.add_argument('--workers',type=int,default=4); scan.add_argument('--report',default='work/inventory.json'); scan.add_argument('--errors',default='work/errors.json'); scan.set_defaults(run=cmd_scan)
    seed=s.add_parser('seed'); seed.add_argument('token',type=int); seed.add_argument('json_file'); seed.set_defaults(run=lambda a: (write_json(a.index, (load_json(a.index) if Path(a.index).exists() else {})|{str(a.token):parse_metadata(a.token,load_json(a.json_file))}),0)[1])
    inv=s.add_parser('inventory'); inv.add_argument('--output',default='work/inventory.json'); inv.set_defaults(run=lambda a:(write_json(a.output,inventory(load_json(a.index))),0)[1])
    imp=s.add_parser('import-dir'); imp.add_argument('directory'); imp.add_argument('--report',default='work/inventory.json'); imp.add_argument('--errors',default='work/errors.json'); imp.set_defaults(run=cmd_import)
    plan=s.add_parser('plan'); plan.add_argument('--output',default='work/experiments.json'); plan.set_defaults(run=cmd_plan)
    pairs=s.add_parser('pairs'); pairs.add_argument('trait',choices=VISUAL); pairs.add_argument('--value'); pairs.add_argument('--baseline',default=NONE); pairs.add_argument('--near',type=int,default=0); pairs.add_argument('--output',default='work/pairs.json'); pairs.set_defaults(run=cmd_pairs)
    ins=s.add_parser('inspect'); ins.add_argument('token',type=int); ins.set_defaults(run=cmd_inspect)
    ext=s.add_parser('extract'); ext.add_argument('trait',choices=VISUAL); ext.add_argument('--donor',type=int,required=True); ext.add_argument('--controls',type=int,nargs='+',required=True); ext.add_argument('--baseline',default=NONE); ext.add_argument('--roi',type=float,nargs=4); ext.add_argument('--threshold',type=int,default=30); ext.add_argument('--consensus',type=float,default=.67); ext.add_argument('--max-outside',type=float,default=22); ext.add_argument('--output',required=True); ext.set_defaults(run=cmd_extract)
    ren=s.add_parser('render'); ren.add_argument('--base',type=int,required=True); ren.add_argument('--patch',action='append',required=True); ren.add_argument('--experimental',action='store_true'); ren.add_argument('--output',required=True); ren.set_defaults(run=cmd_render)
    a=p.parse_args(argv); a.gateway=a.gateway or DEFAULT_GATEWAYS
    if any('{path}' not in g for g in a.gateway): p.error('Each gateway must contain {path}')
    if a.cmd=='scan' and not (1<=a.start<=a.end<=COUNT and 1<=a.workers<=8): p.error('Invalid scan range/workers')
    try: return a.run(a)
    except (ValueError,RuntimeError,KeyError,OSError) as e: print(f'Error: {e}',file=sys.stderr); return 2
if __name__=='__main__': raise SystemExit(main())
