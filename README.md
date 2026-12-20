# Corrupted Engine

[Open Recovery Lab](https://lazyfrank.github.io/corrupted-engine/) · [Deployment history](https://github.com/LazyFrank/corrupted-engine/actions/workflows/pages.yml)

The dashboard rebuilds from committed measurements on main. Run `python dashboard/build.py` from the project root to generate `_site/index.html`. Only that file is published. Keep private data out of the generated page and leave the Pages source set to GitHub Actions.

All 1,420 numbered records were retrieved through a temporary Kubo node in [run 5](https://github.com/LazyFrank/corrupted-engine/actions/runs/50658891067). The [compact collection index](data/collection.json) contains each ID, IPFS image URI and 16 traits. All 1,420 image URIs are distinct. The [inventory](data/inventory.json) includes every value and count. These counts describe metadata. Image availability and independent reusability require separate tests.

## Reproduce the analysis offline

Install the dependencies below, then run `python compare.py` from the repository root to expand the index and write two comparison lists in work/. No gateway or wallet is needed.

| Matching rule | Pairs |
| --- | ---: |
| One visual substitution with matching background | 241 |
| Same rule allowing different backgrounds, including the 241 above | 420 |

The strict set contains 175 head, 42 eye, 21 mouth, one beard, one earring and one smoke pair. Rarity and trait count are excluded. For example, #14 and #75 differ by Top Hat versus Hoodie. Only two strict comparisons have an absent accessory baseline. Those are #1390 vs #617 for Earring and #960 vs #225 for Cigarette. Run `python engine.py plan` after compare.py to reproduce the baseline shortlist.

The **Measure matched animation pairs** workflow samples just those four GIFs through an ephemeral node. It stores timing, hashes and median difference maps as temporary diagnostics. Source GIFs remain outside Git and the artifacts. No contract has been deployed.

## First extraction results

[Run 7](https://github.com/LazyFrank/corrupted-engine/actions/runs/50659531185) decoded four 960 × 960 GIFs. Each had 16 frames at 50 ms per frame, giving a 0.8 second loop. Both pairs aligned at phase zero. The [measurements](data/pilot/results.json) record source hashes, crop bounds and phase scores.

| Earring | Cigarette |
| --- | --- |
| ![Earring patch frames](data/pilot/patch-1390.png) | ![Cigarette patch frames](data/pilot/patch-960.png) |
| [Median difference](data/pilot/difference-1390-617.png) | [Median difference](data/pilot/difference-960-225.png) |

These 4 × 4 sheets are experimental. The earring includes some edge and hair pixels. The cigarette includes jaw fragments and excludes the drifting smoke plume. Differences in line placement, grain and color fringes remain across the rest of each pair. The crops and thresholds were selected for these pairs. Validate against another compatible character before reuse.

After setup, expand the two sheets locally with these commands. Output folders must be new.

```sh
python unpack.py data/pilot 1390 work/earring
python unpack.py data/pilot 960 work/cigarette
```

## Setup

Python 3.10+; Windows PowerShell, macOS or Linux.

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python compare.py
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

The tests check the actual metadata index and use synthetic animations to validate phase alignment, metadata matching, rejection of confounds, patch persistence and exact re-composition on a known toy case. Next, test a real extraction against a held-out example of the same trait, review all animation frames and alpha edges, and characterize frame timing, global grain and displacement. Develop separate base/body and effects models before supporting arbitrary trait recombination. Confirm documented CC0 dedication and relevant rights before releasing reconstructed art.

IPFS is content-addressed but does not guarantee permanent availability; data can disappear if no node continues serving it. The user's current no-mirror preference is honored. A future preservation plan can use remote pinning without a bulk local art copy, if desired.

## GitHub Actions

Run **Index collection metadata** from Actions. A push to main changing the workflow or collector also triggers a run. The runner uses the official Kubo container with a GitHub release fallback, starts an ephemeral IPFS node, retrieves only the metadata directory and imports its numbered records. The JSON index, inventory, and ranked experiments are retained as a GitHub artifact for seven days. Check the indexed count before using any partial result.

The first public gateway run received HTTP 429 and 403. For local HTTP collection, run `python collect.py` from a fresh checkout. It tries a metadata TAR before individual requests. A local Kubo node is preferable if the gateway is throttled.
