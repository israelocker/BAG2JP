"""Phase 3 step 3 measurement: synthetic 'early' overlay capture (image only,
optional seeds) from a RAM dump, to see what compile_overlays.py root
enrichment covers without observed PCs.
usage: early_capture.py <ram.bin> <out.json> <load_hex> <size_hex> [seed_hex ...]"""
import base64, json, sys

ram, out, load, size = sys.argv[1], sys.argv[2], int(sys.argv[3], 16), int(sys.argv[4], 16)
seeds = [f"0x{int(s, 16):08X}" for s in sys.argv[5:]]
data = open(ram, "rb").read()
off = load & 0x7FFFFF
img = data[off:off + size + 4]  # + guard word
cap = {"schema": "psxrecomp overlay capture v3", "load_addr": f"0x{load:08X}", "size": size + 4,
       "guard_bytes": 4, "bytes_b64": base64.b64encode(img).decode(), "executed_pcs": seeds,
       "dispatch_entry_pcs": seeds, "dispatch_entry_segments": {"kuseg": [], "kseg0": seeds, "kseg1": []},
       "function_entry_pcs": [], "seeds": seeds}
json.dump([cap], open(out, "w"))
print(out, len(img), "bytes", len(seeds), "seeds")
