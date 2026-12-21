# Raw Data Formats - KIMORE and UI-PRMD

> Every claim below is backed by the literal output of `scripts/inspect_raw.py`,
> pasted directly beneath it, per PROMPT-005. Earlier versions of this doc were
> written from interactive inspection rather than a checked-in script; this
> version supersedes those and corrects one discrepancy found in the process
> (see "KIMORE metadata line" below).

## Provenance (read this first)

Both datasets were obtained via a third-party mirror published alongside the
**EGCN** paper's code repo (github.com/bruceyo/EGCN), **not** the official
univpm.it / uidaho.edu raw releases - both official sources returned `403
Forbidden` at time of acquisition (see PROMPT-004's report / `scripts/fetch_data.py`
for the acquisition-check output). This matters because:
- KIMORE's official release ships joint-position CSVs + RGB-D video.
- UI-PRMD's official release ships separate per-frame Position/Angle `.txt` files,
  **plus a simultaneously-captured Vicon optical stream** (Proposal Section III-B).

**LIMITATION:** the mirrored data used in this project does NOT include UI-PRMD's
Vicon stream — only the Kinect-derived `.skeleton` format survived the third-party
conversion. This is a data-availability limitation, not an inspection oversight.
`scripts/inspect_raw.py` confirms this directly: only one `.skeleton` file exists
per UI-PRMD sequence, with no separate Vicon file alongside it.

## Script output — KIMORE sample (`G001S001E002R001.skeleton`)

**Confirmed:**
- Joint count: **25** — matches Proposal Table II exactly.
- x, y, z: meters, Kinect camera space (values roughly -1 to 3, consistent with real-world scale).
- trackingState: `1.0`/`2.0` — Kinect SDK Inferred(1)/Tracked(2) enum.
- qx, qy, qz, qw: all bounded within [-1, 1], consistent with unit-quaternion components (bone orientation).

**DISCREPANCY FOUND (not silently corrected):** the metadata line's last field is `2`,
not a repeat of `body_count` (`1`) as an earlier version of this doc assumed. The
"body_count_repeat" label was an unverified guess. More likely candidate: a
body-engagement or tracking-state enum value (Kinect SDK's `TrackingState` for the
whole skeleton, separate from the per-joint `trackingState` field) — **this is
itself an unconfirmed guess, flagged as an open item below, not a fact.**

## Script output — UI-PRMD sample (`A01S01E02C01.skeleton`)

**Confirmed:**
- Joint count: **22** — matches Proposal Table II exactly.
- x, y, z: first 3D triplet, larger scale than KIMORE's (tens/hundreds vs. ~1-3) —
  confirms these need explicit unit handling in P3 normalization, cannot assume
  the same units as KIMORE.
- Metadata line is **10 fields**, not 9 (corrected earlier in this project after
  a validator bug traced to this exact miscount — see PROMPT-006 report).

**Still unconfirmed, but with new supporting evidence:**
- a, b, c: range is roughly ±60 to ±146 — **plausible for Euler angles in degrees**
  (max possible ±180), lending mild circumstantial support to the "these are
  angles" hypothesis from UI-PRMD's official Position+Angle file split. Still
  **not verified against source code** — do not encode a specific angle-axis
  convention into preprocessing until confirmed.
- x2, y2, z2: numerically close to (x, y, z) on the ranges above (e.g. z and z2
  both cluster in the -255-ish region) — still consistent with a parent-joint
  position forming an implicit bone vector, still unconfirmed.

## Open items before this doc can be considered complete

1. Confirm UI-PRMD's `a,b,c` (Euler angle hypothesis, now weakly supported by
   range) and `x2,y2,z2` fields — check the EGCN repo's own data-loading code.
2. Confirm KIMORE's metadata trailing field (`2` in the sample above) — not
   body_count-repeat as previously assumed; candidate guess is a whole-skeleton
   tracking-state enum, unconfirmed.
3. Confirm whether UI-PRMD's `C01`/`C02` filename suffix is the correct/incorrect
   label, repetition index, or camera ID.
