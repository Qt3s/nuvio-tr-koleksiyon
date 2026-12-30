"""Kategori, tür ve koleksiyon kapaklarını sinematik bir tasarımla üretir.

- 1280x720 WebP çıktı
- TMDB arka plan görselleri (CDN üzerinden, API anahtarı gerekmez)
- Koyu degrade + kategori renginde kenar parlaması
- Sol altta büyük, büyük harf Montserrat başlık
- "Filmler" / "Diziler" gibi birleşik kapaklarda 3'lü kolaj

Kullanım: python scripts/generate_category_covers.py
"""

import os
import sys
import tempfile
import urllib.request
from PIL import Image, ImageDraw, ImageFont, ImageFilter

COVERS_DIR = "assets/covers"
W, H = 1280, 720
SCALE = 2

FONT_DIRS = [
    "/usr/share/fonts/julietaula-montserrat-fonts",
    "/usr/share/fonts/truetype/montserrat",
    "/usr/share/fonts/truetype/dejavu",
]
FONT_FILES = {
    "black": ["Montserrat-Black.otf", "Montserrat-ExtraBold.otf", "DejaVuSans-Bold.ttf"],
    "bold": ["Montserrat-Bold.otf", "Montserrat-SemiBold.otf", "DejaVuSans-Bold.ttf"],
}

# slug: (başlık, üst etiket, aksan rengi, arka plan görsel anahtarları)
# Görsel anahtarları BACKDROPS sözlüğündeki TMDB dosya yollarını kullanır.
COVERS = {
    # Öne Çıkanlar
    "gundem-filmler": ("Filmler", "ÖNE ÇIKANLAR", "#FB7185", ["gundem-filmler-1", "gundem-filmler-2", "gundem-filmler-3"]),
    "gundem-diziler": ("Diziler", "ÖNE ÇIKANLAR", "#FB7185", ["gundem-diziler-1", "gundem-diziler-2", "gundem-diziler-3"]),
    # Yerli Yapımlar
    "yerli-filmler": ("Yerli Filmler", "YERLİ YAPIMLAR", "#FB923C", ["yerli-filmler-1", "yerli-filmler-2", "yerli-filmler-3"]),
    "yerli-diziler": ("Yerli Diziler", "YERLİ YAPIMLAR", "#FB923C", ["yerli-diziler-1", "yerli-diziler-2", "yerli-diziler-3"]),
    # Belgeseller
    "belgesel-doga": ("Doğa & Vahşi Yaşam", "BELGESELLER", "#2DD4BF", ["belgesel-doga"]),
    "belgesel-suc": ("Gerçek Suç", "BELGESELLER", "#2DD4BF", ["belgesel-suc"]),
    "belgesel-tarih": ("Tarih & Savaş", "BELGESELLER", "#2DD4BF", ["belgesel-tarih"]),
    "belgesel-bilim": ("Bilim & Uzay", "BELGESELLER", "#2DD4BF", ["belgesel-bilim"]),
    "belgesel-spor": ("Spor", "BELGESELLER", "#2DD4BF", ["belgesel-spor"]),
    "belgesel-muzik": ("Müzik & Sanat", "BELGESELLER", "#2DD4BF", ["belgesel-muzik"]),
    "belgesel-biyografi": ("Biyografi & Toplum", "BELGESELLER", "#2DD4BF", ["belgesel-biyografi"]),
    # Eski belgesel kapakları (geriye dönük uyumluluk)
    "belgesel": ("Belgesel", "BELGESELLER", "#2DD4BF", ["belgesel-doga"]),
    "belgesel-populer-dizi": ("Popüler Belgesel Serileri", "BELGESELLER", "#2DD4BF", ["belgesel-doga"]),
    "belgesel-yeni-dizi": ("Yeni Belgesel Serileri", "BELGESELLER", "#2DD4BF", ["belgesel-bilim"]),
    "belgesel-populer-film": ("Popüler Belgesel Filmleri", "BELGESELLER", "#2DD4BF", ["belgesel-biyografi"]),
    "belgesel-yeni-film": ("Yeni Belgesel Filmleri", "BELGESELLER", "#2DD4BF", ["belgesel-tarih"]),
    # Türler
    "aksiyon": ("Aksiyon", "TÜRLER", "#F97316", ["aksiyon"]),
    "macera": ("Macera", "TÜRLER", "#EAB308", ["macera"]),
    "animasyon": ("Animasyon", "TÜRLER", "#EC4899", ["animasyon"]),
    "anime": ("Anime", "TÜRLER", "#8B5CF6", ["anime"]),
    "komedi": ("Komedi", "TÜRLER", "#FACC15", ["komedi"]),
    "suc": ("Suç", "TÜRLER", "#94A3B8", ["suc"]),
    "dram": ("Dram", "TÜRLER", "#A855F7", ["dram"]),
    "aile": ("Aile", "TÜRLER", "#22C55E", ["aile"]),
    "fantastik": ("Fantastik", "TÜRLER", "#6366F1", ["fantastik"]),
    "tarih": ("Tarih", "TÜRLER", "#D97706", ["tarih"]),
    "korku": ("Korku", "TÜRLER", "#DC2626", ["korku"]),
    "muzik": ("Müzik", "TÜRLER", "#D946EF", ["muzik"]),
    "gizem": ("Gizem", "TÜRLER", "#14B8A6", ["gizem"]),
    "romantik": ("Romantik", "TÜRLER", "#FB7185", ["romantik"]),
    "bilimkurgu": ("Bilim Kurgu", "TÜRLER", "#38BDF8", ["bilimkurgu"]),
    "gerilim": ("Gerilim", "TÜRLER", "#F43F5E", ["gerilim"]),
    "savas": ("Savaş", "TÜRLER", "#A8A29E", ["savas"]),
    "western": ("Western", "TÜRLER", "#F59E0B", ["western"]),
    "reality": ("Reality", "TÜRLER", "#A3E635", ["reality"]),
}

