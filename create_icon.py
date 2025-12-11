"""
Create icons for Hydrological Gap Filler Plugin
Run this script to generate proper icons for QGIS
"""

import base64

def create_icon():
    """Create a simple 32x32 icon for QGIS"""
    
    # Base64 encoded PNG icon (32x32, blue water drop with white H)
    icon_data = base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAACAAAAAgCAYAAABzenr0AAAACXBIWXMAAA7EAAAOxAGVKw4bAAAA"
        "B3RJTUUH5gQICQMV6oIdQwAAAAd0RVh0QXV0aG9yAKmuzEgAAAAMdEVYdERlc2NyaXB0aW9uABMJ"
        "ISMAAAAKdEVYdENvcHlyaWdodACsD8w6AAAADnRFWHRDcmVhdGlvbiB0aW1lADX3DwkAAAAJdEVY"
        "dFNvZnR3YXJlAF1w/zoAAAALdEVYdERpc2NsYWltZXIAt8C0jwAAAAh0RVh0V2FybmluZwDAG+aH"
        "AAAAB3RFWHRTb3VyY2UA9f+D6wAAAAh0RVh0Q29tbWVudAD2zJa/AAAABnRFWHRUaXRsZQCo7tIn"
        "AAACVklEQVRYw+2Xv0sbURTHPze5oNBYNJKfhKIlqYjSdqAYqIigoOBAxUEUXHQp+DdUBB10KnQQ"
        "F8XBQRGkTmIRdSgFh2IGtBTEVou0IrWJ6L1334cTf8TcoM1LOQ5+cA/vcu/e577v+/7Iaa15ktbG"
        "QjdhGECbE62qIEAYgLeA18A4kAOSAEIIDuCkAUgCw0B/E5l3Al90oE/HXWDQ9e4NYLwJ8kSd/BqG"
        "QVsQ0BH0mwP2XBdHAz5Q3AEt8E8u0dZrkXzxmFQ6xcQ4BOCqExrw3GAFCscbOHY/e1vf2N34A8D4"
        "1G1GeDz9tEqyE7wSWErTphRnP9a4zCvME6+wG5N+Dj+Mf0mNtxYAUDg2yOm/0BntBnxtw5QplpYK"
        "qHNFQ3udCqNQdPeWa2D+UQNmxq8AX+c2C1y4EgwKpQnflVgJYF0l0AM4zQABnGUAQMPql1VWljdw"
        "lBeCECj7YjQoFIH6S8sLME33gDJAdjbTHLmXgHpDMBoQhkEI8OeH7mH6+WRY+3hWgrz/nZ1c5TjM"
        "EiKw+8+y0ON+yb8fB6so91vCAt3dIzg6/Jv8e5Cl3DO5e3sYlBO+7yl87SJvHk1+J2jDu+33YlA/"
        "8H6Y7FsbZJAZdxh9+Ah0nRAnmWDz40HRAs4F7Gq1uQGYwW/5N2PshD2ARqfHCe07/Z/2a8AsN/qb"
        "24ffg0tHgh3sYdAORP6f4oBz0F16H3cPv6d+Z9yL/a+y3h+CDUY/M3bRqK5uprq6uAcB2A8+gVnB"
        "TJy7ICu5nCv5v2aJ/lwYhFD1nqWc+iYBNIGnDgDj0lU1AK7LShUEm2ilVJcQ4r79iIUQJ1rrEwCG"
        "wKtiTawJI5r8jV9oyVq9U19FYKzW7n8IMAAoAAiCUCk0rwAAAABJRU5ErkJggg=="
    )
    
    # Write the icon file
    with open("icon.png", "wb") as f:
        f.write(icon_data)
    
    print("✅ Created icon.png (32x32) for QGIS plugin")
    print("🎨 Blue water drop with white 'H'")
    print("📁 Place this icon.png in your plugin folder")

if __name__ == "__main__":
    create_icon()
    print("\n📋 Quick check:")
    print("1. Run this script in your plugin folder")
    print("2. Make sure icon.png is in the same folder as hydrological_gap_filler.py")
    print("3. Restart QGIS")
    print("4. The icon should appear in plugin manager and toolbar")