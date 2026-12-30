import os
from PIL import Image

COVERS_DIR = "assets/covers"
TARGET_W, TARGET_H = 1280, 720
SAFE_RATIO = 0.70  # Logo alanın %70'ini kaplasın, kenarlarda rahat nefes boşluğu kalsın


def get_bg_color(img):
  """Köşe piksellerinden arka plan rengini otomatik alır."""
  rgba = img.convert("RGBA")
  px = rgba.load()
  w, h = rgba.size
  samples = [px[0, 0], px[w - 1, 0], px[0, h - 1], px[w - 1, h - 1]]
  # Şeffafsa Nuvio'ya yakışan koyu arka plan kullan
  opaque = [s for s in samples if s[3] > 200]
  if not opaque:
    return (16, 18, 24, 255)
  r = sum(s[0] for s in opaque) // len(opaque)
  g = sum(s[1] for s in opaque) // len(opaque)
  b = sum(s[2] for s in opaque) // len(opaque)
  return (r, g, b, 255)


def fix_image(path):
  img = Image.open(path).convert("RGBA")
  bg = get_bg_color(img)

  # Görseli en-boy oranını bozmadan güvenli alana sığdır
  max_w = int(TARGET_W * SAFE_RATIO)
  max_h = int(TARGET_H * SAFE_RATIO)
  img.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)

  canvas = Image.new("RGBA", (TARGET_W, TARGET_H), bg)
  x = (TARGET_W - img.width) // 2
  y = (TARGET_H - img.height) // 2
  canvas.paste(img, (x, y), img)

  out_path = os.path.splitext(path)[0] + ".webp"
  canvas.convert("RGB").save(out_path, "WEBP", quality=92)
  print(f"Düzeltildi: {out_path}")


if __name__ == "__main__":
  for fname in sorted(os.listdir(COVERS_DIR)):
    if fname.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
      fix_image(os.path.join(COVERS_DIR, fname))
