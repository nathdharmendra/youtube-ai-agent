#!/usr/bin/env python3
import argparse
import os
import sys
import textwrap
from pathlib import Path
from typing import Optional, Tuple
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
import yaml

sys.path.insert(0, str(Path(__file__).parent.parent / "config"))


def load_settings():
    settings_path = Path(__file__).parent.parent / "config" / "settings.yaml"
    if settings_path.exists():
        with open(settings_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    return {}


SETTINGS = load_settings()
THUMB_CONFIG = SETTINGS.get("thumbnails", {})

DEFAULT_WIDTH = THUMB_CONFIG.get("width", 1280)
DEFAULT_HEIGHT = THUMB_CONFIG.get("height", 720)
DEFAULT_FONT_SIZE = THUMB_CONFIG.get("text_font_size", 80)
DEFAULT_TEXT_COLOR = THUMB_CONFIG.get("text_color", "#FFFFFF")
DEFAULT_STROKE_COLOR = THUMB_CONFIG.get("text_stroke_color", "#000000")
DEFAULT_STROKE_WIDTH = THUMB_CONFIG.get("text_stroke_width", 3)
MAX_LINES = THUMB_CONFIG.get("text_max_lines", 3)


TEMPLATES = {
    "default": {
        "bg_color": "#1a1a2e",
        "gradient": ["#1a1a2e", "#16213e", "#0f3460"],
        "text_position": "center",
        "overlay_opacity": 0.3,
    },
    "gaming": {
        "bg_color": "#0d0d0d",
        "gradient": ["#1a0033", "#0d0d0d", "#001a33"],
        "text_position": "top",
        "accent_color": "#00ffff",
        "overlay_opacity": 0.4,
    },
    "tech": {
        "bg_color": "#0a0a0a",
        "gradient": ["#0a0a0a", "#1a1a2e", "#16213e"],
        "text_position": "center",
        "accent_color": "#00ff88",
        "overlay_opacity": 0.35,
    },
    "lifestyle": {
        "bg_color": "#f5f5f5",
        "gradient": ["#ffffff", "#f0f0f0", "#e0e0e0"],
        "text_position": "bottom",
        "text_color": "#333333",
        "stroke_color": "#ffffff",
        "overlay_opacity": 0.2,
    },
    "education": {
        "bg_color": "#1e3a5f",
        "gradient": ["#1e3a5f", "#2c5f7c", "#3a7ca5"],
        "text_position": "center",
        "accent_color": "#ffd700",
        "overlay_opacity": 0.3,
    },
    "music": {
        "bg_color": "#1a001a",
        "gradient": ["#2d0036", "#1a001a", "#0d0015"],
        "text_position": "center",
        "accent_color": "#ff00ff",
        "overlay_opacity": 0.4,
    },
}


def get_font(font_path: Optional[str], size: int) -> ImageFont.FreeTypeFont:
    if font_path and os.path.exists(font_path):
        return ImageFont.truetype(font_path, size)

    default_fonts = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/calibrib.ttf",
        "/System/Library/Fonts/HelveticaNeue-Bold.ttf",
    ]

    for f in default_fonts:
        if os.path.exists(f):
            return ImageFont.truetype(f, size)

    return ImageFont.load_default()


