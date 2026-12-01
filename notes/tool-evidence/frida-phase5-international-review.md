# 2026-11-30 — bounded International f media trial

Purpose: independent review of finalized International f without launching/deploying or interfering with ending ownership. Outcome: **useful, partial**; no Phase5 acceptance. Exact findings and remaining cases: `_work/frida/phase5/international-media-review.md/json`.

- Skills loaded: bag2-game-recording, ffmpeg-skill, team-orchestration-opencode. Reused125 existing frame extractions/five downscaled chronological sheets rather than duplicating capture/extraction.
- Command: `py -3.13 .agents/skills/ffmpeg-skill/scripts/probe.py _work/recordings/frida-phase5-fresh-resume-f-international/owner.mp4 --json-brief` exited0:377.883991s,H2641920x1080,AAC44100 stereo, average37.166fps/VFR suspected. Script version not independently queried. Tool-reported numbers; no subjective acceptance.
- Python3.13 hashlib.file_digest verified owner/review/raw/events against original manifest; all four match. Input manifest SHA2565846c93b44eab284f9ce9355910883792174537bac4959dd0f4521aa59bc49d7. Integrity is independent of visual acceptance.
- Ghidra MCP `get_program_info()` confirmed SLPM_862.19 PSX LE32 SHA256ea5a166863f1b52782107680270f3879a8f069b1c0df6029b1db164087851efe; `read_memory(address=0x8005141C,length=16)` bytes941154241437d44907100b1108120b13. Current bytes do not reconfirm historical four-word threshold claim: discrepancy recorded, no live-overlay inference. No Ghidra launch/install/modification performed.
- Dedicated glob `_work/frida/**/*content*.log` found ending archive only; grep phase5 logs literal International filename found no matches. Missing provenance retained, not a no-playback verdict. No redundant/nonunique template comparison executed.
- Git status checked; unrelated prior modifications preserved. Preflight/build/recording skipped intentionally: finalized-evidence-only scope, no executable changes. No local-model/GPU work necessary; no duplicate capture/restore/finalize.
- Wall time/manual savings not measured; no claimed savings. No failed tool calls in this bounded trial. Next: lead consumes report and resolves remaining cases; no install/source changes authorized to this reviewer.
