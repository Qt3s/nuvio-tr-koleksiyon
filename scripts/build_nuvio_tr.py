import json
import os
import urllib.parse
import urllib.request

TMDB_API_KEY = os.environ["TMDB_API_KEY"]
ASSETS_BASE_URL = "https://raw.githubusercontent.com/Qt3s/nuvio-tr-koleksiyon/main/assets"
BASE_URL = "https://api.themoviedb.org/3"

os.makedirs("dist", exist_ok=True)


def find_local_asset(subfolder, slug, exts):
    for ext in exts:
        path = os.path.join("assets", subfolder, f"{slug}.{ext}")
        if os.path.exists(path):
            return f"{ASSETS_BASE_URL}/{subfolder}/{slug}.{ext}"
    return None


def tmdb_get(path, params=None):
    params = params or {}
    params["api_key"] = TMDB_API_KEY
    url = f"{BASE_URL}{path}?{urllib.parse.urlencode(params)}"
    with urllib.request.urlopen(url, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))

def find_keyword_id(query):
  data = tmdb_get("/search/keyword", {"query": query})
  results = data.get("results", [])
  return str(results[0]["id"]) if results else None


def join_keywords(queries):
  ids = []
  for q in queries:
    kid = find_keyword_id(q)
    if kid and kid not in ids:
      ids.append(kid)
  return "|".join(ids)
  

def get_watch_providers(region):
    movie_p = tmdb_get("/watch/providers/movie", {"watch_region": region, "language": "tr-TR"}).get("results", [])
    tv_p = tmdb_get("/watch/providers/tv", {"watch_region": region, "language": "tr-TR"}).get("results", [])
    providers = {}
    for p in movie_p + tv_p:
        key = p["provider_name"].lower().strip()
        providers[key] = {
            "id": str(p["provider_id"]),
            "name": p["provider_name"],
            "region": region,
            "logo": f"https://image.tmdb.org/t/p/original{p['logo_path']}" if p.get("logo_path") else None,
        }
    return providers


def scan_tr_networks(pages=12):
    networks = {}
    for page in range(1, pages + 1):
        data = tmdb_get(
            "/discover/tv",
            {"with_original_language": "tr", "sort_by": "popularity.desc", "page": page},
        )
        for item in data.get("results", []):
            detail = tmdb_get(f"/tv/{item['id']}", {"language": "tr-TR"})
            backdrop = (
                f"https://image.tmdb.org/t/p/original{detail['backdrop_path']}"
                if detail.get("backdrop_path")
                else None
            )
            for n in detail.get("networks", []):
                nid = str(n["id"])
                if nid not in networks:
                    networks[nid] = {
                        "id": nid,
                        "name": n["name"],
                        "logo": f"https://image.tmdb.org/t/p/original{n['logo_path']}" if n.get("logo_path") else None,
                        "sample_backdrop": backdrop,
                        "count": 1,
                    }
                else:
                    networks[nid]["count"] += 1
    return networks


def match_provider(data_dict, keywords, excludes=None):
    excludes = [e.lower() for e in (excludes or ["channel", "store", "addon"])]
    for kw in keywords:
        kl = kw.lower()
        for val in data_dict.values():
            if val["name"].lower().strip() == kl:
                return val
    for kw in keywords:
        kl = kw.lower()
        for val in data_dict.values():
            name = val["name"].lower().strip()
            if any(ex in name for ex in excludes):
                continue
            if kl in name:
                return val
    return None


def match_network(data_dict, keywords):
    for kw in keywords:
        kl = kw.lower()
        for val in data_dict.values():
            if val["name"].lower().strip() == kl:
                return val
    for kw in keywords:
        kl = kw.lower()
        for val in data_dict.values():
            if kl in val["name"].lower():
                return val
    return None


def tmdb_source(title, media_type, sort_by, filters):
    return {
        "provider": "tmdb",
        "tmdbSourceType": "DISCOVER",
        "mediaType": media_type,
        "title": title,
        "sortBy": sort_by,
        "tmdbId": None,
        "filters": filters,
    }


def four_way_sources(movie_filters=None, tv_filters=None):
    sources = []
    if movie_filters is not None:
        sources.append(tmdb_source("Yeni Film", "MOVIE", "primary_release_date.desc", movie_filters))
    if tv_filters is not None:
        sources.append(tmdb_source("Yeni Dizi", "TV", "first_air_date.desc", tv_filters))
    if movie_filters is not None:
        sources.append(tmdb_source("Popüler Film", "MOVIE", "popularity.desc", movie_filters))
    if tv_filters is not None:
        sources.append(tmdb_source("Popüler Dizi", "TV", "popularity.desc", tv_filters))
    return sources


