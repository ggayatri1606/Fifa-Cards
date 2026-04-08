#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed May 15 14:32:03 2024

@author: gayatrigambhir
"""

from pathlib import Path
import numbers
import csv

import pandas as pd
from PIL import Image, ImageDraw, ImageFont, ImageOps

# Paths relative to this script so it works regardless of terminal location.
BASE_DIR = Path(__file__).resolve().parent
EXCEL_PATH = BASE_DIR / "FIFA.xlsx"
CARD_PATH = BASE_DIR / "card.jpeg"
FONT_PATH = BASE_DIR / "italicbold.ttf"
PLAYERS_DIR = BASE_DIR / "playerspics"
ROTATION_OVERRIDES_PATH = BASE_DIR / "rotation_overrides.csv"

# Quick way to shift all text at once for a new card design.
GLOBAL_OFFSET = (110, -90)  # (x, y)
OVERLAY_SIZE = (350, 480)  # (width, height)
RESAMPLE = getattr(Image, "Resampling", Image).LANCZOS

# (center_x, center_y) positions; text is centered ("mm") so 1- and 2-digit values align consistently.
STAT_LAYOUT = {
    "Goals": {"column": "Goals", "pos": (265, 820), "size": 85},
    "Assists": {"column": "Assists", "pos": (265, 940), "size": 85},
    "Saves": {"column": "Saves ", "pos": (265, 1070), "size": 85},
    "MOM": {"column": "MOM", "pos": (700, 820), "size": 85},
    "Golden": {"column": "Golden", "pos": (700, 940), "size": 85},
    "Funniest": {"column": "Funniest", "pos": (700, 1070), "size": 85},
    "Players Value": {"column": "Players Value", "pos": (450, 1210), "size": 70},
}


def shifted(pos, delta):
    return pos[0] + delta[0], pos[1] + delta[1]


def format_stat_value(column_name, value):
    if pd.isna(value):
        return ""

    # Keep decimal display for final value only.
    if column_name == "Players Value":
        return str(value)

    # Other stats should render without decimals.
    if isinstance(value, numbers.Number):
        return f"{value:.0f}"

    return str(value)


def load_rotation_overrides(csv_path):
    """
    Optional CSV format:
    player,rotate_cw
    14,270
    22,180
    """
    overrides = {}
    if not csv_path.exists():
        return overrides

    with csv_path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            player_raw = (row.get("player") or "").strip()
            rotate_raw = (row.get("rotate_cw") or "").strip()
            if not player_raw or not rotate_raw:
                continue
            try:
                player_index = int(player_raw)
                rotate_cw = int(float(rotate_raw)) % 360
            except ValueError:
                continue
            overrides[player_index] = rotate_cw
    return overrides


def auto_orient_overlay(image_path, player_index, rotation_overrides):
    overlay = Image.open(image_path)
    # Reads EXIF orientation metadata when available.
    overlay = ImageOps.exif_transpose(overlay)

    target_w, target_h = OVERLAY_SIZE
    target_is_portrait = target_h >= target_w
    image_is_landscape = overlay.width > overlay.height

    # If orientation metadata is missing/stripped, normalize to portrait slot.
    if target_is_portrait and image_is_landscape:
        overlay = overlay.rotate(90, expand=True)

    # Apply explicit per-player override when needed.
    rotate_cw = rotation_overrides.get(player_index, 0) % 360
    if rotate_cw:
        overlay = overlay.rotate(-rotate_cw, expand=True)

    # Keeps aspect ratio and crops cleanly to card slot.
    return ImageOps.fit(overlay, OVERLAY_SIZE, method=RESAMPLE)


df = pd.read_excel(EXCEL_PATH)
rotation_overrides = load_rotation_overrides(ROTATION_OVERRIDES_PATH)


for i, row in df.iterrows():
    card = Image.open(CARD_PATH)
    draw = ImageDraw.Draw(card)
    text_colour = (255, 255, 255)

    for stat_name, config in STAT_LAYOUT.items():
        value = format_stat_value(config["column"], row[config["column"]])
        font = ImageFont.truetype(str(FONT_PATH), config["size"])
        pos = shifted(config["pos"], GLOBAL_OFFSET)
        draw.text(pos, value, font=font, fill=text_colour, anchor="mm")

    
    # Auto-fix orientation and fit player image to the slot.
    resized_overlay = auto_orient_overlay(
        PLAYERS_DIR / f"{i+1}.jpeg",
        i + 1,
        rotation_overrides,
    )

    # Set the position where the overlay image will be pasted on the card
    resized_overlay_position = shifted((360, 270), GLOBAL_OFFSET)

    # Paste the resized overlay image onto the card
    card.paste(resized_overlay, resized_overlay_position)

    """
    overlay = Image.open(f'playerspics/{i+1}.jpg')
    overlay_width = 450
    overlay_height = 600
    resized_overlay = overlay.resize((overlay_width, overlay_height))
    resized_overlay_position = (500,300)
    card.paste(resized_overlay, resized_overlay_position)"""
    
    
    card.save(BASE_DIR / f"output{i+1}.jpeg")
    
