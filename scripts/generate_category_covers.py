"""Kategori, tür ve koleksiyon kapaklarını modern, minimalist bir tasarımla üretir.

Platform kapakları (beyaz zemin + marka logosu) korunur. Bu script yalnızca
kategori/tür kapaklarını üretir: beyaz zemin, Montserrat tipografi, üstte
kategori etiketi ve ona eşlik eden renk aksanı.
"""

import os
from PIL import Image, ImageDraw, ImageFont

COVERS_DIR = "assets/covers"
W, H = 1280, 720
SCALE = 2  # Metin ve şekillerde pürüzsüz kenarlar için yüksek çözünürlükte çiz

BG = (255, 255, 255, 255)
INK = (10, 10, 12, 255)

FONT_DIRS = [
    "/usr/share/fonts/julietaula-montserrat-fonts",
    "/usr/share/fonts/truetype/montserrat",
    "/usr/share/fonts/truetype/dejavu",
]
FONT_FILES = {
    "black": ["Montserrat-Black.otf", "Montserrat-ExtraBold.otf", "DejaVuSans-Bold.ttf"],
    "bold": ["Montserrat-Bold.otf", "Montserrat-SemiBold.otf", "DejaVuSans-Bold.ttf"],
    "medium": ["Montserrat-Medium.otf", "Montserrat-Regular.otf", "DejaVuSans.ttf"],
}

SECTION_ACCENTS = {
    "ÖNE ÇIKANLAR": "#E11D48",
    "YERLİ YAPIMLAR": "#EA580C",
    "BELGESELLER": "#0D9488",
}

# (slug, üst etiket, başlık, aksan rengi)
COVERS = [
    # Öne Çıkanlar
    ("gundem-yeni-film", "ÖNE ÇIKANLAR", "Yeni Film", "#E11D48"),
    ("gundem-yeni-dizi", "ÖNE ÇIKANLAR", "Yeni Dizi", "#E11D48"),
    ("gundem-populer-film", "ÖNE ÇIKANLAR", "Popüler Film", "#E11D48"),
    ("gundem-populer-dizi", "ÖNE ÇIKANLAR", "Popüler Dizi", "#E11D48"),
    # Yerli Yapımlar
    ("yerli-yeni-film", "YERLİ YAPIMLAR", "Yeni Film", "#EA580C"),
    ("yerli-yeni-dizi", "YERLİ YAPIMLAR", "Yeni Dizi", "#EA580C"),
    ("yerli-populer-film", "YERLİ YAPIMLAR", "Popüler Film", "#EA580C"),
    ("yerli-populer-dizi", "YERLİ YAPIMLAR", "Popüler Dizi", "#EA580C"),
    # Belgeseller
    ("belgesel-doga", "BELGESELLER", "Doğa & Vahşi Yaşam", "#0D9488"),
    ("belgesel-suc", "BELGESELLER", "Gerçek Suç", "#0D9488"),
    ("belgesel-tarih", "BELGESELLER", "Tarih & Savaş", "#0D9488"),
    ("belgesel-bilim", "BELGESELLER", "Bilim & Uzay", "#0D9488"),
    ("belgesel-spor", "BELGESELLER", "Spor", "#0D9488"),
    ("belgesel-muzik", "BELGESELLER", "Müzik & Sanat", "#0D9488"),
    ("belgesel-biyografi", "BELGESELLER", "Biyografi & Toplum", "#0D9488"),
    # Eski belgesel kapakları (geriye dönük uyumluluk)
    ("belgesel", "BELGESELLER", "Belgesel", "#0D9488"),
    ("belgesel-populer-dizi", "BELGESELLER", "Popüler Belgesel Serileri", "#0D9488"),
    ("belgesel-yeni-dizi", "BELGESELLER", "Yeni Belgesel Serileri", "#0D9488"),
    ("belgesel-populer-film", "BELGESELLER", "Popüler Belgesel Filmleri", "#0D9488"),
    ("belgesel-yeni-film", "BELGESELLER", "Yeni Belgesel Filmleri", "#0D9488"),
    # Türler
    ("aksiyon", "TÜRLER", "Aksiyon", "#DC2626"),
    ("macera", "TÜRLER", "Macera", "#EA580C"),
    ("animasyon", "TÜRLER", "Animasyon", "#DB2777"),
    ("anime", "TÜRLER", "Anime", "#7C3AED"),
    ("komedi", "TÜRLER", "Komedi", "#CA8A04"),
    ("suc", "TÜRLER", "Suç", "#475569"),
    ("dram", "TÜRLER", "Dram", "#9333EA"),
    ("aile", "TÜRLER", "Aile", "#16A34A"),
    ("fantastik", "TÜRLER", "Fantastik", "#4F46E5"),
    ("tarih", "TÜRLER", "Tarih", "#92400E"),
    ("korku", "TÜRLER", "Korku", "#1F2937"),
    ("muzik", "TÜRLER", "Müzik", "#C026D3"),
    ("gizem", "TÜRLER", "Gizem", "#0F766E"),
    ("romantik", "TÜRLER", "Romantik", "#E11D48"),
    ("bilimkurgu", "TÜRLER", "Bilim Kurgu", "#0284C7"),
    ("gerilim", "TÜRLER", "Gerilim", "#991B1B"),
    ("savas", "TÜRLER", "Savaş", "#57534E"),
    ("western", "TÜRLER", "Western", "#B45309"),
    ("reality", "TÜRLER", "Reality", "#65A30D"),
]


