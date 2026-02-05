"""
Generate a simple app icon for PJAudio
Creates a PNG icon with a microphone symbol
"""

import os
from pathlib import Path


def create_svg_icon():
    """Create SVG icon."""
    svg_content = '''<?xml version="1.0" encoding="UTF-8"?>
<svg width="256" height="256" viewBox="0 0 256 256" xmlns="http://www.w3.org/2000/svg">
  <!-- Background circle -->
  <circle cx="128" cy="128" r="120" fill="#4CAF50"/>
  
  <!-- Microphone body -->
  <rect x="98" y="48" width="60" height="100" rx="30" fill="white"/>
  
  <!-- Microphone stand -->
  <path d="M 68 130 Q 68 180 128 180 Q 188 180 188 130" 
        stroke="white" stroke-width="12" fill="none" stroke-linecap="round"/>
  
  <!-- Microphone base -->
  <line x1="128" y1="180" x2="128" y2="210" stroke="white" stroke-width="12" stroke-linecap="round"/>
  <line x1="98" y1="210" x2="158" y2="210" stroke="white" stroke-width="12" stroke-linecap="round"/>
  
  <!-- Sound waves -->
  <path d="M 200 100 Q 215 128 200 156" stroke="white" stroke-width="8" fill="none" stroke-linecap="round" opacity="0.8"/>
  <path d="M 220 80 Q 245 128 220 176" stroke="white" stroke-width="6" fill="none" stroke-linecap="round" opacity="0.6"/>
</svg>'''
    return svg_content


def create_png_icon():
    """Create a simple PNG icon using pure Python."""
    # PNG header and data for a simple 64x64 icon
    # This creates a basic green circle with white microphone shape
    
    width = 64
    height = 64
    
    # Create pixel data
    pixels = []
    
    center_x = width // 2
    center_y = height // 2
    radius = 28
    
    for y in range(height):
        row = []
        for x in range(width):
            # Distance from center
            dx = x - center_x
            dy = y - center_y
            dist = (dx * dx + dy * dy) ** 0.5
            
            if dist <= radius:
                # Inside the circle
                # Check if we're in the microphone area
                mic_x = x - center_x
                mic_y = y - center_y + 5
                
                # Microphone body (rounded rectangle)
                in_mic_body = abs(mic_x) <= 8 and -15 <= mic_y <= 10
                
                # Microphone stand
                in_stand = abs(mic_x) <= 2 and 10 < mic_y <= 18
                
                # Stand base
                in_base = abs(mic_x) <= 8 and 16 <= mic_y <= 20
                
                if in_mic_body or in_stand or in_base:
                    row.append((255, 255, 255, 255))  # White
                else:
                    row.append((76, 175, 80, 255))  # Green #4CAF50
            else:
                row.append((0, 0, 0, 0))  # Transparent
        
        pixels.append(row)
    
    return pixels, width, height


def pixels_to_png(pixels, width, height):
    """Convert pixels to PNG format (minimal implementation)."""
    import zlib
    import struct
    
    def make_chunk(chunk_type, data):
        chunk = chunk_type + data
        crc = zlib.crc32(chunk) & 0xffffffff
        return struct.pack('>I', len(data)) + chunk + struct.pack('>I', crc)
    
    # PNG signature
    signature = b'\x89PNG\r\n\x1a\n'
    
    # IHDR chunk
    ihdr_data = struct.pack('>IIBBBBB', width, height, 8, 6, 0, 0, 0)
    ihdr = make_chunk(b'IHDR', ihdr_data)
    
    # IDAT chunk (image data)
    raw_data = b''
    for row in pixels:
        raw_data += b'\x00'  # Filter type: None
        for r, g, b, a in row:
            raw_data += bytes([r, g, b, a])
    
    compressed = zlib.compress(raw_data, 9)
    idat = make_chunk(b'IDAT', compressed)
    
    # IEND chunk
    iend = make_chunk(b'IEND', b'')
    
    return signature + ihdr + idat + iend


