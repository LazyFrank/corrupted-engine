"""Rank single visual substitutions, with optional background differences."""
from collections import defaultdict,Counter
from itertools import combinations
from probe import read_index
import engine as e

def comparisons(rows,allow_background=False):
    result=[]
    targets=[t for t in e.VISUAL if t not in ('Glitch','Type','Skin','Background')]
    for trait in targets:
        groups=defaultdict(list)
        for r in rows.values():
            key=tuple(r['traits'][k] for k in e.VISUAL if k!=trait and not (allow_background and k=='Background'))
            groups[key].append(r)
        for group in groups.values():
            for a,b in combinations(group,2):
                left,right=a['traits'],b['traits']
                if left[trait]==right[trait]: continue
                result.append(dict(trait=trait,ids=[a['id'],b['id']],values=[left[trait],right[trait]],
                     backgrounds=[left['Background'],right['Background']],glitch=left['Glitch']))
    return result

if __name__=='__main__':
    rows=read_index()
    for relaxed in [False,True]:
        pairs=comparisons(rows,relaxed)
        print(relaxed,len(pairs),Counter(r['trait'] for r in pairs))
        e.write_json('work/'+('foreground' if relaxed else 'exact')+'.json',pairs)
    e.write_json('work/index.json',rows)
    e.write_json('data/inventory.json',e.inventory(rows))
