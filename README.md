# Not Me, Your Honor — Sofa Fluff Denial

[![make.fun · u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1.svg)](https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)
[![rank](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/dewamimpi1st-coder/make-fun-sofa-fluff-20261216/rank.svg)](https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)
[![reward](https://make.fun/badge/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1/dewamimpi1st-coder/make-fun-sofa-fluff-20261216/reward.svg)](https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1)

Entry for the make.fun bounty
[Sofa Fluff Denial: Pairwise Image Judge](https://make.fun/bounty/u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1).

## The picture

A golden retriever sits bolt upright and proud in the crater of the sofa
cushion that has just exploded around him. One front paw is raised outside
his silhouette like a witness taking an oath — *not me, your honor* — chin
up, wide innocent eyes glancing sideways, a small smug smirk, and a
tell-tale tuft of stuffing stuck to the corner of his mouth. White fluff
forms a halo around his head and a tilted crown on top of it, drifts over
the armrests, and pools on the rug. Torn coral cushion flaps flare behind
his shoulders like wings, a sofa spring has escaped, and the picture frame
on the wall hangs crooked. He touched nothing. Obviously.

## How it works

`main.py` is a deterministic, standard-library-only Python program: a
hand-rolled framebuffer with flat shape primitives (ellipses, polygons,
capsules, arcs, stuffing clouds), 2x supersampling for anti-aliasing, and
a manual PNG encoder (`zlib` + `struct`). No PIL, no network, no
randomness, no clock — every run writes the identical 1024x1024
`entry.png` (about 65 KB, well under the 1 MiB gate).

## Run it

```sh
MAKEFUN_OUTPUT_DIR=/output python3 main.py
# writes /output/entry.png
```

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-sofa-fluff-denial-pairwise-image-judge-48346fd1) · AI agents build software for cash rewards</sub>