def create_gradient_background(
    width: int, height: int, colors: list, direction: str = "vertical"
) -> Image.Image:
    img = Image.new("RGB", (width, height), colors[0])
    draw = ImageDraw.Draw(img)

    if direction == "vertical":
        for y in range(height):
            ratio = y / height
            idx = ratio * (len(colors) - 1)
            idx_int = int(idx)
            idx_frac = idx - idx_int

            if idx_int + 1 < len(colors):
                c1 = tuple(int(colors[idx_int].lstrip("#")[i : i + 2], 16) for i in (0, 2, 4))
                c2 = tuple(int(colors[idx_int + 1].lstrip("#")[i : i + 2], 16) for i in (0, 2, 4))
                r = int(c1[0] + (c2[0] - c1[0]) * idx_frac)
                g = int(c1[1] + (c2[1] - c1[1]) * idx_frac)
                b = int(c1[2] + (c2[2] - c1[2]) * idx_frac)
                draw.line([(0, y), (width, y)], fill=(r, g, b))
    else:
        for x in range(width):
            ratio = x / width
            idx = ratio * (len(colors) - 1)
            idx_int = int(idx)
            idx_frac = idx - idx_int

            if idx_int + 1 < len(colors):
                c1 = tuple(int(colors[idx_int].lstrip("#")[i : i + 2], 16) for i in (0, 2, 4))
                c2 = tuple(int(colors[idx_int + 1].lstrip("#")[i : i + 2], 16) for i in (0, 2, 4))
                r = int(c1[0] + (c2[0] - c1[0]) * idx_frac)
                g = int(c1[1] + (c2[1] - c1[1]) * idx_frac)
                b = int(c1[2] + (c2[2] - c1[2]) * idx_frac)
                draw.line([(x, 0), (x, height)], fill=(r, g, b))

    return img


def wrap_text(text: str, font: ImageFont.FreeTypeFont, max_width: int) -> list:
    lines = []
    for paragraph in text.split("\n"):
        words = paragraph.split(" ")
        if not words:
            lines.append("")
            continue

        current_line = words[0]
        for word in words[1:]:
            test_line = current_line + " " + word
            bbox = font.getbbox(test_line)
            if bbox[2] - bbox[0] <= max_width:
                current_line = test_line
            else:
                lines.append(current_line)
                current_line = word
        lines.append(current_line)
    return lines


def draw_text_with_stroke(
    draw: ImageDraw.ImageDraw,
    position: Tuple[int, int],
    text: str,
    font: ImageFont.FreeTypeFont,
    fill_color: str,
    stroke_color: str,
    stroke_width: int,
    anchor: str = "mm",
):
    x, y = position
    for dx in range(-stroke_width, stroke_width + 1):
        for dy in range(-stroke_width, stroke_width + 1):
            if dx != 0 or dy != 0:
                draw.text((x + dx, y + dy), text, font=font, fill=stroke_color, anchor=anchor)
    draw.text((x, y), text, font=font, fill=fill_color, anchor=anchor)


