import { readFileSync,writeFileSync,mkdirSync } from 'node:fs';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { StandardMerkleTree } from '@openzeppelin/merkle-tree';
import { getAddress,ZeroAddress,Interface,ContractFactory,keccak256,toUtf8Bytes } from 'ethers';
import solc from 'solc';

export const base='ipfs://QmYRWWbTCrbWNyu37RxCmXggom3nm8HkKKC34YUdyjNLDe/';
export function parse(text){
  const [header,...lines]=text.replace(/^\uFEFF/,'').trim().split(/\r?\n/);
  const names=header.toLowerCase().split(',').map(k=>k.trim());
  if(names.length!==2||!names.includes('wallet')||!names.includes('tokenid'))
    throw Error('Expected wallet,tokenId or tokenId,wallet');
  const seen=new Set();
  const entries=lines.map((line,i)=>{
    const cells=line.split(',').map(x=>x.trim());
    const raw=cells[names.indexOf('tokenid')], addr=cells[names.indexOf('wallet')];
    if(cells.length!==2||!/^([1-9]\d{0,3})$/.test(raw)||Number(raw)>1420)
      throw Error('Invalid token ID at line '+(i+2));
    if(!/^0x[0-9a-fA-F]{40}$/.test(addr))throw Error('Bad wallet at line '+(i+2));
    const wallet=getAddress(addr);
    if(wallet===ZeroAddress||BigInt(wallet)===0xdeadn)throw Error('Burn address at line '+(i+2));
    if(seen.has(raw))throw Error('Duplicate token '+raw);
    seen.add(raw);
    return [Number(raw),wallet];
  });
  if(entries.length!==1420)throw Error('Require exactly 1,420 unique IDs. Received '+entries.length);
  return entries.sort((a,b)=>a[0]-b[0]);
}

export function compile(){
  const sources={'Restart.sol':{content:readFileSync(new URL('./Restart.sol',import.meta.url),'utf8')}};
  const settings={evmVersion:'shanghai',optimizer:{enabled:true,runs:200},
    outputSelection:{'*':{'*':['abi','evm.bytecode.object']}}};
  const result=JSON.parse(solc.compile(JSON.stringify({language:'Solidity',sources,settings}),
    {import:path=>({contents:readFileSync(new URL('./node_modules/'+path,import.meta.url),'utf8')})}));
  if(result.errors?.some(e=>e.severity==='error'))throw Error(JSON.stringify(result.errors));
  const output=result.contracts['Restart.sol'].Restart;
  return {abi:output.abi,bytecode:'0x'+output.evm.bytecode.object};
}

export function plan(csv,size=25){
  if(!Number.isInteger(size)||size<1||size>40)throw Error('Batch size must be 1 to 40');
  const entries=parse(csv);
  const tree=StandardMerkleTree.of(entries,['uint256','address']);
  const allocations=entries.map(([tokenId,recipient],i)=>{
    const proof=tree.getProof(i);
    if(!tree.verify([tokenId,recipient],proof))throw Error('Invalid proof '+tokenId);
    return {tokenId,recipient,proof};
  });
  const batches=[];
  for(let i=0;i<allocations.length;i+=size)batches.push(allocations.slice(i,i+size));
  return {root:tree.root,allocations,batches,wallets:new Set(entries.map(x=>x[1])).size};
}

export async function prepare(csv,out,size){
  const {root,wallets,allocations,batches}=plan(csv,size);
  const {abi,bytecode}=compile(),iface=new Interface(abi);
  const deploy=await new ContractFactory(abi,bytecode).getDeployTransaction(root);
  const summary={root,wallets,base,snapshotHash:keccak256(toUtf8Bytes(csv)),
    supply:allocations.length,batches:batches.length,compiler:solc.version()};
  mkdirSync(out);
  const save=(name,v)=>writeFileSync(resolve(out,name+'.json'),JSON.stringify(v,null,2)+'\n',{flag:'wx'});
  save('review',summary);
  save('deployment',{abi,creationData:deploy.data,constructorArgs:[root]});
  save('allocations',allocations);
  save('batches',batches.map(batch=>({ids:batch.map(a=>a.tokenId),value:'0',data:iface.encodeFunctionData('distribute',[batch])})));
  return summary;
}

if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)){
  const [file,out='out',size='25']=process.argv.slice(2);
  if(!file)throw Error('Usage: node drop.mjs snapshot.csv new-directory [batch-size]');
  console.log(await prepare(readFileSync(file,'utf8'),out,Number(size)));
}
