"""Read raw GTV1 pre-colour captures and extract explicit per-node GTE lighting.

Native contract: mods-src/bag2jp.debug.anim-trace/bag2jp_anim_trace.c (at_pre_colour).
Each record is 99 little-endian 32-bit words (396 bytes):
  word 0:      magic 0x31565447 ('GTV1')
  word 1:      actual trace frame
  word 2:      return address (expected 0x8008E818)
  words 3..34: gpr[0..31]
  words 35..66: gte_data[0..31]
  words 67..98: gte_ctrl[0..31]

Raw state only: no actor/node identity or session provenance is inferred here.
"""
from dataclasses import dataclass
import struct

from .gte_lighting import NodeLighting


_MAGIC = 0x31565447
_EXPECTED_RA = 0x8008E818
_RECORD = struct.Struct('<99I')
_RECORD_BYTES = _RECORD.size


@dataclass(frozen=True)
class PrecolourRecord:
    """One raw GTV1 node invocation; preserves exact call order without inferring identity."""

    frame: int
    return_address: int
    gpr: tuple[int, ...]
    gte_data: tuple[int, ...]
    gte_ctrl: tuple[int, ...]


def _s16(value: int) -> int:
    value &= 0xFFFF
    return value - 0x10000 if value & 0x8000 else value


def _s32(value: int) -> int:
    value &= 0xFFFFFFFF
    return value - 0x100000000 if value & 0x80000000 else value


def _unpack_matrix(words: tuple[int, ...]) -> tuple[tuple[int, int, int], ...]:
    """Unpack 5 packed PSX GTE control words into a 3x3 signed 16-bit matrix."""
    w0, w1, w2, w3, w4 = words
    return (
        (_s16(w0), _s16(w0 >> 16), _s16(w1)),
        (_s16(w1 >> 16), _s16(w2), _s16(w2 >> 16)),
        (_s16(w3), _s16(w3 >> 16), _s16(w4)),
    )


def parse_precolour(data: bytes) -> tuple[PrecolourRecord, ...]:
    """Return records from complete GTV1 bytes, preserving call order.

    Raise ValueError for non-bytes/empty/incomplete data, bad magic, or
    unexpected return address. Establishes no session provenance.
    """
    if type(data) is not bytes:
        raise ValueError('GTV1 input must be immutable bytes')
    if not data or len(data) % _RECORD_BYTES:
        raise ValueError('GTV1 data must contain complete nonempty 396-byte records')
    records = []
    for offset in range(0, len(data), _RECORD_BYTES):
        words = _RECORD.unpack_from(data, offset)
        magic, frame, ra = words[0], words[1], words[2]
        if magic != _MAGIC:
            raise ValueError(f'Invalid GTV1 magic at byte {offset}: {magic:#x}')
        if ra != _EXPECTED_RA:
            raise ValueError(f'Invalid GTV1 return address at byte {offset}: {ra:#x}')
        records.append(PrecolourRecord(
            frame=frame,
            return_address=ra,
            gpr=words[3:35],
            gte_data=words[35:67],
            gte_ctrl=words[67:99],
        ))
    return tuple(records)


def records_for_frame(records: tuple[PrecolourRecord, ...],
                      frame: int) -> tuple[PrecolourRecord, ...]:
    """Return all GTV1 records for one frame in their original call order."""
    matches = tuple(record for record in records if record.frame == frame)
    if not matches:
        raise ValueError(f'No GTV1 records found for frame {frame}')
    return matches


def to_node_lighting(record: PrecolourRecord) -> NodeLighting:
    """Convert one GTV1 record into explicit NodeLighting for gte_lighting.

    Reads LLM (ctrl[8..12]), BK (ctrl[13..15]), LCM (ctrl[16..20]),
    FC (ctrl[21..23]) and IR0 (data[8]). Raises ValueError if IR0 is outside
    the native 0..4096 depth-cue contract.
    """
    if not isinstance(record, PrecolourRecord):
        raise ValueError('Expected a PrecolourRecord')
    ctrl = record.gte_ctrl
    ir0 = _s16(record.gte_data[8])
    if not 0 <= ir0 <= 4096:
        raise ValueError(f'GTV1 IR0 out of 0..4096 contract: {ir0}')
    return NodeLighting(
        light=_unpack_matrix(ctrl[8:13]),
        colour=_unpack_matrix(ctrl[16:21]),
        background=(_s32(ctrl[13]), _s32(ctrl[14]), _s32(ctrl[15])),
        far=(_s32(ctrl[21]), _s32(ctrl[22]), _s32(ctrl[23])),
        ir0=ir0,
    )
