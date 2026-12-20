# Animated trait studio

Run `npm ci` here, then `node make.cjs` to bundle the local-only page as index.html. The site serves this bundle at /studio/. A build needs no artwork downloads.

The nine original robot sequences are drawn in library.js on a shared 48 × 48 grid. Head, eyes and mouth each have three options. The shell is static source art with procedural distortion. Choose **Save trait library** to export all 144 transparent PNG frames, the shell and the three current token stacks. All combinations can reuse the same PNG paths.

A ZIP must contain collection.json at its root. Use a tokens array with unique string IDs. Each layers array runs back to front. An entry can be a PNG filename, an object with file, or an object with frames listing exactly 16 aligned PNGs. Optional x and y move the whole layer in source pixels from −32 to +32. The offset field advances playback by 0–15 frames. Set lock to true to bypass procedural distortion on that layer. Trait motion continues when locked. Supply 1–32 tokens with 16–512 px square PNGs of equal dimensions. The expanded ZIP limit is 64 MB and total source area is capped at 16 million pixels.

Exports render the final view at 384 × 384 with one shared palette per token and 50 ms per frame. Save the source art separately. Loading recipe.json applies the global preset only. For edited custom stacks copy the recipe's tokens into collection.json alongside the original PNGs.

The optional pilot ZIP requires ../lab/patch-1390.png and ../lab/patch-960.png relative to the hosted studio. Copy these two pilot sheets from data/pilot when deploying. The browser downsamples the isolated crops on aligned 240 px plates for testing. They retain donor fragments and are not cleaned production assets.
