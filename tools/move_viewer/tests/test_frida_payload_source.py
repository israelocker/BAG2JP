"""Frida must resolve through the same payload reader as other BAG1 variants."""
import hashlib
import json
from pathlib import Path
import struct
import tempfile
import unittest

from tools.move_viewer import bank_source


class FridaPayloadSourceTests(unittest.TestCase):
    def test_frida_payload_hash_is_checked_before_decoding(self) -> None:
        """A recognized Frida source must not silently fall back on corrupt data."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'payload').mkdir()
            payload = b'not a bank'
            (root / 'payload/bag1_alt.bin').write_bytes(payload)
            (root / 'alt_report.json').write_text(json.dumps({
                'payload_sha256': hashlib.sha256(payload + b'x').hexdigest(),
                'rows': [],
            }), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'sha256 differs'):
                bank_source.variant_source(root, 'frida')

    def test_frida_report_bounds_are_checked(self) -> None:
        """Frida entries are subject to the shared report-bound guard."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'payload').mkdir()
            payload = b'DFS_' + struct.pack('<I', 0)
            (root / 'payload/bag1_alt.bin').write_bytes(payload)
            (root / 'alt_report.json').write_text(json.dumps({
                'payload_sha256': hashlib.sha256(payload).hexdigest(),
                'rows': [{'entry': 93, 'chr': 2, 'kind': 0,
                          'alt_off': 0, 'alt_size': len(payload) + 1}],
            }), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'entry outside payload'):
                bank_source.variant_source(root, 'frida')
