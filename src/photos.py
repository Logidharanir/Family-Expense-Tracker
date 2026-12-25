"""Family photos: upload, crop to a square, and fall back to an emoji avatar."""
import base64
from pathlib import Path

from PIL import Image, ImageOps

from . import config as C


def path_for(member) -> Path:
    return C.PHOTO_DIR / f"{member.lower()}.png"


def save(member, file):
    img = ImageOps.exif_transpose(Image.open(file)).convert("RGB")   # also removes GPS metadata
    img = ImageOps.fit(img, (480, 480), Image.LANCZOS, centering=(0.5, 0.35))
    C.PHOTO_DIR.mkdir(parents=True, exist_ok=True)
    img.save(path_for(member), "PNG", optimize=True)
    return path_for(member)


def uri(member) -> str:
    p = path_for(member)
    if p.exists():
        return "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode()
    color = C.MEMBER_COLORS[member]
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="200" height="200">'
           f'<defs><radialGradient id="g"><stop offset="0" stop-color="{color}"/>'
           f'<stop offset="1" stop-color="#14163a"/></radialGradient></defs>'
           f'<rect width="200" height="200" fill="url(#g)"/>'
           f'<text x="100" y="135" font-size="100" text-anchor="middle">{C.EMOJI[member]}</text></svg>')
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()
