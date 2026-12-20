"""Evaluate source-pair reconstruction. Original full-size GIFs stay in memory."""
import numpy as np
from PIL import Image

def reconstruct(donor, control, patch, box):
    x,y,right,bottom=box
    region=np.s_[:,y:bottom,x:right,:3]
    target=donor[region].astype(np.float32)
    base=control[region].astype(np.float32)
    alpha=patch[...,3:4].astype(np.float32)/255
    merged=np.rint(base*(1-alpha)+patch[...,:3]*alpha)
    rebuilt=control.copy()
    rebuilt[region]=merged.astype(np.uint8)
    def mae(source):
        return np.abs(target-source).mean(axis=(1,2,3)).tolist()
    return rebuilt,dict(before=mae(base),after=mae(merged))

def evaluate(out,token,donor,control,patch,box,shift):
    aligned=np.roll(control.frames,shift,axis=0)
    rebuilt,scores=reconstruct(donor.frames,aligned,patch,box)
    if len(rebuilt)!=16 or donor.durations!=control.durations:
        raise ValueError('Incompatible pilot timing')
    # Each row holds a time step, each column a comparison view.
    sheet=Image.new('RGB',(3*192,16*192))
    for col,frames in enumerate((aligned,rebuilt,donor.frames)):
        for row,frame in enumerate(frames):
            sheet.paste(Image.fromarray(frame).convert('RGB').resize((192,192),Image.Resampling.LANCZOS),(192*col,192*row))
    sheet.save(out/f'comparison-{token}.webp',quality=84)
    return scores