BACKDROPS = {
    "gundem-filmler-1": "24Ov8wnusgnzXwjV1eDm0Lzo5da.jpg",
    "gundem-filmler-2": "8ZTVqvKDQ8emSGUEMjsS4yHAwrp.jpg",
    "gundem-filmler-3": "cfT29Im5VDvjE0RpyKOSdCKZal7.jpg",
    "gundem-diziler-1": "9P4IIMYY3HifqeruZq0ZZ9g7YUi.jpg",
    "gundem-diziler-2": "lY2DhbA7Hy44fAKddr06UrXWWaQ.jpg",
    "gundem-diziler-3": "tsRy63Mu5cu8etL1X7ZLyf7UP1M.jpg",
    "yerli-filmler-1": "zrDLv2jGlL7mwkRKpw7oXNoCLhE.jpg",
    "yerli-filmler-2": "213Gdu9zjGsVeWQl6p5gJrBq8n8.jpg",
    "yerli-filmler-3": "ci8NMpK3HvuySQRGPMAPyBSlL7f.jpg",
    "yerli-diziler-1": "aCHCa6YScaZQ9tlGk6zoQmAkIRA.jpg",
    "yerli-diziler-2": "xtCzLQOocIajjQ5Mhwp834BQhVX.jpg",
    "yerli-diziler-3": "pF1OQe4zaXX9vOwxbxjZzws0CAe.jpg",
    "belgesel-doga": "mGcfMh6BndPUdKVvC5nLGKyZMa9.jpg",
    "belgesel-suc": "5B5hpcQ4hc6ywi1MiauLhs4liem.jpg",
    "belgesel-tarih": "sSeUT9uDlxgiKxmeqT93eUT1uUx.jpg",
    "belgesel-bilim": "2Nwbv0hrN8sThLvgooShcPqmFrO.jpg",
    "belgesel-spor": "kY0h95L73t7a6ev6Rv0aHSCtN7y.jpg",
    "belgesel-muzik": "8YiAnbmo8ARHNVt25Cp5fVt4rNd.jpg",
    "belgesel-biyografi": "iYqoT9VBGdGTuLl3cjfbG7ZXDkP.jpg",
    "aksiyon": "uT895WNwm0aIJRtGizcQhrejWUo.jpg",
    "macera": "zPACwR32amTNvzId9qyapCWXYDJ.jpg",
    "animasyon": "kVd3a9YeLGkoeR50jGEXM6EqseS.jpg",
    "anime": "mMtUybQ6hL24FXo0F3Z4j2KG7kZ.jpg",
    "komedi": "xHDynIimfsgj0ZOs0j5ma8v1vmM.jpg",
    "suc": "suaEOtk1N1sgg2MTM7oZd2cfVp3.jpg",
    "dram": "kXfqcdQKsToO0OUXHcrrNCHDBzO.jpg",
    "aile": "g7CHF8gTLGooTbP4GznIGwaqAGL.jpg",
    "fantastik": "z51Wzj94hvAIsWfknifKTqKJRwp.jpg",
    "tarih": "hND7xAaxxBgaIspp9iMsaEXOSTz.jpg",
    "korku": "ecKQlAEG95k62SMGhvX83oEqANK.jpg",
    "muzik": "fRGxZuo7jJUWQsVg9PREb98Aclp.jpg",
    "gizem": "jwBs4djVIe9Kz3Vu9rsI9aEEKWU.jpg",
    "romantik": "nlPCdZlHtRNcF6C9hzUH4ebmV1w.jpg",
    "bilimkurgu": "gNdLJU9TxrpGx4dkZidjys3fyy0.jpg",
    "gerilim": "rbZvGN1A1QyZuoKzhCw8QPmf2q0.jpg",
    "savas": "2lBOQK06tltt8SQaswgb8d657Mv.jpg",
    "western": "2oZklIzUbvZXXzIFzv7Hi68d6xf.jpg",
    "reality": "1oaj0RL4cM0WuUQJUuarpVWrhb0.jpg",
}

