# Corrupted Engine — recovery prototype v0.1

A metadata-first, memory-only original-GIF pipeline for a community art research project. No contract deployment, bulk GIF cache, or upload is performed. The initial IPFS directory listing was observed to contain 1,420 entries (~1.38 MB, metadata only). The supplied metadata for #333 was fetched and its original GIF observed at 1.25 MB. The actual collection bytes could not be fetched from the restricted coding environment: HTTPS IPFS requests returned HTTP 403 and a scan preflight returned HTTP 429. Accordingly, this package does **not** contain a recovered trait library or claim full-collection validation.

## Setup

Python 3.10+; Windows PowerShell, macOS or Linux.

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python engine.py seed 333 examples/verified-333.json
```

## Best way to avoid public gateway limits: native IPFS locally

Install Kubo from its official distribution if you don't already have it. In one terminal, initialize it once (`ipfs init`) and start `ipfs daemon`. In another, run:

```sh
ipfs get -o metadata QmYRWWbTCrbWNyu37RxCmXggom3nm8HkKKC34YUdyjNLDe
python engine.py import-dir metadata
python engine.py plan
```

`ipfs get` above retrieves **only the 1.38 MB metadata directory**, not the GIFs. JSON strings linking to artwork do not cause IPFS to automatically fetch the pictures. The index contains labels and image URIs, not image bytes. You may delete the raw metadata directory after importing if desired; retain the index. Kubo may cache fetched IPFS blocks locally; if avoiding persistence of original art is important, use an HTTP gateway (below) instead or use a temporary Kubo repo with explicit lifecycle and budget. Do not delete an existing IPFS repo or pinned data.

To use the local daemon as a gateway for selected art:

```sh
python engine.py --gateway 'http://127.0.0.1:8080/ipfs/{path}' inspect 333
```

## Alternative: HTTPS gateway on your own network

On a machine with normal internet access, use an appropriate gateway you control or are authorized to use. The default is ipfs.io. The collector uses four workers, retries limited transient failures, and checkpoints every 40 metadata records. It fails fast if the initial request fails. Rerun to continue rather than re-fetch completed records. Avoid aggressive parallelism.

```sh
python engine.py scan --workers 3
python engine.py inventory
python engine.py plan
```

For a gateway subscription or self-hosted gateway with path routing, pass `--gateway 'https://YOUR-GATEWAY/ipfs/{path}'` before the subcommand. Gateway credentials are not needed for the default setup; do not commit secrets. No art is fetched by scan/import/plan.

An existing metadata directory exported from the browser can also be imported (numbered JSON files, with or without `.json`). You only need the metadata index transferred back to ChatGPT for the next round of trait-pair analysis, not the original art archive.

## Actual extraction experiments

`work/experiments.json` ranks exact one-trait metadata matches, prioritizing multiple independent controls and donor variety. Use the donor and control IDs from this file; do not assume IDs match just because they look similar. Rarity and Trait Count are excluded from pair comparisons; all other attributes must be equal. Exact pairs may be rare. `pairs Head --near 1` reports near matches for manual analysis, but automated extraction rejects confounded controls.

```sh
python engine.py pairs Head
python engine.py inspect 333
python engine.py extract Head --donor DONOR_ID --controls CONTROL_ID --output work/layers/example
python engine.py render --base CONTROL_ID --patch work/layers/example --output work/recomposition.gif
```

Replace the placeholders with IDs from the actual index. For smoke/detail and other wide-ranging layers, supply a tighter actual normalized ROI using `--roi X0 Y0 X1 Y1` so outside pixels can align phases. Default ROIs are unvalidated heuristics. For independent controls, list up to three distinct IDs. Prefer multiple controls when available. GIFs are fetched only on-demand and decoded in RAM; outputs are experimental transparent PNG patches plus provenance manifests and explicitly requested renders. Nothing saves source GIFs.

### How the recovery algorithm works

1. Decode properly composited GIF frames, preserving frame durations and loop metadata.
2. Require matching resolution, frame count and cyclically aligned frame durations.
3. Estimate cyclic phase offset using unchanged pixels **outside** a proposed trait ROI.
4. Reject pairs with strong outside-region differences.
5. Compute frame-wise RGB/RGBA differences within the ROI, suppress isolated tiny connected components, and take consensus across controls.
6. Export only supported donor pixels as a replacement patch and record donor/controls, IPFS source, pixel fraction, timing and alignment confidence diagnostics.
7. Recompose on a verified compatible, trait-free baseline. Context mismatches require an explicitly experimental flag. No silent recolor or unsupported layer removal.

This is an initial replacement-patch model, **not** a mathematically exact inverse of the original transparent art. Occluded source pixels, anti-aliased edges, global noise and GIF palette changes cannot be recovered with certainty. The same accessory may look different across skin, body, glitch states, animation phases and occlusion patterns. Global traits (skin/type/background/glitch) are intentionally excluded from the additive extractor until a separate segmentation/displacement model is validated. Exact reconstruction is not guaranteed. Multiple overlay patches use the caller-specified order; a verified global z-order and cross-layer alignment are future work.

## Validation and next steps

The unit tests use synthetic animations (not original Punks) to validate phase alignment, metadata matching, rejection of confounds, patch persistence and exact re-composition on a known toy case. Next, run the real scan and inspect the ranked pairs, then test a real extraction against a held-out example of the same trait, review all animation frames and alpha edges, and characterize frame timing, global grain and displacement. Develop separate base/body and effects models before supporting arbitrary trait recombination. Confirm documented CC0 dedication and relevant rights before releasing reconstructed art.

IPFS is content-addressed but does not guarantee permanent availability; data can disappear if no node continues serving it. The user's current no-mirror preference is honored. A future preservation plan can use remote pinning without a bulk local art copy, if desired.

## GitHub Actions

Run **Index collection metadata** from Actions. A push to main changing the workflow or collector also triggers a run. The runner verifies a Kubo distribution checksum, starts an ephemeral IPFS node, retrieves only the metadata directory and imports its numbered records. The JSON index, inventory, and ranked experiments are retained as a GitHub artifact for seven days. Check the indexed count before using any partial result.

The first public gateway run received HTTP 429 and 403. For local HTTP collection, run `python collect.py` from a fresh checkout. It tries a metadata TAR before individual requests. A local Kubo node is preferable if the gateway is throttled.
