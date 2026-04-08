#!/usr/bin/env python3
from pathlib import Path
import argparse
import re

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_ROW_HEIGHT_RULE, WD_TABLE_ALIGNMENT
from docx.shared import Inches


def output_sort_key(path: Path):
    m = re.fullmatch(r"output(\d+)\.jpe?g", path.name.lower())
    return int(m.group(1)) if m else 10**9


def find_output_images(folder: Path):
    images = []
    for pattern in ("output*.jpeg", "output*.jpg"):
        images.extend(folder.glob(pattern))
    return sorted(images, key=output_sort_key)


def configure_page(doc: Document, landscape: bool):
    section = doc.sections[0]
    section.top_margin = Inches(0.35)
    section.bottom_margin = Inches(0.35)
    section.left_margin = Inches(0.35)
    section.right_margin = Inches(0.35)
    if landscape:
        section.orientation = WD_ORIENT.LANDSCAPE
        section.page_width, section.page_height = section.page_height, section.page_width


def set_table_layout(table, cell_w_in: float, cell_h_in: float):
    table.autofit = False
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for row in table.rows:
        row.height = Inches(cell_h_in)
        row.height_rule = WD_ROW_HEIGHT_RULE.EXACTLY
        for cell in row.cells:
            cell.width = Inches(cell_w_in)


def place_image_in_cell(cell, image_path: Path, image_w_in: float):
    paragraph = cell.paragraphs[0]
    run = paragraph.add_run()
    run.add_picture(str(image_path), width=Inches(image_w_in))


def main():
    parser = argparse.ArgumentParser(
        description="Build a 3x3-per-page cards document from output*.jpeg images."
    )
    parser.add_argument(
        "--input-dir",
        default=".",
        help="Folder containing output*.jpeg images (default: current folder).",
    )
    parser.add_argument(
        "--out",
        default="FIFA Cards Filled.docx",
        help="Output .docx filename.",
    )
    parser.add_argument(
        "--landscape",
        action="store_true",
        help="Use landscape page orientation.",
    )
    args = parser.parse_args()

    input_dir = Path(args.input_dir).resolve()
    output_path = Path(args.out).resolve()
    images = find_output_images(input_dir)
    if not images:
        raise SystemExit(f"No output images found in {input_dir}")

    doc = Document()
    configure_page(doc, args.landscape)

    section = doc.sections[0]
    usable_w = section.page_width.inches - section.left_margin.inches - section.right_margin.inches
    usable_h = section.page_height.inches - section.top_margin.inches - section.bottom_margin.inches
    cell_w = usable_w / 3.0
    cell_h = usable_h / 3.0
    image_w = max(0.5, cell_w - 0.15)

    cards_per_page = 9
    for start in range(0, len(images), cards_per_page):
        page_images = images[start : start + cards_per_page]
        table = doc.add_table(rows=3, cols=3)
        table.style = "Table Grid"
        set_table_layout(table, cell_w, cell_h)

        for idx, image_path in enumerate(page_images):
            r = idx // 3
            c = idx % 3
            place_image_in_cell(table.cell(r, c), image_path, image_w)

        if start + cards_per_page < len(images):
            doc.add_page_break()

    doc.save(output_path)
    print(f"Created: {output_path}")
    print(f"Cards placed: {len(images)}")


if __name__ == "__main__":
    main()