CACHE_DIR = os.path.join(tempfile.gettempdir(), "nuvio_cover_backdrops")


def find_font(weight, size):
    for folder in FONT_DIRS:
        for filename in FONT_FILES[weight]:
            path = os.path.join(folder, filename)
            if os.path.exists(path):
                return ImageFont.truetype(path, size)
    fallback = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    if os.path.exists(fallback):
        return ImageFont.truetype(fallback, size)
    return ImageFont.load_default()


def turkish_upper(text):
    return text.replace("i", "İ").replace("ı", "I").upper()


def get_backdrop(key):
    os.makedirs(CACHE_DIR, exist_ok=True)
    path = os.path.join(CACHE_DIR, key + ".jpg")
    if not os.path.exists(path) or os.path.getsize(path) < 10000:
        url = f"https://image.tmdb.org/t/p/w1280/{BACKDROPS[key]}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = resp.read()
        with open(path, "wb") as f:
            f.write(data)
    return Image.open(path).convert("RGB")


def cover_crop(img, tw, th):
    ratio = max(tw / img.width, th / img.height)
    nw, nh = int(img.width * ratio), int(img.height * ratio)
    img = img.resize((nw, nh), Image.Resampling.LANCZOS)
    left = (nw - tw) // 2
    top = (nh - th) // 2
    return img.crop((left, top, left + tw, top + th))


def make_overlay():
    """Sol-alt odaklı koyu degrade; başlık okunabilirliği için."""
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = overlay.load()
    for y in range(H):
        ty = max(0.0, (y / H - 0.25) / 0.75)
        a_bottom = (ty**1.7) * 238
        for x in range(W):
            tx = max(0.0, (0.72 - x / W) / 0.72)
            a_left = (tx**1.5) * 150
            a_top = 15
            a = 255 - (255 - a_bottom) * (255 - a_left) * (255 - a_top) / (255 * 255)
            px[x, y] = (4, 6, 12, int(a))
    return overlay


OVERLAY = make_overlay()


def blend_triptych(images):
    """Üç arka planı yumuşak geçişli dikey paneller halinde birleştirir."""
    panels = [(0, 470), (380, 855), (765, 1280)]
    canvas = Image.new("RGB", (W, H), (0, 0, 0))
    feather = 75
    for idx, (img, (x0, x1)) in enumerate(zip(images, panels)):
        pw = x1 - x0
        panel = cover_crop(img, pw, H)
        mask = Image.new("L", (pw, H), 0)
        mp = mask.load()
        for x in range(pw):
            a = 255
            if idx > 0 and x < feather:
                a = int(255 * (x / feather) ** 1.2)
            if idx < 2 and x >= pw - feather:
                a = min(a, int(255 * ((pw - x) / feather) ** 1.2))
            for y in range(H):
                mp[x, y] = a
        canvas.paste(panel, (x0, 0), mask)
    return canvas


