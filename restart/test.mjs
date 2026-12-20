import {check} from './preflight.mjs';
import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtempSync,readFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import hre from 'hardhat';
import {BrowserProvider,Contract,getAddress,toBeHex,ZeroAddress} from 'ethers';
import {parse,plan,prepare,base} from './drop.mjs';

const address=i=>getAddress(toBeHex(100000+i,20));
const rows=Array.from({length:1420},(_,i)=>address(i%600)+','+(i+1));
const csv='wallet,tokenId\n'+rows.join('\n');
test('reject bad inputs and preserve wallet-to-many mapping',()=>{
  const original=parse(csv);
  assert.equal(original[0][1],original[600][1]);
  assert.deepEqual(parse('tokenId,wallet\r\n'+rows.map(r=>r.split(',').reverse().join(',')).reverse().join('\r\n')),original);
  for(const id of ['0','-1','1.5','01','1e1','1421','2'])assert.throws(()=>parse(csv.replace(rows[0],address(0)+','+id)));
  for(const a of [ZeroAddress,toBeHex(0xdead,20),'xyz'])assert.throws(()=>parse(csv.replace(address(0),a)));
  assert.throws(()=>parse(csv.split('\n').slice(0,-1).join('\n')));
  assert.throws(()=>plan(csv,41));
});

test('deploy and distribute the actual unsigned bundle on an ephemeral local chain',async()=>{
  const dir=mkdtempSync(join(tmpdir(),'restart-'));
  try{
    const out=join(dir,'out'),meta=await prepare(csv,out,25);
    const read=k=>JSON.parse(readFileSync(join(out,k+'.json')));
    const {abi,creationData}=read('deployment'),batches=read('batches'),allocations=read('allocations');
    assert.equal(meta.batches,57);assert.equal(meta.wallets,600);
    const provider=new BrowserProvider(hre.network.provider);
    const sponsor=await provider.getSigner(0),other=await provider.getSigner(1);
    const receipt=await (await sponsor.sendTransaction({data:creationData})).wait();
    const to=receipt.contractAddress;
    const nft=new Contract(to,abi,sponsor);
    assert.equal(await nft.snapshotRoot(),meta.root);
    assert.equal(await nft.supportsInterface('0x80ac58cd'),true);
    await assert.rejects(nft.tokenURI(333));
    const a=allocations[0];
    for(const batch of [[],Array(41).fill(a),[{...a,recipient:address(5)}],[{...a,tokenId:2}],[{...a,proof:[]}]]){
      await assert.rejects(nft.distribute.staticCall(batch));
    }
    const call=async n=>{const tx=await other.sendTransaction({to,data:batches[n].data,gasLimit:6000000});return (await tx.wait()).gasUsed};
    let gas=await call(0);
    assert.equal(await nft.totalSupply(),25n);
    await call(0);
    assert.equal(await nft.totalSupply(),25n);
    for(let i=1;i<batches.length;i++)gas+=await call(i);
    assert.equal(await nft.totalSupply(),1420n);
    assert.equal(await nft.tokenURI(333),base+'333');
    for(let i=0;i<1420;i+=40){
      const group=allocations.slice(i,i+40);
      const owners=await Promise.all(group.map(a=>nft.ownerOf(a.tokenId)));
      assert.deepEqual(owners,group.map(a=>a.recipient));
    }
    console.log('Local distribution gas',String(gas));
    // Retry after a transfer must never take the NFT back.
    const signerAddr=await sponsor.getAddress();
    const custom=plan(csv.replace(address(0),signerAddr).replace(address(1),to));
    const deployment=await new (await import('ethers')).ContractFactory(abi,creationData.slice(0,-64),sponsor).deploy(custom.root);
    await deployment.waitForDeployment();
    await assert.rejects(deployment.distribute.staticCall(custom.allocations.slice(0,2)));
    await (await deployment.distribute([custom.allocations[0]])).wait();
    await (await deployment.transferFrom(signerAddr,address(9),1)).wait();
    await (await deployment.distribute([custom.allocations[0]])).wait();
    assert.equal(await deployment.ownerOf(1),address(9));
    assert.equal(await deployment.totalSupply(),1n);
    const input=csv.replace(address(0),signerAddr).replace(address(1),to);
    const report=await check(provider,31337,await deployment.getAddress(),signerAddr,input);
    assert.deepEqual(report.issued,[1]);
    assert.deepEqual(report.blocked.map(x=>x.tokenId),[2]);
    assert.equal(report.ready.flatMap(x=>x.ids).length,1418);
    await assert.rejects(check(provider,1,to,signerAddr,input),/Wrong chain/);
  }finally{rmSync(dir,{recursive:true,force:true})}
});
