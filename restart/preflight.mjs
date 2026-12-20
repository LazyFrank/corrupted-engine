import {readFileSync,writeFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {Contract,JsonRpcProvider,getAddress} from 'ethers';
import {plan,compile,base} from './drop.mjs';

export async function check(provider,chain,target,from,csv,size=25){
  const network=await provider.getNetwork();
  if(network.chainId!==BigInt(chain))throw Error('Wrong chain');
  const to=getAddress(target),sponsor=getAddress(from);
  const nft=new Contract(to,compile().abi,provider);
  const {root,batches}=plan(csv,size);
  if(await nft.snapshotRoot()!==root || await nft.BASE_URI()!==base)
    throw Error('Snapshot or IPFS base does not match');
  const blockTag=await provider.getBlockNumber();
  const ready=[],blocked=[],issued=[];
  async function simulate(items){
    if(!items.length)return;
    const data=nft.interface.encodeFunctionData('distribute',[items]);
    try{
      await provider.call({to,from:sponsor,data,blockTag});
      ready.push({ids:items.map(x=>x.tokenId),to,data,value:'0'});
    }catch(e){
      if(e.code!=='CALL_EXCEPTION')throw e;
      if(items.length===1){
        const {tokenId,recipient}=items[0];
        blocked.push({tokenId,recipient,reason:e.shortMessage});return;
      }
      const middle=Math.floor(items.length/2);
      await simulate(items.slice(0,middle));
      await simulate(items.slice(middle));
    }
  }
  for(const batch of batches){
    const status=await Promise.all(batch.map(a=>nft.issued(a.tokenId,{blockTag})));
    await simulate(batch.filter((a,i)=>{
      if(status[i])issued.push(a.tokenId);
      return !status[i];
    }));
  }
  return {chainId:String(chain),blockTag,root,to,sponsor,issued,blocked,ready};
}
if(process.argv[1]&&resolve(process.argv[1])===fileURLToPath(import.meta.url)){
  const [chain,to,from,csv,file,size='25']=process.argv.slice(2);
  if(!process.env.RPC_URL||!file)throw Error('Set RPC_URL and supply chainId contract sponsor snapshot.csv new-report.json [batch-size]');
  const provider=new JsonRpcProvider(process.env.RPC_URL);
  try{
    const report=await check(provider,chain,to,from,readFileSync(csv,'utf8'),Number(size));
    writeFileSync(file,JSON.stringify(report,null,2)+'\n',{flag:'wx'});
    console.log({alreadyIssued:report.issued.length,blocked:report.blocked.length,readyBatches:report.ready.length});
  }finally{provider.destroy()}
}
