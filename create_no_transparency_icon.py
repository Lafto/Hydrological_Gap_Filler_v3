# create_no_transparency_icon.py
from PIL import Image, ImageDraw

# Create icon with SOLID white background
img = Image.new('RGB', (24, 24), (255, 255, 255))  # White background
draw = ImageDraw.Draw(img)

# Draw BRIGHT blue circle with border
draw.ellipse([1, 1, 23, 23], fill=(0, 102, 204), outline=(0, 51, 102))

# Draw bold white "H"
draw.text((6, 3), "H", fill=(255, 255, 255))

# Save with maximum quality
img.save("icon.png", "PNG", optimize=True)
print("Created icon with solid background")