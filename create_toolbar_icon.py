# create_toolbar_icon.py
from PIL import Image, ImageDraw

# Toolbar icon can have transparent background
img = Image.new('RGBA', (32, 32), (255, 255, 255, 0))
draw = ImageDraw.Draw(img)

# Draw water drop
draw.ellipse([6, 4, 26, 24], fill=(70, 130, 180, 255))
draw.polygon([(16, 28), (10, 24), (22, 24)], fill=(70, 130, 180, 255))

# Draw text
draw.text((10, 10), "HGF", fill=(255, 255, 255, 255))

img.save("toolbar_icon.png")
print("Created toolbar_icon.png for toolbar")