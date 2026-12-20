const fs=require('fs'),read=p=>fs.readFileSync(p,'utf8');
const code=require('esbuild').buildSync({entryPoints:['app.js'],bundle:true,write:false,minify:true}).outputFiles[0].text;
fs.writeFileSync(process.argv[2]||'index.html',read('base').replace('CREDITS',()=>['gifenc/LICENSE.md','fflate/LICENSE'].map(p=>p+'\n'+read('node_modules/'+p)).join('\n')).replace('BUNDLE',()=>code))
