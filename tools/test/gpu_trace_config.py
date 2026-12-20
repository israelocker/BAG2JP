"""Explicit central-config to runtime argv bridge. Never launches or writes files."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from tools.workflow.project_config import (
    ConfigError, ProjectConfig, assert_write_target, load_config, require_values,
)

BUDGET_KEYS = ("gpu_trace.max_events", "gpu_trace.max_bytes", "gpu_trace.max_frames")
TRACE_LINE_BYTES = 2048  # JSONL v1 fixed producer bound, not an operational default.
STATE_WORDS = 37  # v1 gpu_diag_state protocol, including mask bits.
EVENT_DOMAINS = {
    "initial": "guest_gpu", "vblank": "guest_gpu", "gp0_packet": "guest_gpu",
    "polyline_word": "guest_gpu", "gp1": "guest_gpu", "discontinuity": "guest_gpu",
    "upload_begin": "physical_vram", "upload_end": "physical_vram",
    "wide_clear_margins": "synthetic_wide",
}


def _fixed_gp0_words(opcode: int) -> int:
    """Pinned gpu.c gp0_command_word_count protocol; polylines aren't packets."""
    if opcode < 0x20:
        return 3 if opcode == 0x02 else 1
    if opcode < 0x40:
        vertices = 4 if opcode & 8 else 3
        return 1 + vertices + vertices * bool(opcode & 4) + (vertices - 1) * bool(opcode & 0x10)
    if 0x40 <= opcode <= 0x47:
        return 3
    if 0x50 <= opcode <= 0x57:
        return 4
    if 0x60 <= opcode <= 0x7F:
        return (3 if (opcode & 0x18) == 0 else 2) + bool(opcode & 4)
    if 0x80 <= opcode <= 0x9F:
        return 4
    if 0xA0 <= opcode <= 0xDF:
        return 3
    if 0xE0 <= opcode <= 0xEF or opcode == 0xFF:
        return 1
    return 0


def build_argv(config: ProjectConfig, *, enabled: bool, output: Path | None) -> list[str]:
    """Return all-or-none diagnostic arguments, validating before any effects.

    Relative output names anchor to configured work_root, never the caller CWD.
    Runtime repeats numeric validation and uses exclusive creation; this
    read-only check is not claimed to eliminate filesystem races.
    """
    if not enabled:
        if output is not None:
            raise ConfigError("GPU trace output requires explicit opt-in")
        return []
    if output is None:
        raise ConfigError("GPU trace opt-in requires a fresh output path")
    budgets = require_values(config, BUDGET_KEYS)
    path = assert_write_target(config, output, role="work")
    if path.exists() or path.is_symlink() or not path.parent.is_dir():
        raise ConfigError("GPU trace requires a fresh file in an existing directory")
    for key, value in config.values.items():
        if isinstance(value, Path) and (key.startswith("inputs.") or key in (
                "paths.build_root", "paths.experimental_install")):
            if path == value or value in path.parents or path in value.parents:
                raise ConfigError(f"GPU trace output overlaps {key}")
    args = ["--gpu-trace-file", str(path)]
    for key, value in zip(BUDGET_KEYS, budgets):
        args.extend(["--gpu-trace-" + key.split(".")[1].replace("_", "-"), str(value)])
    return args