def folder_obj(slug, title, sources, fallback_cover=None, fallback_backdrop=None):
    custom_cover = find_local_asset("covers", slug, ["webp", "png", "jpg"])
    custom_anim = find_local_asset("animations", slug, ["webp", "gif"])
    custom_backdrop = find_local_asset("backdrops", slug, ["webp", "png", "jpg"])
    custom_logo = find_local_asset("logos", slug, ["png", "webp"])

    return {
        "id": f"fld-{slug}",
        "title": title,
        "coverImageUrl": custom_cover or fallback_cover,
        "heroBackdropUrl": custom_backdrop or fallback_backdrop,
        "titleLogoUrl": custom_logo,
        "hideTitle": False,  # Kendi kapağın olanlarda gizlemek için: bool(custom_cover or custom_anim)
        "focusGifEnabled": bool(custom_anim),
        "focusGifUrl": custom_anim,
        "sources": sources,
    }


def collection_obj(cid, title, folders, pin=False):
    return {
        "id": cid,
        "title": title,
        "pinToTop": pin,
        "showAllTab": True,
        "viewMode": "FOLLOW_LAYOUT",
        "focusGlowEnabled": True,
        "folders": folders,
    }


def build():
    print("1/3 TR ve US watch provider listeleri çekiliyor...")
    providers_tr = get_watch_providers("TR")
    providers_us = get_watch_providers("US")

    print("2/3 Yerli dijital platform network ID'leri taranıyor...")
    networks = scan_tr_networks(pages=12)

    with open("dist/tr_bulunan_idler.json", "w", encoding="utf-8") as f:
        json.dump(
            {
                "providers_tr": providers_tr,
                "providers_us": providers_us,
                "networks_tr": networks,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    # 1) Öne Çıkanlar (Global + Türk birlikte)
    col_featured = collection_obj(
        "col-gundem",
        "Öne Çıkanlar",
        [
            folder_obj(
                "gundem-yeni-film",
                "Yeni Film",
                [tmdb_source("Yeni Film", "MOVIE", "primary_release_date.desc", {"voteCountGte": 30})],
            ),
            folder_obj(
                "gundem-yeni-dizi",
                "Yeni Dizi",
                [tmdb_source("Yeni Dizi", "TV", "first_air_date.desc", {"voteCountGte": 20})],
            ),
            folder_obj(
                "gundem-populer-film",
                "Popüler Film",
                [tmdb_source("Popüler Film", "MOVIE", "popularity.desc", {"voteCountGte": 100})],
            ),
            folder_obj(
                "gundem-populer-dizi",
                "Popüler Dizi",
                [tmdb_source("Popüler Dizi", "TV", "popularity.desc", {"voteCountGte": 100})],
            ),
        ],
        pin=True,
    )

    # 2) Yerli Yapımlar (Tek yapı)
    col_yerli = collection_obj(
        "col-yerli-yapimlar",
        "Yerli Yapımlar",
        [
            folder_obj(
                "yerli-yeni-film",
                "Yeni Film",
                [tmdb_source("Yeni Türk Filmleri", "MOVIE", "primary_release_date.desc", {"withOriginalLanguage": "tr", "voteCountGte": 5})],
            ),
            folder_obj(
                "yerli-yeni-dizi",
                "Yeni Dizi",
                [tmdb_source("Yeni Yerli Diziler", "TV", "first_air_date.desc", {"withOriginalLanguage": "tr"})],
            ),
            folder_obj(
                "yerli-populer-film",
                "Popüler Film",
                [tmdb_source("Popüler Türk Filmleri", "MOVIE", "popularity.desc", {"withOriginalLanguage": "tr", "voteCountGte": 10})],
            ),
            folder_obj(
                "yerli-populer-dizi",
                "Popüler Dizi",
                [tmdb_source("Popüler Yerli Diziler", "TV", "popularity.desc", {"withOriginalLanguage": "tr"})],
            ),
        ],
    )

    # 3) Yerel Platformlar (Tabii, GAIN, Exxen, PuhuTV, TOD)
    local_targets = [
        ("tabii", "Tabii", ["tabii"]),
        ("gain", "GAIN", ["gain", "gaİn"]),
        ("exxen", "Exxen", ["exxen"]),
        ("puhutv", "PuhuTV", ["puhutv", "puhu tv"]),
        ("tod", "TOD", ["tod"]),
    ]
    local_folders = []
    for slug, label, kws in local_targets:
        net = match_network(networks, kws)
        prov = match_provider(providers_tr, kws)
        sources = []
        if prov:
            pf = {"withWatchProviders": prov["id"], "watchRegion": "TR"}
            sources.append(tmdb_source("Yeni Film", "MOVIE", "primary_release_date.desc", pf))
            sources.append(tmdb_source("Popüler Film", "MOVIE", "popularity.desc", pf))
        if net:
            nf = {"withNetworks": net["id"]}
            sources.append(tmdb_source("Yeni Dizi", "TV", "first_air_date.desc", nf))
            sources.append(tmdb_source("Popüler Dizi", "TV", "popularity.desc", nf))
        elif prov:
            pf = {"withWatchProviders": prov["id"], "watchRegion": "TR"}
            sources.append(tmdb_source("Yeni Dizi", "TV", "first_air_date.desc", pf))
            sources.append(tmdb_source("Popüler Dizi", "TV", "popularity.desc", pf))

        if sources:
            cover = (prov or {}).get("logo") or (net or {}).get("logo")
            local_folders.append(
                folder_obj(
                    slug,
                    label,
                    sources,
                    fallback_cover=cover,
                    fallback_backdrop=(net or {}).get("sample_backdrop"),
                )
            )

    col_local = collection_obj("col-yerel-platformlar", "Yerel Platformlar", local_folders)

    # 4) Global Platformlar (Shudder ve Pluto TV kaldırıldı)
    global_targets = [
        ("netflix", "Netflix", ["netflix"]),
        ("disney", "Disney+", ["disney plus"]),
        ("prime", "Amazon Prime Video", ["amazon prime video"]),
        ("hbomax", "HBO Max", ["hbo max", "max"]),
        ("appletv", "Apple TV+", ["apple tv+", "apple tv"]),
        ("hulu", "Hulu", ["hulu"]),
        ("paramount", "Paramount+", ["paramount plus", "paramount+"]),
        ("peacock", "Peacock", ["peacock", "peacock premium"]),
        ("discovery", "Discovery+", ["discovery+", "discovery plus"]),
        ("crunchyroll", "Crunchyroll", ["crunchyroll"]),
        ("mubi", "MUBI", ["mubi"]),
        ("starz", "Starz", ["starz"]),
        ("amcplus", "AMC+", ["amc+"]),
        ("mgmplus", "MGM+", ["mgm plus", "mgm+"]),
        ("tubi", "Tubi", ["tubi", "tubi tv"]),
        ("rakuten", "Rakuten TV", ["rakuten tv"]),
    ]
    global_folders = []
    for slug, label, kws in global_targets:
        prov = match_provider(providers_tr, kws) or match_provider(providers_us, kws)
        if prov:
            pf = {"withWatchProviders": prov["id"], "watchRegion": prov["region"]}
            global_folders.append(
                folder_obj(
                    slug,
                    label,
                    four_way_sources(movie_filters=pf, tv_filters=pf),
                    fallback_cover=prov.get("logo"),
                )
            )

    col_global = collection_obj("col-global-platformlar", "Global Platformlar", global_folders)

# 4.5) Belgeseller (Kaptain gibi 7 alt tür — her birinde Yeni/Popüler Film & Dizi)
    kw_nature = join_keywords(["nature", "wildlife"])
    kw_science = join_keywords(["science", "space"])
    kw_sports = join_keywords(["sports", "football", "basketball"])
    kw_music = join_keywords(["music", "musician"])
    kw_bio = join_keywords(["biography", "society"])

    doc_defs = [
        (
            "belgesel-doga",
            "Doğa & Vahşi Yaşam",
            {"withGenres": "99", "withKeywords": kw_nature, "voteCountGte": 5},
            {"withGenres": "99", "withKeywords": kw_nature, "voteCountGte": 3},
        ),
        (
            "belgesel-suc",
            "Gerçek Suç",
            {"withGenres": "99,80", "voteCountGte": 5},
            {"withGenres": "99,80", "voteCountGte": 3},
        ),
        (
            "belgesel-tarih",
            "Tarih & Savaş",
            {"withGenres": "99,36", "voteCountGte": 5},
            {"withGenres": "99,10768", "voteCountGte": 3},
        ),
        (
            "belgesel-bilim",
            "Bilim & Uzay",
            {"withGenres": "99", "withKeywords": kw_science, "voteCountGte": 5},
            {"withGenres": "99", "withKeywords": kw_science, "voteCountGte": 3},
        ),
        (
            "belgesel-spor",
            "Spor",
            {"withGenres": "99", "withKeywords": kw_sports, "voteCountGte": 5},
            {"withGenres": "99", "withKeywords": kw_sports, "voteCountGte": 3},
        ),
        (
            "belgesel-muzik",
            "Müzik & Sanat",
            {"withGenres": "99,10402", "voteCountGte": 5},
            {"withGenres": "99", "withKeywords": kw_music, "voteCountGte": 3},
        ),
        (
            "belgesel-biyografi",
            "Biyografi & Toplum",
            {"withGenres": "99", "withKeywords": kw_bio, "voteCountGte": 5},
            {"withGenres": "99", "withKeywords": kw_bio, "voteCountGte": 3},
        ),
    ]
    col_docs = collection_obj(
        "col-belgeseller",
        "Belgeseller",
        [
            folder_obj(slug, label, four_way_sources(mf, tf))
            for slug, label, mf, tf in doc_defs
        ],
    )
    # 5) Türler (Kaptain gibi ayrı ayrı, 4'lü yapı)
    genre_defs = [
        ("aksiyon", "Aksiyon", {"withGenres": "28", "voteCountGte": 50}, {"withGenres": "10759", "voteCountGte": 30}),
        ("macera", "Macera", {"withGenres": "12", "voteCountGte": 50}, {"withGenres": "10759", "voteCountGte": 30}),
        ("animasyon", "Animasyon", {"withGenres": "16", "voteCountGte": 50}, {"withGenres": "16", "voteCountGte": 30}),
        ("anime", "Anime", {"withGenres": "16", "withOriginalLanguage": "ja", "voteCountGte": 25}, {"withGenres": "16", "withOriginalLanguage": "ja", "voteCountGte": 20}),
        ("komedi", "Komedi", {"withGenres": "35", "voteCountGte": 50}, {"withGenres": "35", "voteCountGte": 30}),
        ("suc", "Suç", {"withGenres": "80", "voteCountGte": 50}, {"withGenres": "80", "voteCountGte": 30}),
        ("belgesel", "Belgesel", {"withGenres": "99", "voteCountGte": 20}, {"withGenres": "99", "voteCountGte": 15}),
        ("dram", "Dram", {"withGenres": "18", "voteCountGte": 50}, {"withGenres": "18", "voteCountGte": 30}),
        ("aile", "Aile", {"withGenres": "10751", "voteCountGte": 40}, {"withGenres": "10751", "voteCountGte": 25}),
        ("fantastik", "Fantastik", {"withGenres": "14", "voteCountGte": 50}, {"withGenres": "10765", "voteCountGte": 30}),
        ("tarih", "Tarih", {"withGenres": "36", "voteCountGte": 40}, None),
        ("korku", "Korku", {"withGenres": "27", "voteCountGte": 40}, None),
        ("muzik", "Müzik", {"withGenres": "10402", "voteCountGte": 30}, None),
        ("gizem", "Gizem", {"withGenres": "9648", "voteCountGte": 40}, {"withGenres": "9648", "voteCountGte": 25}),
        ("romantik", "Romantik", {"withGenres": "10749", "voteCountGte": 40}, None),
        ("bilimkurgu", "Bilim Kurgu", {"withGenres": "878", "voteCountGte": 50}, {"withGenres": "10765", "voteCountGte": 30}),
        ("gerilim", "Gerilim", {"withGenres": "53", "voteCountGte": 50}, None),
        ("savas", "Savaş", {"withGenres": "10752", "voteCountGte": 40}, {"withGenres": "10768", "voteCountGte": 20}),
        ("western", "Western", {"withGenres": "37", "voteCountGte": 30}, {"withGenres": "37", "voteCountGte": 20}),
        ("reality", "Reality", None, {"withGenres": "10764", "voteCountGte": 15}),
    ]
    col_genres = collection_obj(
        "col-turler",
        "Türler",
        [folder_obj(slug, label, four_way_sources(mf, tf)) for slug, label, mf, tf in genre_defs],
    )

    with open("dist/nuvio_tr.json", "w", encoding="utf-8") as f:
        json.dump(
            [col_featured, col_yerli, col_local, col_global, col_genres],
            f,
            ensure_ascii=False,
            indent=2,
        )

    print(f"3/3 Tamamlandı! Yerel: {len(local_folders)}, Global: {len(global_folders)}, Türler: {len(genre_defs)}")


if __name__ == "__main__":
    build()
