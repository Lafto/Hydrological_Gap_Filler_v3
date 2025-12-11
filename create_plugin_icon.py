# create_plugin_icon.py
from PIL import Image, ImageDraw, ImageFont
import os

def create_hydrology_icon():
    # Plugin list needs WHITE background (not transparent)
    # Create a larger image for better quality, then resize
    size = 256  # High resolution for crisp scaling
    img = Image.new('RGB', (size, size), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    
    # Create a water-themed gradient (blue to light blue)
    for i in range(size):
        # Gradient from dark blue to light blue
        r = int(0 + (200 * i / size))
        g = int(120 + (100 * i / size))
        b = int(215 + (40 * i / size))
        draw.line([(0, i), (size, i)], fill=(r, g, b))
    
    # Draw a water drop shape
    # Main drop body
    drop_center = (size // 2, size // 2)
    drop_radius = size // 3
    
    # Create drop shape (ellipse at top, tapered at bottom)
    drop_top = drop_center[1] - drop_radius
    drop_bottom = drop_center[1] + drop_radius
    
    # Draw main ellipse for drop
    draw.ellipse(
        [drop_center[0] - drop_radius, drop_top,
         drop_center[0] + drop_radius, drop_bottom],
        fill=(33, 150, 243),  # Bright blue for drop
        outline=(23, 100, 200)  # Darker blue outline
    )
    
    # Draw tapered bottom part (water drop tail)
    tail_width = drop_radius // 2
    tail_height = drop_radius // 3
    
    draw.polygon([
        (drop_center[0] - tail_width, drop_bottom - tail_height // 2),
        (drop_center[0] + tail_width, drop_bottom - tail_height // 2),
        (drop_center[0], drop_bottom + tail_height)
    ], fill=(33, 150, 243), outline=(23, 100, 200))
    
    # Draw white "H" or "HDF" text
    try:
        # Try to use a system font
        font = ImageFont.truetype("arial.ttf", size // 3)
    except:
        try:
            # Try another common font
            font = ImageFont.truetype("DejaVuSans-Bold.ttf", size // 3)
        except:
            # Use default font
            font = ImageFont.load_default()
    
    # Draw "H" for Hydrology
    text = "H"
    text_bbox = draw.textbbox((0, 0), text, font=font)
    text_width = text_bbox[2] - text_bbox[0]
    text_height = text_bbox[3] - text_bbox[1]
    
    text_position = (
        drop_center[0] - text_width // 2,
        drop_center[1] - text_height // 2
    )
    
    draw.text(text_position, text, fill=(255, 255, 255), font=font)
    
    # Add subtle shine effect to drop
    shine_radius = drop_radius // 3
    draw.ellipse([
        drop_center[0] - shine_radius, drop_top + shine_radius,
        drop_center[0] - shine_radius + shine_radius // 2,
        drop_top + shine_radius + shine_radius // 2
    ], fill=(255, 255, 255, 128))
    
    # Resize to final plugin icon sizes
    # QGIS uses 24x24 for plugin list and 48x48 for toolbar
    sizes = {
        "icon_24x24.png": (24, 24),
        "icon_48x48.png": (48, 48),
        "icon.png": (24, 24)  # Default for plugin manager
    }
    
    for filename, target_size in sizes.items():
        resized_img = img.resize(target_size, Image.Resampling.LANCZOS)
        
        # For 24x24 version, add a clean white background for plugin list
        if target_size == (24, 24):
            # Create new image with solid white background
            final_img = Image.new('RGB', target_size, (255, 255, 255))
            # Paste the resized icon in the center
            final_img.paste(resized_img, (0, 0))
        else:
            final_img = resized_img
        
        final_img.save(filename)
        print(f"Created {filename} ({target_size[0]}x{target_size[1]})")
    
    # Also create a 128x128 version for high DPI displays
    resized_128 = img.resize((128, 128), Image.Resampling.LANCZOS)
    resized_128.save("icon_128x128.png")
    print("Created icon_128x128.png (128x128)")

def create_simple_icon():
    """Create a simpler version for systems without PIL or for quick testing"""
    size = 24
    # Simple representation using ASCII for preview
    print("\nSimple icon preview:")
    print("     ██████     ")
    print("   ██░░░░░░██   ")
    print("  █░    H   ░█  ")
    print("  █░        ░█  ")
    print("  █░        ░█  ")
    print("   ██░░░░░░██   ")
    print("     ██████     ")
    print("\nColor: Blue with white 'H'")
    
    # Create a simple text file to indicate icon
    with open("icon_simple.txt", "w") as f:
        f.write("Hydrology Gap Filler Icon\n")
        f.write("Use the generated PNG files for best results.\n")
    
    print("\nCreated icon_simple.txt")

if __name__ == "__main__":
    print("=" * 50)
    print("Hydrological Gap Filler Icon Generator")
    print("=" * 50)
    
    try:
        from PIL import Image, ImageDraw, ImageFont
        create_hydrology_icon()
        print("\n✅ Successfully created professional hydrological icons!")
        print("\nFiles created:")
        print("  - icon.png (24x24) - Main plugin icon")
        print("  - icon_24x24.png (24x24) - Plugin list icon")
        print("  - icon_48x48.png (48x48) - Toolbar icon")
        print("  - icon_128x128.png (128x128) - High resolution")
        
        print("\n🎨 Icon features:")
        print("  • Water drop design for hydrology theme")
        print("  • Blue gradient background")
        print("  • White 'H' letter in center")
        print("  • Proper white background for QGIS plugin list")
        print("  • Multiple sizes for different uses")
        
    except ImportError:
        print("⚠️  PIL/Pillow not installed. Installing...")
        try:
            import subprocess
            import sys
            
            # Try to install Pillow
            subprocess.check_call([sys.executable, "-m", "pip", "install", "Pillow"])
            print("✅ Pillow installed successfully!")
            
            from PIL import Image, ImageDraw, ImageFont
            create_hydrology_icon()
            
        except:
            print("❌ Could not install Pillow automatically.")
            print("\n📦 Manual installation:")
            print("  pip install Pillow")
            print("  OR")
            print("  python -m pip install Pillow")
            
            # Create simple version
            create_simple_icon()
    
    except Exception as e:
        print(f"❌ Error creating icon: {e}")
        create_simple_icon()
    
    print("\n" + "=" * 50)
    print("Place icon.png in your plugin folder.")
    print("The icon will appear in QGIS plugin manager and toolbar.")
    print("=" * 50)