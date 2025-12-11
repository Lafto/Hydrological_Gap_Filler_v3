# create_icons_final.py - RUN THIS IN YOUR PLUGIN FOLDER
from PIL import Image, ImageDraw

print("=" * 50)
print("CREATING FINAL ICONS FOR HYDROLOGICAL GAP FILLER")
print("=" * 50)

# 1. Create PLUGIN LIST icon (24x24, WHITE background)
print("\n1. Creating plugin list icon (icon.png)...")
img1 = Image.new('RGB', (24, 24), (255, 255, 255))  # WHITE background (NOT transparent)
draw1 = ImageDraw.Draw(img1)

# Draw blue circle with H
draw1.ellipse([2, 2, 22, 22], fill=(0, 120, 215))  # Blue circle
draw1.text((8, 4), "H", fill=(255, 255, 255))  # White "H"

img1.save("icon.png")
print("   ✅ Created: icon.png (24x24, white background)")
print("   Purpose: Shows in Plugins → Manage and Install Plugins")

# 2. Create TOOLBAR icon (32x32, transparent background)
print("\n2. Creating toolbar icon (toolbar_icon.png)...")
img2 = Image.new('RGBA', (32, 32), (255, 255, 255, 0))  # TRANSPARENT background
draw2 = ImageDraw.Draw(img2)

# Draw nice water drop
draw2.ellipse([6, 4, 26, 24], fill=(70, 130, 180, 255))  # Blue circle
# Draw triangle for drop shape
draw2.polygon([(16, 28), (10, 24), (22, 24)], fill=(70, 130, 180, 255))
# Draw text
draw2.text((10, 10), "HGF", fill=(255, 255, 255, 255))

img2.save("toolbar_icon.png")
print("   ✅ Created: toolbar_icon.png (32x32, transparent)")
print("   Purpose: Shows in QGIS toolbar")

# Verify the files
print("\n" + "=" * 50)
print("VERIFICATION:")
print("=" * 50)

import os
files = ["icon.png", "toolbar_icon.png"]
for file in files:
    if os.path.exists(file):
        size = os.path.getsize(file)
        print(f"✅ {file}: {size} bytes")
    else:
        print(f"❌ {file}: NOT CREATED!")

print("\n" + "=" * 50)
print("IMPORTANT:")
print("=" * 50)
print("1. icon.png → Plugin list (24x24, white background)")
print("2. toolbar_icon.png → Toolbar (32x32, transparent)")
print("\nRESTART QGIS AFTER CREATING THESE FILES!")