def make_cover(slug, title, section, accent_hex, image_keys):
    accent = tuple(int(accent_hex[i : i + 2], 16) for i in (1, 3, 5)) + (255,)
    images = [get_backdrop(key) for key in image_keys]
    if len(images) == 1:
        bg = cover_crop(images[0], W, H)
    else:
        bg = blend_triptych(images)
    bg = Image.alpha_composite(bg.convert("RGBA"), OVERLAY)

    # Metin ve kenar parlaması 2x katmanda çizilir, sonra küçültülür
    layer = Image.new("RGBA", (W * SCALE, H * SCALE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)

    # Sol üst: kategori etiketi + kısa aksan çizgisi
    section_text = turkish_upper(section)
    label_font = find_font("bold", 21 * SCALE)
    label_x, label_y = 64 * SCALE, 64 * SCALE
    tracking = 5 * SCALE
    x = label_x
    for ch in section_text:
        draw.text((x, label_y), ch, font=label_font, fill=accent)
        x += draw.textlength(ch, font=label_font) + tracking
    draw.rounded_rectangle(
        [label_x, label_y + 36 * SCALE, label_x + 40 * SCALE, label_y + 40 * SCALE],
        radius=2 * SCALE,
        fill=accent,
    )

    # Sol alt: büyük başlık, genişliğe göre otomatik boyut
    title_text = turkish_upper(title)
    max_w = (W - 128) * SCALE
    size = 150
    while size > 64:
        font = find_font("black", size * SCALE)
        if draw.textlength(title_text, font=font) <= max_w:
            break
        size -= 2
    font = find_font("black", size * SCALE)
    bbox = draw.textbbox((0, 0), title_text, font=font)
    tx = 64 * SCALE - bbox[0]
    ty = (H - 52) * SCALE - bbox[3]

    # Başlık gölgesi
    shadow = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    shadow_draw = ImageDraw.Draw(shadow)
    shadow_draw.text((tx + 3 * SCALE, ty + 5 * SCALE), title_text, font=font, fill=(0, 0, 0, 220))
    shadow = shadow.filter(ImageFilter.GaussianBlur(10 * SCALE))
    layer = Image.alpha_composite(layer, shadow)
    draw = ImageDraw.Draw(layer)
    if title_text.startswith("YERLİ "):
        prefix = "YERLİ"
        rest = title_text[len(prefix) :]
        prefix_w = draw.textlength(prefix, font=font)
        draw.text((tx, ty), prefix, font=font, fill=accent)
        draw.text((tx + prefix_w, ty), rest, font=font, fill=(255, 255, 255, 255))
    else:
        draw.text((tx, ty), title_text, font=font, fill=(255, 255, 255, 255))

    # Kenar parlaması: sol ve sağ dikey aksan çizgileri
    edge = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    glow = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    edge_draw = ImageDraw.Draw(edge)
    glow_draw = ImageDraw.Draw(glow)
    for y in range(H * SCALE):
        t = abs(y / (H * SCALE - 1) - 0.5) * 2
        a = int(255 * (1 - t**2) ** 0.8)
        if a <= 0:
            continue
        left_col = (accent[0], accent[1], accent[2], a)
        right_col = (accent[0], accent[1], accent[2], int(a * 0.85))
        edge_draw.line([(0, y), (3 * SCALE, y)], fill=left_col)
        edge_draw.line([(W * SCALE - 3 * SCALE, y), (W * SCALE, y)], fill=right_col)
        glow_draw.line([(0, y), (10 * SCALE, y)], fill=(accent[0], accent[1], accent[2], int(a * 0.75)))
        glow_draw.line(
            [(W * SCALE - 10 * SCALE, y), (W * SCALE, y)],
            fill=(accent[0], accent[1], accent[2], int(a * 0.55)),
        )
    glow = glow.filter(ImageFilter.GaussianBlur(16 * SCALE))
    layer = Image.alpha_composite(layer, glow)
    layer = Image.alpha_composite(layer, edge)
    layer = layer.resize((W, H), Image.Resampling.LANCZOS)

    out = Image.alpha_composite(bg, layer).convert("RGB")
    out_path = os.path.join(COVERS_DIR, f"{slug}.webp")
    out.save(out_path, "WEBP", quality=92, method=6)
    print(f"Oluşturuldu: {out_path}")


def main():
    os.makedirs(COVERS_DIR, exist_ok=True)
    selected = sys.argv[1:] or list(COVERS.keys())
    for slug in selected:
        title, section, accent, keys = COVERS[slug]
        make_cover(slug, title, section, accent, keys)


if __name__ == "__main__":
    main()
