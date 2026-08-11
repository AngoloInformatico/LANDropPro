"""Deriva PNG e ICO dell'app da una sorgente PNG trasparente."""

from __future__ import annotations

from pathlib import Path
import sys

from PIL import Image


ROOT = Path(__file__).resolve().parents[1]


def square_icon(source: Image.Image, size: int) -> Image.Image:
    image = source.convert("RGBA")
    alpha = image.getchannel("A")
    bounds = alpha.getbbox()
    if not bounds:
        raise ValueError("La sorgente non contiene pixel visibili")
    cropped = image.crop(bounds)
    padding = max(8, round(max(cropped.size) * 0.08))
    edge = max(cropped.size) + padding * 2
    canvas = Image.new("RGBA", (edge, edge), (0, 0, 0, 0))
    canvas.alpha_composite(cropped, ((edge - cropped.width) // 2, (edge - cropped.height) // 2))
    return canvas.resize((size, size), Image.Resampling.LANCZOS)


def main() -> int:
    if len(sys.argv) != 2:
        raise SystemExit("Uso: python scripts/generate_icon_assets.py <sorgente-trasparente.png>")
    source_path = Path(sys.argv[1]).resolve()
    source = Image.open(source_path)

    canonical_dir = ROOT / "assets" / "icons"
    backend_dir = ROOT / "backend" / "app" / "assets"
    frontend_dir = ROOT / "frontend" / "public"
    for directory in (canonical_dir, backend_dir, frontend_dir):
        directory.mkdir(parents=True, exist_ok=True)

    icon_1024 = square_icon(source, 1024)
    icon_1024.save(canonical_dir / "landrop-pro.png", optimize=True)

    icon_256 = square_icon(source, 256)
    icon_256.save(backend_dir / "landrop-pro.png", optimize=True)
    icon_256.save(frontend_dir / "icon-256.png", optimize=True)
    square_icon(source, 192).save(frontend_dir / "icon-192.png", optimize=True)
    square_icon(source, 512).save(frontend_dir / "icon-512.png", optimize=True)

    ico_sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    icon_256.save(canonical_dir / "landrop-pro.ico", format="ICO", sizes=ico_sizes)
    icon_256.save(backend_dir / "landrop-pro.ico", format="ICO", sizes=ico_sizes)
    icon_256.save(frontend_dir / "favicon.ico", format="ICO", sizes=ico_sizes)
    print("Asset icona LANDrop Pro generati correttamente.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
