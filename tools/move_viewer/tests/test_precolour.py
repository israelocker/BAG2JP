"""Tests for raw GTV1 pre-colour parsing and NodeLighting extraction."""
from pathlib import Path
import struct
import unittest

from tools.move_viewer.gte_lighting import NodeLighting
from tools.move_viewer.precolour import (
    PrecolourRecord,
    parse_precolour,
    records_for_frame,
    to_node_lighting,
)


def _pack_matrix(rows: tuple[tuple[int, int, int], ...]) -> tuple[int, ...]:
    flat = [v & 0xFFFF for row in rows for v in row]
    return (
        flat[0] | (flat[1] << 16),
        flat[2] | (flat[3] << 16),
        flat[4] | (flat[5] << 16),
        flat[6] | (flat[7] << 16),
        flat[8],
    )


def _make_record(frame: int = 12452, ra: int = 0x8008E818, magic: int = 0x31565447,
                 light=((4096, 0, 0), (0, 4096, 0), (0, 0, 4096)),
                 colour=((4096, 0, 0), (0, 4096, 0), (0, 0, 4096)),
                 bk=(2048, 2048, 2048), fc=(0, 0, 0), ir0: int = 0) -> bytes:
    gpr = [0] * 32
    gte_data = [0] * 32
    gte_data[8] = ir0 & 0xFFFF
    gte_ctrl = [0] * 32
    gte_ctrl[8:13] = _pack_matrix(light)
    gte_ctrl[13:16] = [v & 0xFFFFFFFF for v in bk]
    gte_ctrl[16:21] = _pack_matrix(colour)
    gte_ctrl[21:24] = [v & 0xFFFFFFFF for v in fc]
    return struct.pack('<99I', magic, frame, ra, *gpr, *gte_data, *gte_ctrl)


class PrecolourTest(unittest.TestCase):
    def test_roundtrip_and_node_lighting_conversion(self) -> None:
        light = ((4096, -128, 64), (0, 2048, -512), (100, -200, 4096))
        colour = ((3000, 0, 0), (0, 3500, 0), (0, 0, 4000))
        bk = (2928, 2880, 3072)
        fc = (-16, 32, 64)
        raw = _make_record(frame=12452, light=light, colour=colour, bk=bk, fc=fc, ir0=256)
        records = parse_precolour(raw + _make_record(frame=12453))
        self.assertEqual(len(records), 2)
        self.assertEqual(records[0].frame, 12452)
        self.assertEqual(records[1].frame, 12453)

        lighting = to_node_lighting(records[0])
        self.assertIsInstance(lighting, NodeLighting)
        self.assertEqual(lighting.light, light)
        self.assertEqual(lighting.colour, colour)
        self.assertEqual(lighting.background, bk)
        self.assertEqual(lighting.far, fc)
        self.assertEqual(lighting.ir0, 256)
        rgb = lighting.shade((4096, 0, 0), (128, 128, 128))
        self.assertEqual(len(rgb), 3)
        self.assertTrue(all(0 <= c <= 255 for c in rgb))

    def test_rejects_mutable_empty_partial_bad_magic_and_bad_ra(self) -> None:
        valid = _make_record()
        with self.assertRaises(ValueError):
            parse_precolour(bytearray(valid))  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            parse_precolour(memoryview(valid))  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            parse_precolour(b'')
        with self.assertRaises(ValueError):
            parse_precolour(valid[:-4])
        with self.assertRaises(ValueError):
            parse_precolour(_make_record(magic=0x32564850))
        with self.assertRaises(ValueError):
            parse_precolour(_make_record(ra=0x8008E81C))

    def test_records_for_frame_preserves_order_and_rejects_missing(self) -> None:
        raw = _make_record(frame=10, ir0=1) + _make_record(frame=11, ir0=2) + _make_record(frame=10, ir0=3)
        records = parse_precolour(raw)
        f10 = records_for_frame(records, 10)
        self.assertEqual([r.gte_data[8] for r in f10], [1, 3])
        with self.assertRaises(ValueError):
            records_for_frame(records, 99)

    def test_to_node_lighting_rejects_out_of_range_ir0_and_bad_type(self) -> None:
        bad_ir0 = parse_precolour(_make_record(ir0=4097))[0]
        with self.assertRaises(ValueError):
            to_node_lighting(bad_ir0)
        neg_ir0 = parse_precolour(_make_record(ir0=-1))[0]
        with self.assertRaises(ValueError):
            to_node_lighting(neg_ir0)
        with self.assertRaises(ValueError):
            to_node_lighting(object())  # type: ignore[arg-type]

    def test_diagnostic_precolour_k_stream_if_present(self) -> None:
        repo_root = Path(__file__).resolve().parents[3]
        path = (
            repo_root
            / '_work'
            / 'versus-runs'
            / '20261125T133048268139Z-viewer-e-online-precolour-k-vs'
            / 'bag2jp_precolour_12452.v1.bin'
        )
        if not path.is_file():
            self.skipTest('diagnostic precolour-k capture absent')
        # Validate first 60 records (first frame + start of second) quickly.
        records = parse_precolour(path.read_bytes()[:396 * 60])
        self.assertEqual(len(records), 60)
        self.assertEqual(records[0].frame, 12452)
        lighting = to_node_lighting(records[0])
        self.assertEqual(lighting.background, (2928, 2880, 3072))
        self.assertEqual(lighting.far, (0, 0, 0))
        rgb = lighting.shade((0, 0, 4096), (128, 128, 128))
        self.assertEqual(len(rgb), 3)


if __name__ == '__main__':
    unittest.main()