4. Resolve the 2,806-vs-353 KIMORE and 1,326-vs-1,000 UI-PRMD count discrepancies
   (see PROMPT-004 report) — check the EGCN repo's segmentation script/metadata.
5. UI-PRMD Vicon stream is absent from the mirrored data entirely (see Provenance
   section) — if the cross-dataset ablation in Proposal Section III-B (Kinect vs.
   Vicon fidelity comparison) is still wanted, this is a **DECISION REQUIRED**:
   either source the official UI-PRMD release for the Vicon files, or drop that
   ablation from scope.


---

## Supplementary sources — Official UI-PRMD Vicon/Kinect + UL-RED (Task P1.4)

> Added via `scripts/inspect_supplementary.py` and `scripts/build_manifest_supplementary.py`.
> These are supplementary sources per `implementation.md` Task P1.4 — non-blocking,
> does not replace the core P1.1/P1.2 mirror data documented above.

### Official UI-PRMD — Vicon (`m01_s01_e01_positions.txt` / `_angles.txt`)

**Confirmed:** 39-joint Vicon layout, Position and Angle stored as separate files,
millimeter-scale positions, degree-scale angles.

**This formally closes the prior open item "UI-PRMD Vicon stream absent"** — real
Vicon data is now on disk and inspected directly, not assumed from the official page's
description alone.

### Official UI-PRMD — Kinect (same file naming, different folder)

**New evidence on an old open item:** the third-party mirror's UI-PRMD `.skeleton`
files have 9 fields per joint (`x,y,z,a,b,c,x2,y2,z2`). This official release
confirms Position (`x,y,z`) and Angle (`a,b,c`) really are stored as two separate
3-field-per-joint streams — consistent with the mirror's first six fields being a
concatenation of the two. **This still does NOT explain the mirror's trailing
`x2,y2,z2` fields** — no official file inspected so far has a third triplet.
That remains a genuinely open, unconfirmed question.

### DISCREPANCY (not silently explained away): Vicon file count vs. Kinect

The official page notes ONE specific known-missing Vicon file (`m03_s03`, inline
lunge, subject 3) — that accounts for at most 2 files (one positions + one angles),
not the full 22-file gap observed. **Cause of the remaining discrepancy is unconfirmed**
— flagged as an open item, not assumed to be fully explained by the one documented
gap.

### UL-RED — skeleton definition (`S01.asf`)

**Confirmed:** genuine Acclaim Skeleton File format, defines a bone hierarchy once
per subject (not per-frame) — structurally different from KIMORE/UI-PRMD's per-frame
`.skeleton` grammar.

### UL-RED — motion data (`ArmRaiseR1S01.amc`)

**Confirmed:** AMC's frame structure (integer header line, followed by per-bone
lines) as parsed. **NOT assumed universal:** AMC's format technically allows a
different number of values per bone depending on that bone's declared
degrees-of-freedom in the paired `.asf` file — this sample happened to show 3
values for every one of its 18 bones, but this was checked on only one file/one
exercise. A full parser (needed only when UL-RED harmonization work actually
begins, per Task P1.4's scope) must read the `.asf` and `.amc` together, not
assume a fixed width from this one sample.

**Minor unconfirmed detail:** `.asf` reports ~17 bones via a rough text-count
heuristic, while this `.amc` frame has 18 bone lines — the 1-bone difference is
unexplained (possibly the root bone is counted differently between the two file
sections) and not investigated further, since it doesn't block P1.4's scope.

## Updated open items (supersedes the numbered list above for these two)

1. ~~UI-PRMD Vicon stream absent~~ — **CLOSED**, official Vicon data acquired and
   inspected (see above).
2. UI-PRMD mirror's `x2,y2,z2` fields — still unconfirmed even with the new Kinect
   Position/Angle evidence above; needs the EGCN repo's parser code or an official
   README, neither checked yet.
3. Vicon-vs-Kinect file count discrepancy (2,178 vs. 2,200) — only partially
   explained by the one documented missing file; remainder unconfirmed.
4. UL-RED AMC per-bone DOF count — confirmed as 3-per-bone on one sample file only,
   not verified as universal across all bones/exercises.
