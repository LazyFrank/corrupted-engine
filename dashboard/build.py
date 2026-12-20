"""Publish just the review UI, aggregate counts and diagnostic images."""
import base64,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from compare import comparisons,read_index
from engine import inventory
def image(path):
    return 'data:image/png;base64,'+base64.b64encode(path.read_bytes()).decode()
def build():
    rows=read_index()
    pilot=ROOT/'data/pilot'
    samples=[]
    for i,r in json.loads((pilot/'results.json').read_text()).items():
        name,control,note={'1390':('Earring',617,'Hair and ear outlines still cling to the gold stud.'),'960':('Cigarette',225,'The jaw edge remains visible. The smoke plume falls outside this crop.')}[i]
        samples.append(dict(name=name,ids=[int(i),control],note=note,patch=image(pilot/f'patch-{i}.png'),diff=image(pilot/f'difference-{i}-{control}.png'),timing=r['durations']))
    if (pilot/'head.json').exists():
        r=json.loads((pilot/'head.json').read_text())
        samples.insert(0,dict(name='Hoodie',ids=r['ids'],note=f"Strong differences cover {r['below']:.1%} of the lower third. The mask must include the shoulders.",diff=image(pilot/'hood.png'),timing=r['durations']))
    pairs=comparisons(rows)
    data=dict(samples=samples,inventory=inventory(rows),pairs=pairs,relaxed=len(comparisons(rows,True)))
    page=(ROOT/'dashboard/template.html').read_text().replace('/*DATA*/',json.dumps(data,separators=(',',':')).replace('<',r'\u003c'))
    out=ROOT/'_site';out.mkdir(exist_ok=True)
    (out/'index.html').write_text(page)
    from dashboard.report import publish
    publish(out,pilot,data)
if __name__=='__main__': build()
