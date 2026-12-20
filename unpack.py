"""Convert a 4x4 probe sheet into the engine's full-canvas patch format."""
import argparse
from pathlib import Path
import numpy as np
from PIL import Image
import engine as e
from probe import read_index

def unpack(sheet, report):
    x,y,x2,y2=report['crop_xyxy']
    h,w=y2-y,x2-x
    if sheet.shape!=(4*h,4*w,4) or report['shape'][0]!=16:
        raise ValueError('Expected a 4x4 transparent sheet matching the measurement crop')
    output=np.zeros(report['shape'],np.uint8)
    for n in range(16):
        r,c=divmod(n,4)
        output[n,y:y2,x:x2]=sheet[r*h:(r+1)*h,c*w:(c+1)*w]
    return output

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('donor',type=int,choices=[1390,960])
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    i=args.donor
    row=read_index()[str(i)]
    trait,control=('Ears',617) if i==1390 else ('Smoke',225)
    m=e.load_json(args.folder/'results.json')[str(i)]
    with Image.open(args.folder/f'patch-{i}.png') as image:
        patch=unpack(np.asarray(image.convert('RGBA')),m)
    m.update(trait=trait,baseline='None',value=row['traits'][trait],donor=i,
             control_ids=[control],source_uri=row['image'],frame_durations_ms=m['durations'],
             classification='experimental',compatible_traits={k:v for k,v in row['traits'].items() if k not in e.DERIVED|{trait}})
    e.save_patch(args.output,patch,m)
