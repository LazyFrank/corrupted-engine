// Each generator draws an independent transparent plate in a 48 px registration grid.
export const slots={
 Head:{Beacon:'beacon',Cap:'cap',Plasma:'plasma'},
 Eyes:{Blink:'blink',Scanner:'scan',Flames:'flames'},
 Mouth:{Equalizer:'meter',Steam:'steam',Grin:'grin'}
};
const ink='#141923',mint='#5cedda',hot='#ff435c',paper='#fff5cc',gold='#ffb55d';
const wave=t=>Math.sin(t*Math.PI/8);
export function animate(kind,t){
 const c=document.createElement('canvas');c.height=c.width=48;
 const a=c.getContext('2d');
 function r(x,y,w,h,color=ink){a.fillStyle=color;a.fillRect(Math.round(x),Math.round(y),w,h)}
 function flame(x,y,h){
  for(let i=0;i<h;i++){
   const w=Math.max(0,Math.round((h-i)*.3)),dx=Math.round(wave(t+i+x)*i*.23);
   r(x+dx-w-1,y-i,2*w+3,1);r(x+dx-w,y-i,2*w+1,1,i<h*.65?hot:gold);
   if(i<h*.45)r(x+dx-1,y-i,3,1,paper);
  }
 }
 const d=Math.round(wave(t)*2);
 if(kind==='beacon'){
  for(let i=0;i<7;i++)r(22+d*i/6,11-i,3,1);
  r(20+d,3,7,6);r(21+d,4,5,4,t<6?hot:mint);r(22+d,4,2,2,paper);
  if(t%8<4)for(let side of [-1,1])r(23+d+side*(6+t%8),5,2,2,hot);
 }else if(kind==='cap'){
  const y=Math.round(wave(t)*1.2);
  r(9,7+y,25,9);r(15,4+y,14,5);r(12,9+y,20,6,hot);r(17,6+y,10,4,hot);
  r(8,14+y,35,4);r(10,15+y,31,1,paper);r(12+t*2,16+y,2,1,mint);
 }else if(kind==='plasma'){
  for(let i=0;i<5;i++)flame(13+i*5,13,Math.round(6+2*wave(t+i*4)+(2-Math.abs(2-i))*2));
 }else if(kind==='blink'){
  for(let x of [18,30]){
   const h=[6,6,6,6,5,3,1,2,4,6,6,6,6,6,6,6][t];
   r(x,23-h/2,4,h,mint);if(h>3)r(x,23-h/2,3,2,paper)
  }
 }else if(kind==='scan'){
  r(16,22,20,2,'#5b273a');r(24+wave(t)*8,21,4,4,hot);r(25+wave(t)*8,21,2,4,paper)
 }else if(kind==='flames'){
  flame(19,26,8+d);flame(31,26,8-d)
 }else if(kind==='meter'){
  r(16,29,16,5);
  for(let i=0;i<5;i++){const h=Math.round(2+wave(2*t+i*3));r(17+3*i,33-h,2,h,i===4?hot:mint)}
 }else if(kind==='steam'){
  r(28,30,10,3);r(30,31,8,1,paper);r(36,29,4,5);r(37,30,2,3,hot);
  for(let i=0;i<3;i++){
   let age=(t+i*5)%16;a.globalAlpha=1-age/16;
   r(40+age*.24+wave(t+i*4),29-age,2+(age>>2),2+(age>>3),paper)
  }
 }else if(kind==='grin'){
  r(17,29,15,4);r(19,32,11,2);
  for(let i=0;i<6;i++)r(18+i*2,30,1,Math.round(2+wave(t+i)),paper);
  r(30,28+d/2,3,2)
 }
 return c;
}
