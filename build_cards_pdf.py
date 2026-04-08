#!/usr/bin/env python3
from pathlib import Path
import argparse
import re

from PIL import Image, ImageOps

DEFAULT_CARD_SCALE = 1.0  # 1.0 fills the whole cell, lower values make cards smaller.


def output_sort_key(path: Path):
    m = re.fullmatch(r"output(\d+)\.jpe?g", path.name.lower())
    return int(m.group(1)) if m else 10**9


def find_output_images(folder: Path):
    images = []
    for pattern in ("output*.jpeg", "output*.jpg"):
        images.extend(folder.glob(pattern))
    return sorted(images, key=output_sort_key)


def page_dimensions(size: str, landscape: bool):
    # Pixel dimensions at 300 DPI.
    presets = {
        "letter": (2550, 3300),  # 8.5 x 11
        "a4": (2480, 3508),      # 210 x 297 mm
    }
    w, h = presets[size]
    if landscape:
        return h, w
    return w, h


def fit_image_to_box(image_path: Path, box_w: int, box_h: int):
    img = Image.open(image_path)
    img = ImageOps.exif_transpose(img).convert("RGB")
    contained = ImageOps.contain(img, (box_w, box_h), method=Image.LANCZOS)
    canvas = Image.new("RGB", (box_w, box_h), "white")
    offset_x = (box_w - contained.width) // 2
    offset_y = (box_h - contained.height) // 2
    canvas.paste(contained, (offset_x, offset_y))
    return canvas


def build_pdf(images, output_path: Path, size: str, landscape: bool, card_scale: float):
    page_w, page_h = page_dimensions(size, landscape)
    margin = 60
    gap = 20
    cell_w = (page_w - 2 * margin - 2 * gap) // 3
    cell_h = (page_h - 2 * margin - 2 * gap) // 3
    card_scale = max(0.4, min(1.0, card_scale))
    image_w = max(1, int(cell_w * card_scale))
    image_h = max(1, int(cell_h * card_scale))
    image_inset_x = (cell_w - image_w) // 2
    image_inset_y = (cell_h - image_h) // 2

    pages = []
    cards_per_page = 9
    for start in range(0, len(images), cards_per_page):
        page = Image.new("RGB", (page_w, page_h), "white")
        chunk = images[start : start + cards_per_page]
        for idx, image_path in enumerate(chunk):
            r = idx // 3
            c = idx % 3
            x = margin + c * (cell_w + gap)
            y = margin + r * (cell_h + gap)
            fitted = fit_image_to_box(
                image_path,
                image_w,
                image_h,
            )
            page.paste(fitted, (x + image_inset_x, y + image_inset_y))
        pages.append(page)

    first, rest = pages[0], pages[1:]
    first.save(output_path, save_all=True, append_images=rest, resolution=300.0)


def main():
    parser = argparse.ArgumentParser(
        description="Build a multi-page 3x3 FIFA cards PDF from output*.jpeg images."
    )
    parser.add_argument(
        "--input-dir",
        default=".",
        help="Folder containing output*.jpeg images (default: current folder).",
    )
    parser.add_argument(
        "--out",
        default="FIFA Cards Filled.pdf",
        help="Output PDF filename.",
    )
    parser.add_argument(
        "--size",
        choices=["letter", "a4"],
        default="letter",
        help="Page size (default: letter).",
    )
    parser.add_argument(
        "--landscape",
        action="store_true",
        help="Use landscape orientation.",
    )
    parser.add_argument(
        "--card-scale",
        type=float,
        default=DEFAULT_CARD_SCALE,
        help=f"Card size within each cell from 0.4 to 1.0 (default: {DEFAULT_CARD_SCALE}).",
    )
    args = parser.parse_args()

    input_dir = Path(args.input_dir).resolve()
    output_path = Path(args.out).resolve()
    images = find_output_images(input_dir)
    if not images:
        raise SystemExit(f"No output images found in {input_dir}")

    build_pdf(images, output_path, args.size, args.landscape, args.card_scale)
    print(f"Created: {output_path}")
    print(f"Cards placed: {len(images)}")


if __name__ == "__main__":
    main()
