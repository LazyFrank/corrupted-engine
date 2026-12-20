"""Build a public, versioned report with no source GIFs or private repo URLs."""
import base64
import json
from pathlib import Path
from hashlib import sha256

def publish(out,pilot,summary):
    results=json.loads((pilot/'results.json').read_text())
    experiments=[]
    for sample in summary['samples']:
        token=sample['ids'][0]
        path=pilot/f'comparison-{token}.webp'
        r=results.get(str(token),{})
        if not path.exists() or 'reconstruction' not in r:
            continue
        scores=r['reconstruction']
        assert all(len(scores[k])==16 for k in ('before','after'))
        experiments.append(dict(name=sample['name'],ids=sample['ids'],note=sample['note'],
            timing=r['durations'],box=r['crop_xyxy'],shift=r['aligned_phase'],
            pixels=r['visible_pixels'],scores=scores,
            sheet='data:image/webp;base64,'+base64.b64encode(path.read_bytes()).decode()))
    report=dict(schema=1,experiments=experiments,inventory=summary['inventory'],
                pairs=summary['pairs'],relaxed=summary['relaxed'],
                measured=sorted(set(i for s in summary['samples'] for i in s['ids'])))
    report['revision']=sha256(json.dumps(report,sort_keys=True).encode()).hexdigest()[:10]
    (out/'lab.json').write_text(json.dumps(report,separators=(',',':'),allow_nan=False))
