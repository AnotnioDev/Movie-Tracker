from pathlib import Path
from PIL import Image, ImageDraw
Path("static/icons").mkdir(parents=True, exist_ok=True)
for size in (192, 512):
    img = Image.new("RGB", (size, size), "#001844")
    draw = ImageDraw.Draw(img)
    draw.rectangle([size * 0.2, size * 0.3, size * 0.8, size * 0.7], fill="#f07420")
    img.save(f"static/icons/icon-{size}.png")