def pixels_to_ico(pixels_list):
    """
    Convert multiple pixel arrays to ICO format.
    pixels_list: list of (pixels, width, height) tuples for different sizes
    """
    import struct
    
    def create_bmp_data(pixels, width, height):
        """Create BMP data for ICO (no file header, just DIB)."""
        # BMP InfoHeader (BITMAPINFOHEADER) - 40 bytes
        info_header = struct.pack('<IIIHHIIIIII',
            40,           # Header size
            width,        # Width
            height * 2,   # Height (doubled for ICO format - includes AND mask)
            1,            # Color planes
            32,           # Bits per pixel
            0,            # Compression (none)
            0,            # Image size (can be 0 for uncompressed)
            0,            # X pixels per meter
            0,            # Y pixels per meter
            0,            # Colors used
            0             # Important colors
        )
        
        # Pixel data (bottom-up, BGRA format)
        pixel_data = b''
        for row in reversed(pixels):
            for r, g, b, a in row:
                pixel_data += bytes([b, g, r, a])  # BGRA
        
        # AND mask (1 bit per pixel, rows padded to 4 bytes)
        and_mask = b''
        row_size = (width + 31) // 32 * 4  # Padded to 4 bytes
        for _ in range(height):
            and_mask += b'\x00' * row_size
        
        return info_header + pixel_data + and_mask
    
    # ICO header
    num_images = len(pixels_list)
    ico_header = struct.pack('<HHH', 0, 1, num_images)  # Reserved, Type (1=ICO), Count
    
    # Calculate offsets
    directory_size = 16 * num_images
    offset = 6 + directory_size
    
    # Build directory entries and image data
    directory = b''
    image_data = b''
    
    for pixels, width, height in pixels_list:
        bmp_data = create_bmp_data(pixels, width, height)
        
        # Directory entry (16 bytes each)
        entry = struct.pack('<BBBBHHII',
            width if width < 256 else 0,   # Width (0 means 256)
            height if height < 256 else 0,  # Height (0 means 256)
            0,                              # Color palette
            0,                              # Reserved
            1,                              # Color planes
            32,                             # Bits per pixel
            len(bmp_data),                  # Size of image data
            offset                          # Offset to image data
        )
        
        directory += entry
        image_data += bmp_data
        offset += len(bmp_data)
    
    return ico_header + directory + image_data


def create_scaled_icon(size):
    """Create icon at specific size."""
    width = size
    height = size
    
    pixels = []
    center_x = width // 2
    center_y = height // 2
    radius = int(width * 0.44)
    
    for y in range(height):
        row = []
        for x in range(width):
            dx = x - center_x
            dy = y - center_y
            dist = (dx * dx + dy * dy) ** 0.5
            
            if dist <= radius:
                # Scale microphone proportionally
                scale = width / 64
                mic_x = (x - center_x) / scale
                mic_y = (y - center_y + 5 * scale) / scale
                
                in_mic_body = abs(mic_x) <= 8 and -15 <= mic_y <= 10
                in_stand = abs(mic_x) <= 2 and 10 < mic_y <= 18
                in_base = abs(mic_x) <= 8 and 16 <= mic_y <= 20
                
                if in_mic_body or in_stand or in_base:
                    row.append((255, 255, 255, 255))
                else:
                    row.append((76, 175, 80, 255))
            else:
                row.append((0, 0, 0, 0))
        
        pixels.append(row)
    
    return pixels, width, height


def main():
    """Generate icon files."""
    # Get icons directory
    script_dir = Path(__file__).parent
    icons_dir = script_dir.parent / "src" / "resources" / "icons"
    icons_dir.mkdir(parents=True, exist_ok=True)
    
    print("Generating icons...")
    
    # Create SVG
    svg_path = icons_dir / "app_icon.svg"
    svg_content = create_svg_icon()
    with open(svg_path, "w", encoding="utf-8") as f:
        f.write(svg_content)
    print(f"  - Created: {svg_path}")
    
    # Create PNG
    png_path = icons_dir / "app_icon.png"
    pixels, width, height = create_png_icon()
    png_data = pixels_to_png(pixels, width, height)
    with open(png_path, "wb") as f:
        f.write(png_data)
    print(f"  - Created: {png_path}")
    
    # Create ICO (multiple sizes for Windows)
    ico_path = icons_dir / "app_icon.ico"
    icon_sizes = [16, 32, 48, 64, 128, 256]
    pixels_list = [create_scaled_icon(size) for size in icon_sizes]
    ico_data = pixels_to_ico(pixels_list)
    with open(ico_path, "wb") as f:
        f.write(ico_data)
    print(f"  - Created: {ico_path} (sizes: {icon_sizes})")
    
    print(f"\nIcons saved to: {icons_dir}")


if __name__ == "__main__":
    main()
