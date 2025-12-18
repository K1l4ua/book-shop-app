from PIL import Image
import collections

def get_hex(rgb):
    return '#%02x%02x%02x' % rgb

img_path = r"C:/Users/visha/.gemini/antigravity/brain/a005b1ba-3032-4e3b-94da-666eb237d7ba/uploaded_image_1766054938609.png"
img = Image.open(img_path)
width, height = img.size

# Sample 5 points horizontally across the middle of the image
y = height // 2
colors = []
for i in range(5):
    x = int((width / 5) * i + (width / 10))
    pixel = img.getpixel((x, y))
    # Handle if image has alpha
    if len(pixel) > 3:
        pixel = pixel[:3]
    colors.append(get_hex(pixel))

print("Colors found (Left to Right):")
for i, c in enumerate(colors):
    print(f"Color {i+1}: {c}")