def verify_submission_trace(config: ProjectConfig, path: Path, *, close_ack: str | None) -> dict:
    """Check bounded stream integrity, never certify physical GPU allocation.

    Caller must bind the file and runtime-log acknowledgement to its recording
    manifest/EXE identity. Matching counts alone do not prove that provenance.
    Backend/direct producers are intentionally not certified by this format.
    """
    max_events, max_bytes, max_frames = require_values(config, BUDGET_KEYS)
    result = {"stream_complete": False, "allocation_complete": False,
              "uncovered": ["backend_direct_producers"], "reason": "invalid stream"}
    count = size = 0
    first_frame = last_frame = None
    header = footer = None
    upload = None
    in_polyline = False
    try:
        with Path(path).open("rb") as source:
            while True:
                raw = source.readline(TRACE_LINE_BYTES + 1)
                if not raw:
                    break
                size += len(raw)
                if size > max_bytes or len(raw) > TRACE_LINE_BYTES or not raw.endswith(b"\n"):
                    return result
                row = json.loads(raw)
                if not isinstance(row, dict) or footer is not None:
                    return result
                if header is None:
                    if (row.get("kind") != "header" or type(row.get("schema")) is not int or row["schema"] != 1
                            or row.get("semantics") != "guest_submission"
                            or row.get("allocation_complete") is not False
                            or row.get("uncovered") != ["backend_direct_producers"]):
                        return result
                    header = row
                    continue
                if row.get("kind") == "footer":
                    footer = row
                    continue
                count += 1
                frame = row.get("frame")
                words = row.get("words")
                kind = row.get("kind")
                if (not isinstance(kind, str) or kind not in EVENT_DOMAINS
                        or row.get("domain") != EVENT_DOMAINS[kind]
                        or count > max_events or type(row.get("seq")) is not int or row["seq"] != count
                        or type(frame) is not int or not 0 <= frame < 2**64
                        or not isinstance(words, list) or len(words) > 40
                        or type(row.get("count")) is not int or row["count"] != len(words)
                        or any(type(w) is not int or not 0 <= w < 2**32 for w in words)):
                    return result
                expected_words = {"initial": STATE_WORDS, "vblank": STATE_WORDS,
                    "gp1": 1, "polyline_word": 1, "discontinuity": 1,
                    "upload_begin": 5, "upload_end": 5, "wide_clear_margins": 5}.get(kind)
                if kind == "gp0_packet":
                    expected_words = _fixed_gp0_words(words[0] >> 24) if words else 0
                if not expected_words or len(words) != expected_words:
                    return result
                if kind == "gp1":
                    command = (words[0] >> 24) & 0x3F
                    if command > 8 and not 0x10 <= command <= 0x1F:
                        return result
                # A discontinuity row is itself proof that chronology is broken;
                # never accept it even if a spliced footer claims completeness.
                if kind == "discontinuity":
                    return result
                if kind == "initial" and (count != 1 or first_frame is not None):
                    return result
                if kind == "polyline_word":
                    if not in_polyline:
                        opcode = words[0] >> 24
                        if not (0x48 <= opcode <= 0x4F or 0x58 <= opcode <= 0x5F):
                            return result
                        in_polyline = True
                    elif (words[0] & 0xF000F000) == 0x50005000:
                        in_polyline = False
                if first_frame is None:
                    first_frame = frame
                    if row.get("kind") != "initial" or len(words) != STATE_WORDS:
                        return result
                if (last_frame is not None and frame < last_frame) or frame - first_frame >= max_frames:
                    return result
                last_frame = frame
                if row.get("kind") == "upload_begin":
                    if upload is not None or len(words) != 5:
                        return result
                    upload = words
                elif row.get("kind") == "upload_end":
                    if upload is None or words != upload:
                        return result
                    upload = None
    except (OSError, ValueError, UnicodeError, RecursionError):
        return result
    if header is None or footer is None or count == 0 or upload is not None or in_polyline:
        return result
    if (footer.get("complete") is not True or footer.get("allocation_complete") is not False
            or footer.get("requires_close_ack") is not True):
        return result
    for key, expected in (("attempted", count), ("written", count), ("dropped", 0), ("errors", 0)):
        if type(footer.get(key)) is not int or footer[key] != expected:
            return result
    expected_ack = (f"GPU_DIAG_CLOSE close_ok=1 complete=1 attempted={count} "
                    f"written={count} dropped=0 errors=0")
    if close_ack is None or close_ack.strip() != expected_ack:
        return result
    result.update(stream_complete=True, reason="ordered guest submissions only; backend producers uncovered")
    return result


def main() -> int:
    """Print a JSON argv array for the caller to pass without shell interpolation."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--enable", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        argv = build_argv(load_config(), enabled=args.enable, output=args.output)
    except ConfigError as exc:
        parser.error(str(exc))
    print(json.dumps(argv))  # Machine-readable protocol output, not logging.
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
