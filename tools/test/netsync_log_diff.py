"""Compare the bag2jp_netsync.log of both PCs of one online match, bar by bar.

Usage: py -3.13 tools/test/netsync_log_diff.py LOG_A LOG_B [--json OUT]

Per bar it reports each PC's close v-blank (relative to its "match N starts" line),
the clock offset between PCs, when the other PC's step arrived relative to the local
close (negative = early, positive = late), whether it was scored as a miss, the scores
each PC sent and any OUT OF SYNC line. The line formats come from
mods-src/bag2jp.feature.netsync/src/bag2jp_netsync.c (ns_gate_body, ns_net_poll,
ns_check_scores); only the last match in each log is used.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

RE_START = re.compile(r"^v(\d+) match (\d+) starts")
RE_MINE = re.compile(r"^v(\d+) bar (-?\d+) mine state (-?\d+) timing (-?\d+) result 0x([0-9a-f]+) "
                     r"score (-?\d+)/(-?\d+) check (-?\d+)/(-?\d+)/(-?\d+)/(-?\d+)")
RE_GOT = re.compile(r"^v(\d+) got step bar (-?\d+) state (-?\d+) timing (-?\d+) result 0x([0-9a-f]+)")
RE_MISS = re.compile(r"^v(\d+) bar (-?\d+): no step from the other PC, scored as a miss")
RE_HOLD = re.compile(r"^v(\d+) bar (-?\d+): holding the next bar")
RE_DESYNC = re.compile(r"^v(\d+) bar (-?\d+) OUT OF SYNC")


@dataclass
class Bar:
    close: int | None = None
    score: tuple[int, int] | None = None
    check: tuple[int, ...] | None = None
    got: int | None = None
    miss: bool = False
    held: bool = False
    desync: bool = False


@dataclass
class Side:
    start: int | None = None
    match: int | None = None
    bars: dict[int, Bar] = field(default_factory=dict)


def parse(lines) -> Side:
    side = Side()
    for raw in lines:
        line = raw.strip()
        if m := RE_START.match(line):
            side = Side(start=int(m[1]), match=int(m[2]))
            continue
        if side.start is None:
            continue
        rel = lambda v: int(v) - side.start  # noqa: E731
        if m := RE_MINE.match(line):
            b = side.bars.setdefault(int(m[2]), Bar())
            b.close = rel(m[1])
            b.score = (int(m[6]), int(m[7]))
            b.check = tuple(int(m[i]) for i in range(8, 12))
        elif m := RE_GOT.match(line):
            side.bars.setdefault(int(m[2]), Bar()).got = rel(m[1])
        elif m := RE_MISS.match(line):
            side.bars.setdefault(int(m[2]), Bar()).miss = True
        elif m := RE_HOLD.match(line):
            side.bars.setdefault(int(m[2]), Bar()).held = True
        elif m := RE_DESYNC.match(line):
            side.bars.setdefault(int(m[2]), Bar()).desync = True
    return side


def compare(a: Side, b: Side) -> dict:
    rows = []
    first_div = None
    for bar in sorted(set(a.bars) | set(b.bars)):
        x, y = a.bars.get(bar, Bar()), b.bars.get(bar, Bar())
        off = x.close - y.close if x.close is not None and y.close is not None else None
        row = {
            "bar": bar, "close_a": x.close, "close_b": y.close, "offset": off,
            "late_a": x.got - x.close if x.got is not None and x.close is not None else None,
            "late_b": y.got - y.close if y.got is not None and y.close is not None else None,
            "miss_a": x.miss, "miss_b": y.miss, "score_a": x.score, "score_b": y.score,
            "desync": x.desync or y.desync,
        }
        diverged = row["desync"] or (x.check is not None and y.check is not None and x.check != y.check)
        if diverged and first_div is None:
            first_div = bar
        rows.append(row)
    offs = [abs(r["offset"]) for r in rows if r["offset"] is not None]
    last_a = next((r["score_a"] for r in reversed(rows) if r["score_a"]), None)
    last_b = next((r["score_b"] for r in reversed(rows) if r["score_b"]), None)
    return {
        "match_a": a.match, "match_b": b.match, "bars": rows,
        "max_abs_offset": max(offs) if offs else None,
        "final_offset": next((r["offset"] for r in reversed(rows) if r["offset"] is not None), None),
        "misses_a": sum(r["miss_a"] for r in rows), "misses_b": sum(r["miss_b"] for r in rows),
        "desync_bars": [r["bar"] for r in rows if r["desync"]],
        "final_score_a": last_a, "final_score_b": last_b, "first_divergence": first_div,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("log_a", type=Path)
    ap.add_argument("log_b", type=Path)
    ap.add_argument("--json", type=Path)
    args = ap.parse_args(argv)
    read = lambda p: parse(p.read_text(encoding="utf-8", errors="replace").splitlines())  # noqa: E731
    rep = compare(read(args.log_a), read(args.log_b))
    if args.json:
        args.json.write_text(json.dumps(rep, indent=1), encoding="utf-8")
    s = {k: v for k, v in rep.items() if k != "bars"}
    print(json.dumps(s))
    return 0 if rep["match_a"] is not None and rep["match_b"] is not None else 2


if __name__ == "__main__":
    sys.exit(main())
