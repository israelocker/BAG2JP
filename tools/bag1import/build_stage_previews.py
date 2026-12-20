"""Rebuild stage thumbnails from original menu TIMs, never fabricated artwork.

ST_SEL member numbering differs by region; it is not 23 + stage id.
Heat/Strike retain their verified USA mappings. Frida's painting studio is
USA member 24 / JP member 21, with identical native TIM bytes.
"""
import argparse
import hashlib
import logging
from pathlib import Path
import sys
import tempfile

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[2]
SOURCE_SIZE = (154, 64)
OUTPUT_SIZE = (186, 60)
# Native asset facts, not configurable host settings. Unknown mappings fail closed.
STAGES = {
    "heat": {"bag1": {"usa": 23}, "bag2": 29},
    "strike": {"bag1": {"usa": 25}, "bag2": 30},
    "frida": {"bag1": {"usa": 24, "jp": 21}, "bag2": None},
    "shorty": {"bag1": {"usa": 28}, "bag2": None},  # Candy fair; owner confirmed 26 is Ham, 27 Kelly.
}
FRIDA_TIM_SHA256 = "1bb86dcaff99c7ed1570c0690a4c386d89e03d7273a3e25b0e8b68fb3e7f3ede"
SELECTOR_SHA256 = {
    "usa": "69ac4879d50eb6efdd66c0cd6426a9992431855d20fe8c5d0da06afefcadac86",
    "jp": "8eb4d84c5129ac5a24742f2227324ce9d6570063a2b0eebdd20fba4333870a33",
}
LOGGER = logging.getLogger(__name__)


def main(argv: list[str] | None = None) -> int:
    """Build requested profiles from CLI/config paths; return zero on success."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--asset-tools", type=Path, help="default: tools.psx_asset_tools")
    parser.add_argument("--bag1", type=Path, help="override regional ST_SEL.BPE input")
    parser.add_argument("--region", choices=("usa", "jp"), default="usa")
    parser.add_argument("--bag2", type=Path, help="override BAG2 system/015 content directory")
    parser.add_argument("--out", type=Path,
                        default=ROOT / "mods-src/bag2jp.feature.bag1-content/1.0.0/popup_assets")
    parser.add_argument("--stage", choices=sorted(STAGES), action="append")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    names = args.stage or ["heat", "strike"]  # Preserve the original default output set.
    for name in names:
        if args.region not in STAGES[name]["bag1"]:
            parser.error(f"Unverified {args.region} member mapping for {name}")
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from host_inputs import input_path, project_label

    asset_tools = args.asset_tools or input_path("tools.psx_asset_tools")
    input_key = (f"inputs.bag1_{args.region}_extraction" if "frida" in names
                 else "inputs.bag1_disc_files")
    source = args.bag1 or input_path(input_key) / "DFS1/ST_SEL.BPE"
    sys.path.insert(0, str(asset_tools))
    from psxassets import bpe, containers, tim

    source_bytes = source.read_bytes()
    source_hash = hashlib.sha256(source_bytes).hexdigest()
    if "frida" in names and source_hash != SELECTOR_SHA256[args.region]:
        parser.error(f"ST_SEL provenance mismatch for {args.region}: {source_hash}")
    raw = bpe.decode(source_bytes)
    if not containers.is_archive(raw):
        parser.error("BAG1 stage selector is not a DFS archive")
    entries = containers.parse_archive(raw)
    # Validate all inputs before creating the destination or replacing any image.
    previews = {}
    with tempfile.TemporaryDirectory() as scratch:
        for name in names:
            profile = STAGES[name]
            member = profile["bag1"][args.region]
            off, size = entries[member]
            data = raw[off:off + size]
            tim_hash = hashlib.sha256(data).hexdigest()
            if name == "frida" and tim_hash != FRIDA_TIM_SHA256:
                parser.error("Frida TIM provenance mismatch")
            if not tim.is_tim(data):
                parser.error(f"BAG1 {name} thumbnail is not TIM")
            preview = Path(scratch) / f"{name}.png"
            tim.to_png(data, preview)
            with Image.open(preview) as decoded:
                image = decoded.convert("RGB")
            if image.size != SOURCE_SIZE:
                parser.error(f"Unexpected BAG1 thumbnail layout: {image.size}")
            previews[f"{name}_bag1.png"] = ImageOps.fit(image, OUTPUT_SIZE, Image.Resampling.LANCZOS)
            LOGGER.info("%s region=%s source=%s source_sha256=%s member=%d offset=%d size=%d tim_sha256=%s",
                        name, args.region, project_label(source), source_hash, member, off, size, tim_hash)
            if profile["bag2"] is not None:
                bag2 = args.bag2 or input_path("inputs.bag2jp_assets") / "archive/system/015.bpe/content"
                with Image.open(bag2 / f"{profile['bag2']:03d}.png") as decoded:
                    image = decoded.convert("RGB")
                if image.size != OUTPUT_SIZE:
                    parser.error("Unexpected BAG2 thumbnail layout")
                previews[f"{name}_bag2.png"] = image
        args.out.mkdir(parents=True, exist_ok=True)
        for filename, image in previews.items():
            output = args.out / filename
            image.save(output)
            LOGGER.info("%s %s sha256=%s", filename, image.size,
                        hashlib.sha256(output.read_bytes()).hexdigest())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
