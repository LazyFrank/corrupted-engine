import {GIFEncoder,quantize,applyPalette} from 'gifenc';
import {zipSync,unzipSync,strToU8,strFromU8} from 'fflate';
const $=id=>document.getElementById(id);
function canvas(n){const c=document.createElement('canvas');c.width=c.height=n;return c}
function drawPart(kind){
 const c=canvas(48),ctx=c.getContext('2d'),ink='#141923',gold='#ffb55d',cream='#fff5cc',rust='#cb573c';
 function r(x,y,w,h,col=ink){ctx.fillStyle=col;ctx.fillRect(x,y,w,h)}
 if(kind==='shell'){
 r(18,29,12,12);r(20,31,8,8,rust);r(10,39,28,9);r(7,42,34,6);r(12,41,24,7,gold);r(9,44,30,4,gold);r(18,41,12,4);r(20,41,8,2,cream);
 r(4,20,40,10);r(5,22,38,6,rust);r(8,13,32,21);r(11,10,26,27);r(10,15,28,17,gold);r(13,12,22,23,gold);r(13,32,22,3,rust);r(13,13,17,2,cream);r(15,18,22,11);r(13,20,25,7);r(18,30,12,2);r(20,30,1,2,cream);r(24,30,1,2,cream);r(28,30,1,2,cream);
 }else if(kind==='antenna'){r(22,5,3,6);r(20,2,7,6);r(21,3,5,4,'#fe435e');r(22,3,2,2,cream)}
 else if(kind==='cap'){r(9,7,25,9);r(15,4,14,5);r(12,9,20,6,'#f84b60');r(17,6,10,4,'#f84b60');r(8,14,35,4);r(10,15,31,1,cream)}
 else{for(let x of [18,30]){r(x,20,4,6,'#5cedda');r(x,20,3,2,cream)}}
 return c
}
import {slots,animate} from './library.js';
const parts={'shell.png':drawPart('shell')};
for(const group of Object.values(slots))for(const kind of Object.values(group)){
 for(let t=0;t<16;t++)parts[kind+'/'+t+'.png']=animate(kind,t);
}
function layer(kind){return {frames:Array.from({length:16},(_,i)=>kind+'/'+i+'.png'),lock:true,offset:0}}
const demo={tokens:[['beacon','blink','steam'],['cap','scan','meter'],['plasma','flames','grin']].map((k,i)=>({id:String(i+1),layers:['shell.png',...k.map(layer)]}))};
function pathAt(l,t){
 return typeof l==='string'?l:l.frames?l.frames[(t+(l.offset||0))%16]:l.file
}
function editor(){
 const t=selected(),box=$('tracks');box.replaceChildren();
 t.layers.forEach((l,i)=>{
  if(typeof l==="string")l=t.layers[i]={file:l};
  const row=document.createElement('div');row.className='track';
  const name=document.createElement('b');name.textContent=pathAt(l,0);row.append(name);
  if(manifest===demo&&i>0){
   const k=Object.keys(slots)[i-1];name.textContent=k;
   const pick=document.createElement('select');pick.setAttribute('aria-label',k);
   for(const [label,val] of Object.entries(slots[k]))pick.add(new Option(label,val));
   pick.value=l.frames[0].split('/')[0];
   pick.onchange=()=>{stop();l.frames=layer(pick.value).frames;show()};row.append(pick)
  }
  if(l.frames){
   const phase=document.createElement('select');phase.setAttribute('aria-label',name.textContent+' phase');
   for(let j=0;j<16;j++)phase.add(new Option('+'+j,j));
   phase.value=l.offset||0;phase.onchange=()=>{stop();l.offset=+phase.value;show()};row.append(phase)
  }
  const check=document.createElement('input');check.type='checkbox';check.checked=!!l.lock;
  const label=document.createElement('label');label.append(check,' Lock');
  check.onchange=()=>{stop();l.lock=check.checked;show()};
  row.append(label);box.append(row)
  const position=document.createElement('details');
  const summary=document.createElement('summary');position.append(summary);
  const update=()=>{summary.textContent='Position   X '+(l.x||0)+'   Y '+(l.y||0)};
  update();
  for(const axis of ['x','y']){
    const wrap=document.createElement('label'),range=document.createElement('input');
    wrap.textContent=axis.toUpperCase();range.type='range';range.min=-32;range.max=32;
    range.value=l[axis]||0;range.setAttribute('aria-label',name.textContent+' '+axis);
    range.oninput=()=>{stop();l[axis]=+range.value;update();show()};
    wrap.append(range);position.append(wrap)
  }
  box.append(position)
 });
}
let manifest=demo,assets=parts,playing=null;
const save=(data,name)=>{let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([data]));a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000)};
$('example').onclick=async()=>{const files={'collection.json':strToU8(JSON.stringify(demo,null,2))};for(let [k,c] of Object.entries(parts))files[k]=new Uint8Array(await (await new Promise(r=>c.toBlob(r))).arrayBuffer());save(zipSync(files),'Example.zip')};
const cfg=()=>Object.fromEntries(['left','right','bg','seed','power'].map(k=>[k,$(k).value]));
function render(token,t,stage=4){
 const p=cfg(),n=(assets[pathAt(token.layers[0],0)]).width;
 const c=canvas(n),ctx=c.getContext('2d'),u=n/48,s=+p.power;
 let state=(+p.seed||0)>>>0;
 for(let ch of token.id+'|'+t)state=Math.imul(state^ch.charCodeAt(0),16777619)>>>0;
 const rng=()=>((state=(Math.imul(state,1664525)+1013904223)>>>0)/4294967296);
 const beat=[0,.12,.18,.2,.3,.6,1,.48,.22,.12,.1,.24,.7,.32,.12,0][t];
 ctx.fillStyle=p.bg;ctx.fillRect(0,0,n,n);
 const pulse=Math.round((1+beat*1.45)*s*u);
 for(const entry of token.layers){
   const src=assets[pathAt(entry,stage===0?0:t)];
   ctx.save();ctx.translate(entry.x||0,entry.y||0);
   if(stage===0||stage===5||entry.lock){ctx.drawImage(src,0,0);ctx.restore();continue}
   const part=canvas(n),a=part.getContext('2d');
   const center=(.28+.45*rng())*n;
   for(let y=0;y<n;y+=Math.max(1,Math.round(u))){
     let dx=Math.round((rng()-.5)*u*(1.1+beat)*s);
     if(stage>=3&&beat>.4&&Math.abs(y-center)<n*.05)dx+=Math.round((t===12?-1:1)*beat*4*u*s);
     a.drawImage(src,0,y,n,Math.min(n-y,Math.max(1,Math.round(u))),dx,y,n,Math.min(n-y,Math.max(1,Math.round(u))));
   }
   if(stage>=2)for(const [color,offset] of [[p.left,-pulse],[p.right,pulse]]){
     const edge=canvas(n),e=edge.getContext('2d');e.drawImage(part,0,0);e.globalCompositeOperation='source-in';e.fillStyle=color;e.fillRect(0,0,n,n);ctx.globalAlpha=.82;ctx.drawImage(edge,offset,0);ctx.globalAlpha=1
   }
   if(stage===4){
     a.globalCompositeOperation='source-atop';a.fillStyle='rgba(10,14,28,.25)';
     for(let j=0;j<Math.round(84*s);j++)a.fillRect(Math.floor(rng()*n),Math.floor(rng()*n),Math.max(1,Math.floor(u)),Math.max(1,Math.floor(u)))
   }
   ctx.drawImage(part,0,0);ctx.restore()
 }
 const target=canvas(384),z=target.getContext('2d');z.imageSmoothingEnabled=false;z.drawImage(c,0,0,384,384);return z
}
function selected(){return manifest.tokens[$('token').selectedIndex]}
function show(){let t=+$('frame').value;$('art').getContext('2d').drawImage(render(selected(),t,$('stage').selectedIndex).canvas,0,0);$('counter').textContent='Frame '+(t+1)+' / 16'}
function stop(){clearInterval(playing);playing=null;$('play').textContent='Play'}
$('play').onclick=()=>{if(playing)return stop();$('play').textContent='Pause';playing=setInterval(()=>{$('frame').value=(+$('frame').value+1)%16;show()},50)};
function reset(){stop();$('token').replaceChildren(...manifest.tokens.map(t=>new Option('#'+t.id,t.id)));editor();show();$('msg').textContent=manifest.tokens.length+' tokens ready'}
for(const k of ['frame','stage','token','power','left','right','bg','seed'])$(k).oninput=()=>{stop();show()};
$('token').addEventListener('change',editor);
$('demo').onclick=()=>{manifest=demo;assets=parts;reset()};
async function load(f){
 let next,files={},data=new Uint8Array(await f.arrayBuffer());
 if(/\.png$/i.test(f.name)){files['art.png']=data;next={tokens:[{id:'1',layers:['art.png']}]}}
 else{
 let size=0;files=unzipSync(data,{filter:e=>{size+=e.originalSize;if(size>64000000)throw Error('ZIP expands past 64 MB');return /\.png$|^collection\.json$/i.test(e.name)}});
 if(!files['collection.json'])throw Error('Put collection.json at the ZIP root');
 next=JSON.parse(strFromU8(files['collection.json']))
 }
 if(!Array.isArray(next.tokens)||!next.tokens.length||next.tokens.length>32)throw Error('Use 1–32 tokens');
 let ids=new Set(),images=Object.create(null),width=0,total=0;
 for(const t of next.tokens){
 if(typeof t.id!=='string'||!/^[-a-z0-9_]{1,64}$/i.test(t.id)||ids.has(t.id.toLowerCase()))throw Error('Use unique string IDs with letters, digits, dash or underscore');
 ids.add(t.id.toLowerCase());
 if(!Array.isArray(t.layers)||!t.layers.length)throw Error('Missing layers on '+t.id);
 for(const l of t.layers){
 if(!l||typeof l!=='string'&&typeof l!=='object')throw Error('Bad layer');
 if(l.frames&&(!Array.isArray(l.frames)||l.frames.length!==16||l.file))throw Error('Animated layers require 16 paths');
 for(const k of ['x','y'])if(l[k]!==undefined&&(!Number.isInteger(l[k])||Math.abs(l[k])>32))throw Error('Position must be -32 to 32');
 if(l.offset!==undefined&&(!Number.isInteger(l.offset)||l.offset<0||l.offset>15))throw Error('Offset must be 0–15');
 for(const name of (l.frames||[l.file||l])){
 if(typeof name!=='string'||!Object.hasOwn(files,name)||!name.endsWith('.png'))throw Error('Missing PNG '+name);
 if(images[name])continue;
 const bytes=files[name],v=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength);
 if(bytes.length<24||v.getUint32(0)!==0x89504e47||v.getUint32(16)>512||v.getUint32(20)>512)throw Error('Use PNGs up to 512 px');
 const im=await createImageBitmap(new Blob([bytes],{type:'image/png'}));
 width=width||im.width;total+=im.width*im.height;
 if(total>16000000||im.height!==width||im.width!==width||width<16)throw Error('Use equal square PNGs, 16–512 px, up to 16 million source pixels total');
 images[name]=im
 }
 }}
 manifest=next;assets=images;reset()
}
function busy(value){document.querySelectorAll('button,input,select').forEach(x=>x.disabled=value)}
$('file').onchange=async e=>{const f=e.target.files[0];if(!f)return;stop();busy(true);try{await load(f)}catch(err){$('msg').textContent='Import failed. Previous set retained. '+err.message}finally{busy(false);e.target.value=''}};
function encode(t){
 const gif=GIFEncoder(),frames=Array.from({length:16},(_,i)=>render(t,i).getImageData(0,0,384,384).data);
 const sample=new Uint8Array(16*384*384/16*4);
 let k=0;frames.forEach((frame,j)=>{for(let y=j%4;y<384;y+=4)for(let x=j>>2;x<384;x+=4){let i=(384*y+x)*4;sample.set(frame.subarray(i,i+4),k);k+=4}})
 const palette=quantize(sample,256);
 for(let f of frames)gif.writeFrame(applyPalette(f,palette),384,384,{palette,delay:50,repeat:0});
 gif.finish();return gif.bytes()
}
async function exportSet(all){
 stop();busy(true);
 try{
 const files={},tokens=all?manifest.tokens:[selected()];
 for(const t of tokens){$('msg').textContent='Rendering #'+t.id;await new Promise(r=>setTimeout(r,15));files[t.id+'.gif']=encode(t)}
 if(all){files['recipe.json']=strToU8(JSON.stringify({version:2,width:384,frames:16,delayMs:50,settings:cfg(),tokens},null,2));save(zipSync(files,{level:0}),'Corrupted.zip')}
 else save(files[tokens[0].id+'.gif'],tokens[0].id+'.gif');
 $('msg').textContent='Exported '+tokens.length+' GIF(s)'
 }catch(e){$('msg').textContent=e.message}finally{busy(false)}
}
$('one').onclick=()=>exportSet(false);$('all').onclick=()=>exportSet(true);reset()
$('preset').onchange=async e=>{
 const f=e.target.files[0];if(!f)return;stop();
 try{
  const {settings:p}=JSON.parse(await f.text());
  if(!p||!['left','right','bg'].every(k=>/^#[0-9a-f]{6}$/i.test(p[k]))||!['0.55','1','1.65'].includes(String(p.power))||!/^\d{1,6}$/.test(String(p.seed)))throw Error('Invalid recipe');
  for(let k of Object.keys(cfg()))$(k).value=p[k];
  show();$('msg').textContent='Settings applied to the current set'
 }catch(err){$('msg').textContent='Could not apply settings. Choose a saved recipe.json.'}
 finally{e.target.value=''}
};
$('seed').onchange=()=>{$('seed').value=Math.min(999999,Math.max(0,Math.floor(+$('seed').value||0)));show()};
import {pilotPack} from './pilot.js';
$('pilot').onclick=async()=>{
 stop();busy(true);
 try{
  const bytes=await pilotPack();
  await load(new File([bytes],'Pilot.zip'));
  save(bytes,'Pilot.zip');
  $('msg').textContent='Experimental overlays loaded. #1390 earring · #960 cigarette. See README.txt inside Pilot.zip.'
 }catch(e){$('msg').textContent='Could not load the two pilot sheets. Check the connection and retry.'}
 finally{busy(false)}
}
