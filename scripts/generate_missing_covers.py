import io
import json
import os
import urllib.parse
import urllib.request
from PIL import Image, ImageDraw, ImageFont

TMDB_API_KEY = os.environ["TMDB_API_KEY"]
COVERS_DIR = "assets/covers"
W, H = 1280, 720
os.makedirs(COVERS_DIR, exist_ok=True)


def tmdb_get(path, params=None):
    params = params or {}
    params["api_key"] = TMDB_API_KEY
    url = f"https://api.themoviedb.org/3{path}?{urllib.parse.urlencode(params)}"
    with urllib.request.urlopen(url, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def download_image(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return Image.open(io.BytesIO(resp.read())).convert("RGBA")


def find_font(size):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def cover_exists(slug):
    for ext in ("webp", "png", "jpg", "jpeg"):
        if os.path.exists(os.path.join(COVERS_DIR, f"{slug}.{ext}")):
            return True
    return False


def make_cinematic_card(backdrop_img, title, out_path):
    # 16:9 kırparak tam doldur
    img = backdrop_img.convert("RGBA")
    ratio = max(W / img.width, H / img.height)
    new_size = (int(img.width * ratio), int(img.height * ratio))
    img = img.resize(new_size, Image.Resampling.LANCZOS)
    left = (img.width - W) // 2
    top = (img.height - H) // 2
    img = img.crop((left, top, left + W, top + H))

    # Koyu sinematik degrade (okunabilirlik için)
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_ov = ImageDraw.Draw(overlay)
    for y in range(H):
        # Üstte hafif, altta güçlü karartma
        alpha = int(85 + (y / H) * 115)
        draw_ov.line([(0, y), (W, y)], fill=(8, 10, 16, alpha))
    img = Image.alpha_composite(img, overlay)

    # Ortalanmış başlık (uzun başlıklarda font otomatik küçülür)
    draw = ImageDraw.Draw(img)
    font_size = 76 if len(title) <= 14 else (60 if len(title) <= 22 else 48)
    font = find_font(font_size)
    bbox = draw.textbbox((0, 0), title, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx, ty = (W - tw) // 2, (H - th) // 2

    # Hafif gölge + keskin beyaz yazı
    draw.text((tx + 3, ty + 4), title, font=font, fill=(0, 0, 0, 190))
    draw.text((tx, ty), title, font=font, fill=(255, 255, 255, 255))

    img.convert("RGB").save(out_path, "WEBP", quality=90)
    print(f"Oluşturuldu: {out_path}")


TARGETS = [
    # Öne Çıkanlar
    ("gundem-yeni-film", "Yeni Film", "/discover/movie", {"sort_by": "primary_release_date.desc", "vote_count.gte": 40}),
    ("gundem-yeni-dizi", "Yeni Dizi", "/discover/tv", {"sort_by": "first_air_date.desc", "vote_count.gte": 25}),
    ("gundem-populer-film", "Popüler Film", "/discover/movie", {"sort_by": "popularity.desc", "vote_count.gte": 200}),
    ("gundem-populer-dizi", "Popüler Dizi", "/discover/tv", {"sort_by": "popularity.desc", "vote_count.gte": 150}),
    # Yerli Yapımlar
    ("yerli-yeni-film", "Yeni Film", "/discover/movie", {"with_original_language": "tr", "sort_by": "primary_release_date.desc", "vote_count.gte": 5}),
    ("yerli-yeni-dizi", "Yeni Dizi", "/discover/tv", {"with_original_language": "tr", "sort_by": "first_air_date.desc", "vote_count.gte": 5}),
    ("yerli-populer-film", "Popüler Film", "/discover/movie", {"with_original_language": "tr", "sort_by": "popularity.desc", "vote_count.gte": 20}),
    ("yerli-populer-dizi", "Popüler Dizi", "/discover/tv", {"with_original_language": "tr", "sort_by": "popularity.desc", "vote_count.gte": 15}),
    # Belgeseller
    ("belgesel-populer-dizi", "Popüler Belgesel Serileri", "/discover/tv", {"with_genres": "99", "sort_by": "popularity.desc", "vote_count.gte": 20}),
    ("belgesel-yeni-dizi", "Yeni Belgesel Serileri", "/discover/tv", {"with_genres": "99", "sort_by": "first_air_date.desc", "vote_count.gte": 5}),
    ("belgesel-populer-film", "Popüler Belgesel Filmleri", "/discover/movie", {"with_genres": "99", "sort_by": "popularity.desc", "vote_count.gte": 30}),
    ("belgesel-yeni-film", "Yeni Belgesel Filmleri", "/discover/movie", {"with_genres": "99", "sort_by": "primary_release_date.desc", "vote_count.gte": 10}),
    # Türler
    ("aksiyon", "Aksiyon", "/discover/movie", {"with_genres": "28", "sort_by": "popularity.desc", "vote_count.gte": 300}),
    ("macera", "Macera", "/discover/movie", {"with_genres": "12", "sort_by": "popularity.desc", "vote_count.gte": 300}),
    ("animasyon", "Animasyon", "/discover/movie", {"with_genres": "16", "sort_by": "popularity.desc", "vote_count.gte": 300}),
    ("anime", "Anime", "/discover/tv", {"with_genres": "16", "with_original_language": "ja", "sort_by": "popularity.desc", "vote_count.gte": 100}),
    ("komedi", "Komedi", "/discover/movie", {"with_genres": "35", "sort_by": "popularity.desc", "vote_count.gte": 300}),
    ("suc", "Suç", "/discover/movie", {"with_genres": "80", "sort_by": "popularity.desc", "vote_count.gte": 300}),
    # Belgeseller (7 alt tür)
    ("belgesel-doga", "Doğa & Vahşi Yaşam", "/discover/tv", {"with_genres": "99", "sort_by": "popularity.desc", "vote_count.gte": 40}),
    ("belgesel-suc", "Gerçek Suç", "/discover/tv", {"with_genres": "99,80", "sort_by": "popularity.desc", "vote_count.gte": 15}),
    ("belgesel-tarih", "Tarih & Savaş", "/discover/movie", {"with_genres": "99,36", "sort_by": "popularity.desc", "vote_count.gte": 20}),
    ("belgesel-bilim", "Bilim & Uzay", "/discover/movie", {"with_genres": "99", "sort_by": "vote_average.desc", "vote_count.gte": 100}),
    ("belgesel-spor", "Spor", "/discover/movie", {"with_genres": "99", "sort_by": "popularity.desc", "vote_count.gte": 30}),
    ("belgesel-muzik", "Müzik & Sanat", "/discover/movie", {"with_genres": "99,10402", "sort_by": "popularity.desc", "vote_count.gte": 20}),
    ("belgesel-biyografi", "Biyografi & Toplum", "/discover/movie", {"with_genres": "99", "sort_by": "popularity.desc", "vote_count.gte": 60}),
    ("dram", "Dram", "/discover/movie", {"with_genres": "18", "sort_by": "popularity.desc", "vote_count.gte": 300}),
    ("aile", "Aile", "/discover/movie", {"with_genres": "10751", "sort_by": "popularity.desc", "vote_count.gte": 200}),
    ("fantastik", "Fantastik", "/discover/movie", {"with_genres": "14", "sort_by": "popularity.desc", "vote_count.gte": 300}),
    ("tarih", "Tarih", "/discover/movie", {"with_genres": "36", "sort_by": "popularity.desc", "vote_count.gte": 200}),
    ("korku", "Korku", "/discover/movie", {"with_genres": "27", "sort_by": "popularity.desc", "vote_count.gte": 200}),
    ("muzik", "Müzik", "/discover/movie", {"with_genres": "10402", "sort_by": "popularity.desc", "vote_count.gte": 100}),
    ("gizem", "Gizem", "/discover/movie", {"with_genres": "9648", "sort_by": "popularity.desc", "vote_count.gte": 200}),
    ("romantik", "Romantik", "/discover/movie", {"with_genres": "10749", "sort_by": "popularity.desc", "vote_count.gte": 200}),
    ("bilimkurgu", "Bilim Kurgu", "/discover/movie", {"with_genres": "878", "sort_by": "popularity.desc", "vote_count.gte": 300}),
    ("gerilim", "Gerilim", "/discover/movie", {"with_genres": "53", "sort_by": "popularity.desc", "vote_count.gte": 300}),
    ("savas", "Savaş", "/discover/movie", {"with_genres": "10752", "sort_by": "popularity.desc", "vote_count.gte": 200}),
    ("western", "Western", "/discover/movie", {"with_genres": "37", "sort_by": "popularity.desc", "vote_count.gte": 150}),
    ("reality", "Reality", "/discover/tv", {"with_genres": "10764", "sort_by": "popularity.desc", "vote_count.gte": 30}),
]


def main():
    used_backdrops = set()
    for slug, title, path, params in TARGETS:
        if cover_exists(slug):
            print(f"Atlandı (zaten var): {slug}")
            continue

        data = tmdb_get(path, params)
        chosen = None
        for item in data.get("results", []):
            bp = item.get("backdrop_path")
            if bp and bp not in used_backdrops:
                chosen = bp
                used_backdrops.add(bp)
                break

        if not chosen:
            print(f"Backdrop bulunamadı: {slug}")
            continue

        img = download_image(f"https://image.tmdb.org/t/p/w1280{chosen}")
        make_cinematic_card(img, title, os.path.join(COVERS_DIR, f"{slug}.webp"))


if __name__ == "__main__":
    main()
