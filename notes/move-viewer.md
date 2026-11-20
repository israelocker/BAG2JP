---
summary: Move viewer/editor (tools/move_viewer) state, motion reassignment and growth packages, evidence and limits.
updated: 2026-11-19
---
# Move viewer / editor

Plan and progress: `_work/move-viewer/gantt.md`. App: `py -3.13 tools/move_viewer/app.py`.

## F2 reassignment (WIP, not owner-accepted except copy take)
- Copy semantics: slot <- copy of an original motion (`swap_mod.py --copy`); take f2-copy-20261119a accepted, owner "si esta bien".
- Growth: the bank lives in place at the player base; struct follows align4(base+size).
  Measured budget only Heat P1 entry 95: 912 B (RAM dump heat-ramdump-20261119). P2 (96)
  and costume 4 (167/168) keep the stock bank when growing.
- A grown entry patches its 4-byte DF2 size field (disc_user 366592 + 8 + 8*entry + 4).
- Regional localization now owns only header bytes 366692..366693 (see
  `mods-src/bag2jp.localization.regional/1.0.0/PAYLOAD_README.txt`); both compose.
- Evidence: take f2-grow-20261119d (capture accepted, p99 12.7 ms; regional + grow enabled):
  WAIT req106 period 128 fr (stock 108) = grown 0x06. f2-grow-20261119c rejected (jitter 21.2 ms), kept.
  f2-grow-20261119b (regional off) stills `_work/move-viewer/f2/grow_sheet.png`.
- Not verified: frames of take d, translated logos visible with boot_logos=international, other characters' budgets.

## Goldfish 2026-11-19 (requested gpt-6.1-sol, answered DeepSeek V4.1 Flash Free): OK con cambios
Applied: removed `--header-sector` (unsafe: collided or leaked regional bytes); UI notes state P1 costume A only;
host test for the 4-byte size overlay; regional sparse script versioned (`tools/move_viewer/regional_sparse179.py`).
Pending: `--max-growth` not tied to GROWTH_BUDGET in CLI; `.bak` manifests inside version dirs; visual review of take d.

- 2026-11-20 budgets (RAM dumps, P1=P2): Heat 912, Strike 4388, Comet 15568, Shorty 1516, Bi-O 672 B; GROWTH_BUDGET updated. Goldfish (asked gpt-6.1-sol, answered DeepSeek V4.1 Flash Free) on 045a867: OK con cambios; applied ValueError + argparse error, --max-growth only with --copy, tests moved to test_swap_mod. Not done: per-entry budgets (P1/P2 measured equal).
- 2026-11-20 full roster: harness `versus_session.py --action explore [--explore-seed]` mapped the select grid (18 ids, mask 3FFFF, 56 edges; runs roster-explore-20261120b/c, 54 stills reviewed, calibration accepted; `accept_versus_calibration.py` now requires one still per edge). Budgets (one side measured each, applied to both costume-A entries): Tsutomu 8268, Kelly 68, Pander 6132, Kitty-N 5424, Hiro 41052 (matches earlier Ghidra estimate), Capoeira 0, Robo-Z 11316, Columbo 94708, Sushi Boy 33756, Chichi&Sally 37684, Michael Doi 43108, McLoad 12280, Hustle Kong 1192 B; Heat P2 re-measured 912. Kelly/Capoeira effectively no growth. Not verified: second side for these 13; costume 4 entries.

