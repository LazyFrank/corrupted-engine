// Repack the engine's two diagnostic crops as aligned, editable 240 px tracks.
import {zipSync,strToU8} from 'fflate';
export async function pilotPack(){
 const files={},tokens=[];
 for(const [id,name,x,y] of [['1390','Earring',216,598],['960','Cigarette',600,674]]){
   const image=new Image();
   image.src='../lab/patch-'+id+'.png';
   await image.decode();
   const w=image.width/4,h=image.height/4,frames=[];
   for(let i=0;i<16;i++){
     const c=document.createElement('canvas');c.width=c.height=240;
     const ctx=c.getContext('2d');ctx.imageSmoothingQuality='high';
     ctx.drawImage(image,(i%4)*w,Math.floor(i/4)*h,w,h,x/4,y/4,w/4,h/4);
     const path=name+'/'+i+'.png';
     files[path]=new Uint8Array(await (await new Promise(r=>c.toBlob(r))).arrayBuffer());
     frames.push(path)
   }
   tokens.push({id,layers:[{frames,lock:true}]})
 }
 files['collection.json']=strToU8(JSON.stringify({tokens},null,2));
 files['README.txt']=strToU8('Experimental overlays only. Add a 240 by 240 PNG as the first layer for each token. Each track contains the original 16 frames in order. Earring hair fragments and cigarette jaw fragments remain. No smoke plume. At this scale try x=-7, y=-10 for the earring on the male template or x=-20, y=6 for the cigarette on the female template. These are starting points measured from small samples. Other collections need their own placement.');
 return zipSync(files)
}