def hex_to_rgba(value):
    value = value.lstrip("#")
    return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4)) + (255,)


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


def draw_tracked_text(draw, xy, text, font, fill, tracking=0, anchor_center_x=None):
    widths = [draw.textlength(ch, font=font) for ch in text]
    total = sum(widths) + tracking * max(len(text) - 1, 0)
    x, y = xy
    if anchor_center_x is not None:
        x = anchor_center_x - total / 2
    for ch, ch_w in zip(text, widths):
        draw.text((x, y), ch, font=font, fill=fill)
        x += ch_w + tracking
    return total


def measure_tracked_text(draw, text, font, tracking=0):
    return sum(draw.textlength(ch, font=font) for ch in text) + tracking * max(len(text) - 1, 0)


def fit_font(draw, text, weight, start_size, max_width, min_size=56, tracking_ratio=0.0):
    size = start_size
    while size > min_size:
        font = find_font(weight, size)
        tracking = size * tracking_ratio
        if measure_tracked_text(draw, text, font, tracking) <= max_width:
            return font, tracking
        size -= 2
    font = find_font(weight, min_size)
    return font, min_size * tracking_ratio


def make_minimal_cover(title, section, accent_hex, out_path):
    s = SCALE
    layer = Image.new("RGBA", (W * s, H * s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    accent = hex_to_rgba(accent_hex)
    cx = (W * s) // 2

    # Üst etiket: küçük, harf aralıklı, büyük harf
    label_font = find_font("bold", 22 * s)
    label_tracking = 7 * s
    label_y = 180 * s
    draw_tracked_text(draw, (0, label_y), section, label_font, accent, label_tracking, anchor_center_x=cx)

    # İnce aksan çizgisi
    line_w, line_h = 44 * s, 4 * s
    line_y = label_y + 48 * s
    draw.rounded_rectangle(
        [cx - line_w // 2, line_y, cx + line_w // 2, line_y + line_h],
        radius=line_h // 2,
        fill=accent,
    )

    # Başlık: "&" içerenlerde iki satır, "&" aksan renginde
    max_text_w = 1040 * s
    if " & " in title:
        first, rest_title = title.split(" & ", 1)
        second = f"& {rest_title}"
        size = 108
        while size > 56:
            font = find_font("black", size * s)
            if max(
                draw.textlength(first, font=font),
                draw.textlength(second, font=font),
            ) <= max_text_w:
                break
            size -= 2
        font = find_font("black", size * s)
        line_gap = int(size * s * 1.1)
        blocks = [(first, font, INK, line_gap), (second, font, accent, line_gap)]
    else:
        max_size = 150 if len(title) <= 10 else 124
        font, _ = fit_font(draw, title, "black", max_size * s, max_text_w, min_size=56 * s)
        blocks = [(title, font, INK, int(font.size * 1.12))]

    y = line_y + 52 * s
    for idx, (text, font, fill, line_h) in enumerate(blocks):
        if " & " in title and idx == 1:
            # "&" aksan renginde, devamı koyu renkte
            amp = "&"
            rest = text[len("&") :]
            amp_w = draw.textlength(amp, font=font)
            rest_w = draw.textlength(rest, font=font)
            x = cx - (amp_w + rest_w) / 2
            draw.text((x, y), amp, font=font, fill=accent)
            draw.text((x + amp_w, y), rest, font=font, fill=INK)
        else:
            draw.text((cx, y), text, font=font, fill=fill, anchor="ma")
        y += line_h

    # İçeriği beyaz tuval üzerinde dikey olarak ortala
    bbox = layer.getbbox()
    canvas = Image.new("RGBA", (W * s, H * s), BG)
    if bbox:
        content_h = bbox[3] - bbox[1]
        dy = int((H * s - content_h) / 2 - bbox[1] - 0.01 * H * s)
        canvas.paste(layer, (0, dy), layer)

    out = canvas.resize((W, H), Image.Resampling.LANCZOS).convert("RGB")
    out.save(out_path, "WEBP", quality=92, method=6)
    print(f"Oluşturuldu: {out_path}")


def main():
    os.makedirs(COVERS_DIR, exist_ok=True)
    for slug, section, title, accent in COVERS:
        out_path = os.path.join(COVERS_DIR, f"{slug}.webp")
        make_minimal_cover(title, section, accent, out_path)


if __name__ == "__main__":
    main()