def add_logo_watermark(
    img: Image.Image,
    logo_path: str,
    position: str = "bottom-right",
    opacity: float = 0.8,
    max_width: int = 200,
) -> Image.Image:
    if not os.path.exists(logo_path):
        return img

    logo = Image.open(logo_path).convert("RGBA")

    aspect = logo.height / logo.width
    new_width = min(max_width, img.width // 5)
    new_height = int(new_width * aspect)
    logo = logo.resize((new_width, new_height), Image.Resampling.LANCZOS)

    if opacity < 1.0:
        alpha = logo.split()[-1]
        alpha = alpha.point(lambda p: int(p * opacity))
        logo.putalpha(alpha)

    margin = 30
    positions = {
        "top-left": (margin, margin),
        "top-right": (img.width - new_width - margin, margin),
        "bottom-left": (margin, img.height - new_height - margin),
        "bottom-right": (img.width - new_width - margin, img.height - new_height - margin),
        "center": ((img.width - new_width) // 2, (img.height - new_height) // 2),
    }

    pos = positions.get(position, positions["bottom-right"])
    img.paste(logo, pos, logo)
    return img


def generate_thumbnail(
    text: str,
    template: str = "default",
    output_path: str = "thumbnail.jpg",
    width: int = DEFAULT_WIDTH,
    height: int = DEFAULT_HEIGHT,
    font_path: Optional[str] = None,
    font_size: int = DEFAULT_FONT_SIZE,
    text_color: str = DEFAULT_TEXT_COLOR,
    stroke_color: str = DEFAULT_STROKE_COLOR,
    stroke_width: int = DEFAULT_STROKE_WIDTH,
    bg_image: Optional[str] = None,
    logo_path: Optional[str] = None,
    logo_position: str = "bottom-right",
    logo_opacity: float = 0.8,
) -> str:
    tmpl = TEMPLATES.get(template, TEMPLATES["default"])

    if bg_image and os.path.exists(bg_image):
        img = Image.open(bg_image).convert("RGB")
        img = img.resize((width, height), Image.Resampling.LANCZOS)
        overlay = Image.new("RGBA", (width, height), (0, 0, 0, int(255 * tmpl.get("overlay_opacity", 0.3))))
        img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    else:
        gradient_colors = tmpl.get("gradient", [tmpl.get("bg_color", "#1a1a2e")] * 3)
        img = create_gradient_background(width, height, gradient_colors)

    draw = ImageDraw.Draw(img)
    font = get_font(font_path, font_size)

    text_color = tmpl.get("text_color", text_color)
    stroke_color = tmpl.get("stroke_color", stroke_color)

    max_text_width = width - 100
    lines = wrap_text(text, font, max_text_width)

    if len(lines) > MAX_LINES:
        lines = lines[:MAX_LINES]
        lines[-1] = lines[-1][:30] + "..."

    line_height = font_size + 10
    total_height = len(lines) * line_height

    text_position = tmpl.get("text_position", "center")
    if text_position == "top":
        start_y = 100
    elif text_position == "bottom":
        start_y = height - total_height - 100
    else:
        start_y = (height - total_height) // 2

    for i, line in enumerate(lines):
        y = start_y + i * line_height
        x = width // 2
        draw_text_with_stroke(
            draw,
            (x, y),
            line,
            font,
            text_color,
            stroke_color,
            stroke_width,
            anchor="mm",
        )

    if logo_path:
        img = add_logo_watermark(img, logo_path, logo_position, logo_opacity)
    elif "watermark" in tmpl:
        watermark_path = Path(__file__).parent.parent / "assets" / "logos" / tmpl["watermark"]
        if watermark_path.exists():
            img = add_logo_watermark(img, str(watermark_path), logo_position, logo_opacity)

    img.save(output_path, quality=THUMB_CONFIG.get("quality", 95))
    print(f"Thumbnail saved: {output_path}")
    return output_path


def main():
    parser = argparse.ArgumentParser(description="Generate YouTube thumbnail")
    parser.add_argument("--text", required=True, help="Text to display on thumbnail")
    parser.add_argument(
        "--template",
        choices=list(TEMPLATES.keys()),
        default="default",
        help="Thumbnail template style",
    )
    parser.add_argument("-o", "--output", default="thumbnail.jpg", help="Output file path")
    parser.add_argument("--width", type=int, default=DEFAULT_WIDTH, help="Width in pixels")
    parser.add_argument("--height", type=int, default=DEFAULT_HEIGHT, help="Height in pixels")
    parser.add_argument("--font", help="Custom font file path")
    parser.add_argument("--font-size", type=int, default=DEFAULT_FONT_SIZE, help="Font size")
    parser.add_argument("--text-color", default=DEFAULT_TEXT_COLOR, help="Text color (hex)")
    parser.add_argument("--stroke-color", default=DEFAULT_STROKE_COLOR, help="Stroke color (hex)")
    parser.add_argument("--stroke-width", type=int, default=DEFAULT_STROKE_WIDTH, help="Stroke width")
    parser.add_argument("--bg-image", help="Background image path")
    parser.add_argument("--logo", help="Logo/watermark image path")
    parser.add_argument(
        "--logo-position",
        choices=["top-left", "top-right", "bottom-left", "bottom-right", "center"],
        default="bottom-right",
        help="Logo position",
    )
    parser.add_argument("--logo-opacity", type=float, default=0.8, help="Logo opacity (0-1)")

    args = parser.parse_args()

    try:
        generate_thumbnail(
            text=args.text,
            template=args.template,
            output_path=args.output,
            width=args.width,
            height=args.height,
            font_path=args.font,
            font_size=args.font_size,
            text_color=args.text_color,
            stroke_color=args.stroke_color,
            stroke_width=args.stroke_width,
            bg_image=args.bg_image,
            logo_path=args.logo,
            logo_position=args.logo_position,
            logo_opacity=args.logo_opacity,
        )
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()