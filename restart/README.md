# Corrupted Punks community restart

Undeployed ERC-721 candidate. No production snapshot is included. No private keys, RPC calls or signatures are needed to prepare the drop. This is a new asset at a new contract address. The old contract, balances, approvals and trading history remain separate.

## Allocation rules

The community pays gas to distribute NFTs directly. Anyone with valid proofs can sponsor a batch. There is no claim page, fee, privileged mint, pause, proxy, metadata setter, royalty or recovery key. Name and symbol are provisional. Review these choices before launch.

The constructor takes one immutable OpenZeppelin StandardMerkleTree root. Each leaf commits to one uint256 token ID followed by one address. ID 123 can only mint to the recorded recipient. A holder can own many IDs. Valid retries skip issued IDs, including NFTs transferred since first mint. No burn or remint function exists.

**Review the root before deployment.** A root alone cannot prove the snapshot is accurate or complete. The importer enforces exactly one allocation per ID from 1 through 1420. Do not deploy an arbitrary root. If the snapshot includes missing or burned tokens, stop and agree on a policy. Never invent replacement recipients.

## Snapshot preparation

Export plain UTF-8 CSV with two unquoted columns. Either order is accepted. The example below is illustrative and deliberately incomplete.

```csv
wallet,tokenId
0x1111111111111111111111111111111111111111,123
0x1111111111111111111111111111111111111111,456
```

Record the original network, contract 0xae92c3f5482461fc0d017914ba051852d733e4ab, snapshot block number and block hash separately. Review the provenance and compare ownership against that block where possible. Identify staking, vault, escrow, bridge, burn and wrapper addresses. Resolve any beneficial owners before computing the root. Check smart accounts on the destination network, especially if it differs from the original. An address on another chain may have no recoverable owner there. Even a contract that accepts the NFT may have no way to release it.

Run inside this directory using Node 22 and npm. The local rehearsal uses generated addresses on a temporary Hardhat chain.

```sh
npm ci --ignore-scripts
npm test
node drop.mjs snapshot.csv out 25
```

Use a new output directory. review.json contains the snapshot file hash, wallet count and root. deployment.json has the ABI and unsigned creation data including constructor arguments. allocations.json contains allocations and proofs. batches.json contains unsigned calldata with token IDs for each transaction. No transaction is sent. CSV row order does not affect the root. Raw file hashes can differ. Independently reproduce the root from the reviewed CSV. Keep the snapshot and proofs accessible to the community when authorized. Addresses and IDs will be public on chain.

## Metadata and availability

Every token uses the original extensionless, decimal path such as [#333](https://ipfs.io/ipfs/QmYRWWbTCrbWNyu37RxCmXggom3nm8HkKKC34YUdyjNLDe/333). The directory CID is hardcoded. Re-pinning the same content-addressed DAG preserves the URI. A different CID cannot be substituted. If a new base is required, decide before deployment. Pin the metadata directory and referenced media CIDs independently. The image URIs are JSON strings and are not automatically traversed as IPFS links. Verify retrieval before release. The compact research index alone is not an exact backup.

## Launch checklist

1. Review Solidity and dependencies independently, verify the final name, network, compiler target, sponsor, metadata and snapshot. Test the complete drop on a fork of the destination chain. Solidity 0.8.30 targets Shanghai. The project does not select a production network.
2. After authorization, deploy and verify the exact source, bytecode and constructor root. Compare the contract's snapshotRoot and BASE_URI to the reviewed bundle. No secrets belong in these scripts.
3. Set RPC_URL to a trusted read-only endpoint and run the simulation below. Substitute actual values. This discloses queries and simulated allocations to the RPC provider.

```sh
node preflight.mjs CHAIN_ID CONTRACT_ADDRESS SPONSOR_ADDRESS snapshot.csv rehearsal.json 25
```

4. The report skips issued IDs and splits reverting batches down to individual failures. Check every blocked recipient. The contract uses safe minting. An incompatible receiver can block its own mint until it can receive ERC-721 tokens. There is no redirect. Review gas estimates separately. Batches may be reduced to 1 through 40 tokens without changing the root.
5. Only after explicit release approval, use a wallet or multisig on the verified chain to send zero-value ready transactions to the verified contract. Wait for confirmation and rerun preflight with a new report filename after interruptions. A simulation cannot guarantee execution at a later block.
6. Reconcile mint Transfer events from the zero address with the snapshot. Confirm 1,420 distinct IDs and totalSupply of 1,420. Subsequent transfers can change ownerOf. Publish the new address and snapshot provenance clearly.

[OpenZeppelin Merkle trees](https://github.com/OpenZeppelin/merkle-tree) · [IPFS persistence](https://docs.ipfs.tech/concepts/persistence/)
