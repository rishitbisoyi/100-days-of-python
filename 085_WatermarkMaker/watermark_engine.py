from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal, Optional, Tuple

from PIL import Image, ImageDraw, ImageEnhance, ImageFont

Position = Literal[
    "top-left",
    "top-center",
    "top-right",
    "center",
    "bottom-left",
    "bottom-center",
    "bottom-right",
    "tiled",
]


@dataclass
class WatermarkConfig:
    mode: Literal["text", "logo"] = "text"
    # Text options
    text: str = "yourwebsite.com"
    font_size: int = 48
    color: Tuple[int, int, int] = (255, 255, 255)
    # Logo options
    logo_scale: float = 0.2  # Fraction of base image width (0.05 - 0.8)
    # Shared options
    opacity: int = 60  # 0 - 100
    rotation: int = 0  # -180 to 180 degrees
    position: Position = "bottom-right"
    margin: int = 24


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Load a TrueType font at the requested size, falling back to default."""
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "arial.ttf",
    ]
    for path in candidates:
        try:
            return ImageFont.truetype(path, size=max(8, size))
        except OSError:
            continue
    return ImageFont.load_default()


def _apply_opacity(image: Image.Image, opacity: int) -> Image.Image:
    """Scale the alpha channel of an RGBA image by opacity (0-100)."""
    rgba = image.convert("RGBA")
    factor = max(0.0, min(1.0, opacity / 100.0))
    alpha = rgba.getchannel("A")
    alpha = ImageEnhance.Brightness(alpha).enhance(factor)
    rgba.putalpha(alpha)
    return rgba


def _create_text_stamp(config: WatermarkConfig) -> Image.Image:
    """Render the configured text into a tight, rotated, transparent RGBA image."""
    text = config.text.strip() or " "
    font = _load_font(config.font_size)

    # Measure text bounding box
    dummy = Image.new("RGBA", (1, 1), (0, 0, 0, 0))
    draw = ImageDraw.Draw(dummy)
    bbox = draw.textbbox((0, 0), text, font=font)
    width = max(1, bbox[2] - bbox[0])
    height = max(1, bbox[3] - bbox[1])

    pad = 8
    stamp = Image.new("RGBA", (width + pad * 2, height + pad * 2), (0, 0, 0, 0))
    stamp_draw = ImageDraw.Draw(stamp)
    r, g, b = config.color
    alpha = int(255 * max(0.0, min(1.0, config.opacity / 100.0)))
    stamp_draw.text((pad - bbox[0], pad - bbox[1]), text, font=font, fill=(r, g, b, alpha))

    if config.rotation != 0:
        stamp = stamp.rotate(config.rotation, expand=True, resample=Image.Resampling.BICUBIC)
    return stamp


def _create_logo_stamp(
    logo: Image.Image, base_width: int, config: WatermarkConfig
) -> Image.Image:
    """Resize, apply opacity, and rotate a logo image into an RGBA stamp."""
    target_w = max(16, int(base_width * max(0.05, min(0.9, config.logo_scale))))
    aspect = logo.height / max(1, logo.width)
    target_h = max(16, int(target_w * aspect))

    stamp = logo.convert("RGBA").resize((target_w, target_h), Image.Resampling.LANCZOS)
    stamp = _apply_opacity(stamp, config.opacity)

    if config.rotation != 0:
        stamp = stamp.rotate(config.rotation, expand=True, resample=Image.Resampling.BICUBIC)
    return stamp


def _compute_xy(
    base_size: Tuple[int, int],
    stamp_size: Tuple[int, int],
    position: Position,
    margin: int,
) -> Tuple[int, int]:
    """Compute top-left (x, y) coordinates for placing a stamp on the base image."""
    bw, bh = base_size
    sw, sh = stamp_size

    if position == "top-left":
        return margin, margin
    if position == "top-center":
        return (bw - sw) // 2, margin
    if position == "top-right":
        return bw - sw - margin, margin
    if position == "center":
        return (bw - sw) // 2, (bh - sh) // 2
    if position == "bottom-left":
        return margin, bh - sh - margin
    if position == "bottom-center":
        return (bw - sw) // 2, bh - sh - margin
    # Default: bottom-right
    return bw - sw - margin, bh - sh - margin


def apply_watermark(
    base_image: Image.Image,
    config: WatermarkConfig,
    logo_image: Optional[Image.Image] = None,
) -> Image.Image:
    """Return a new RGBA image with the configured watermark applied."""
    base = base_image.convert("RGBA")
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))

    if config.mode == "logo":
        if logo_image is None:
            return base
        stamp = _create_logo_stamp(logo_image, base.width, config)
    else:
        if not config.text.strip():
            return base
        stamp = _create_text_stamp(config)

    if config.position == "tiled":
        step_x = max(stamp.width + max(24, config.margin * 2), 40)
        step_y = max(stamp.height + max(24, config.margin * 2), 40)
        cols = math.ceil(base.width / step_x) + 1
        rows = math.ceil(base.height / step_y) + 1
        for row in range(rows):
            offset_x = (step_x // 2) if (row % 2 == 1) else 0
            for col in range(cols):
                x = col * step_x - offset_x
                y = row * step_y
                overlay.paste(stamp, (x, y), stamp)
    else:
        x, y = _compute_xy(base.size, stamp.size, config.position, config.margin)
        overlay.paste(stamp, (x, y), stamp)

    return Image.alpha_composite(base, overlay)
