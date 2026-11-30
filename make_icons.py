from pathlib import Path
from PIL import Image, ImageDraw
Path("static/icons").mkdir(parents=True, exist_ok=True)
for size in (192, 512):
    img = Image.new("RGB", (size, size), "#16101e")
    draw = ImageDraw.Draw(img)
    s = size / 100
    draw.rounded_rectangle([14 * s, 30 * s, 86 * s, 70 * s], radius=6 * s, fill="#f6b93b")
    for cx in (14 * s, 86 * s):
        draw.ellipse([cx - 7 * s, 43 * s, cx + 7 * s, 57 * s], fill="#16101e")
    for y in range(32, 70, 6):
        draw.rectangle([63 * s, y * s, 64.5 * s, (y + 3) * s], fill="#16101e")
    img.save(f"static/icons/icon-{size}.png")
