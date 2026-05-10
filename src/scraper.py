"""
src/scraper.py
==============
Modul untuk mengumpulkan ulasan aplikasi dari Google Play Store.
Menggunakan google-play-scraper tanpa perlu API key.

Cara pakai:
    python src/scraper.py
"""

import os
import time
import yaml
import logging
import pandas as pd
from datetime import datetime
from google_play_scraper import Sort, reviews, app as get_app_info

# ─── Setup Logging ─────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)


# ─── Load Config ────────────────────────────────────────────────────────────────

def load_config(config_path: str = "config.yaml") -> dict:
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


# ─── Labeling Sentimen ──────────────────────────────────────────────────────────

def assign_sentiment(score: int, pos_min: int = 4, neg_max: int = 2) -> str:
    """
    Konversi rating bintang → label sentimen.
    
    Args:
        score    : rating 1–5
        pos_min  : rating minimum untuk dianggap Positif (default 4)
        neg_max  : rating maksimum untuk dianggap Negatif (default 2)
    
    Returns:
        'Positif' | 'Netral' | 'Negatif'
    """
    if score >= pos_min:
        return "Positif"
    elif score <= neg_max:
        return "Negatif"
    else:
        return "Netral"


# ─── Scraping Satu Aplikasi ─────────────────────────────────────────────────────

def scrape_app(
    app_id: str,
    app_name: str,
    count: int = 3000,
    lang: str = "id",
    country: str = "id",
    sort: str = "most_relevant",
) -> pd.DataFrame:
    """
    Ambil ulasan satu aplikasi dari Play Store.
    
    Args:
        app_id   : package name aplikasi (contoh: 'com.gojek.app')
        app_name : nama aplikasi untuk kolom label
        count    : jumlah ulasan yang diinginkan
        lang     : kode bahasa ('id' untuk Indonesia)
        country  : kode negara ('id' untuk Indonesia)
        sort     : 'most_relevant' atau 'newest'
    
    Returns:
        DataFrame dengan kolom standar project
    """
    sort_map = {
        "most_relevant": Sort.MOST_RELEVANT,
        "newest": Sort.NEWEST,
    }
    sort_method = sort_map.get(sort, Sort.MOST_RELEVANT)

    log.info(f"Mulai scraping '{app_name}' ({app_id}) — target {count} ulasan...")

    # Ambil info aplikasi (nama resmi, rating keseluruhan, jumlah install)
    try:
        info = get_app_info(app_id, lang=lang, country=country)
        overall_rating = info.get("score", None)
        log.info(f"  Rating keseluruhan di Play Store: {overall_rating:.2f}")
    except Exception as e:
        log.warning(f"  Gagal ambil info app: {e}")
        overall_rating = None

    # Scraping ulasan — google-play-scraper maksimum ~200 per request,
    # sehingga kita perlu loop dengan continuation_token
    all_reviews = []
    continuation_token = None
    batch_size = 200  # maksimum per request

    while len(all_reviews) < count:
        remaining = count - len(all_reviews)
        batch_count = min(batch_size, remaining)

        try:
            result, continuation_token = reviews(
                app_id,
                lang=lang,
                country=country,
                sort=sort_method,
                count=batch_count,
                continuation_token=continuation_token,
            )
        except Exception as e:
            log.error(f"  Error saat scraping batch: {e}")
            break

        if not result:
            log.info("  Tidak ada ulasan lagi tersedia.")
            break

        all_reviews.extend(result)
        log.info(f"  Terkumpul: {len(all_reviews)} ulasan")

        # Berhenti jika sudah tidak ada token lanjutan
        if continuation_token is None:
            break

        # Jeda sopan agar tidak terkena rate limit
        time.sleep(1.5)

    log.info(f"  Total terkumpul: {len(all_reviews)} ulasan untuk '{app_name}'")

    if not all_reviews:
        return pd.DataFrame()

    # ── Bangun DataFrame ──────────────────────────────────────────────────────
    df = pd.DataFrame(all_reviews)

    # Pilih dan rename kolom yang relevan
    df = df.rename(columns={
        "content"  : "review_text",
        "score"    : "rating",
        "at"       : "review_date",
        "userName" : "username",
        "thumbsUpCount": "helpful_count",
        "reviewId" : "review_id",
    })

    # Kolom tambahan
    df["app_name"]       = app_name
    df["app_id"]         = app_id
    df["scrape_date"]    = datetime.now().strftime("%Y-%m-%d")
    df["overall_rating"] = overall_rating

    # Buat label sentimen dari rating
    df["sentiment"] = df["rating"].apply(assign_sentiment)

    # Pilih kolom final
    cols = [
        "review_id", "app_name", "app_id",
        "username", "review_text", "rating", "sentiment",
        "review_date", "helpful_count",
        "scrape_date", "overall_rating",
    ]
    # Hanya ambil kolom yang ada
    cols = [c for c in cols if c in df.columns]

    return df[cols]


# ─── Scraping Semua Aplikasi ────────────────────────────────────────────────────

def scrape_all(config: dict) -> pd.DataFrame:
    """
    Loop semua aplikasi di config dan gabungkan hasilnya.
    
    Args:
        config : dict dari config.yaml
    
    Returns:
        DataFrame gabungan semua aplikasi
    """
    cfg_scrape = config["scraping"]
    cfg_label  = config["labeling"]
    output_dir = config["paths"]["raw_data"]
    os.makedirs(output_dir, exist_ok=True)

    all_dfs = []

    for app_cfg in config["apps"]:
        app_name = app_cfg["name"]
        app_id   = app_cfg["app_id"]

        df = scrape_app(
            app_id   = app_id,
            app_name = app_name,
            count    = cfg_scrape["count_per_app"],
            lang     = cfg_scrape["lang"],
            country  = cfg_scrape["country"],
            sort     = cfg_scrape["sort"],
        )

        if df.empty:
            log.warning(f"  Tidak ada data untuk {app_name}, skip.")
            continue

        # Simpan CSV per aplikasi
        filename = os.path.join(output_dir, f"{app_name.lower()}_reviews.csv")
        df.to_csv(filename, index=False, encoding="utf-8-sig")
        log.info(f"  Disimpan: {filename} ({len(df)} baris)\n")

        all_dfs.append(df)

        # Jeda antar aplikasi
        time.sleep(cfg_scrape.get("sleep_between", 2))

    if not all_dfs:
        log.error("Tidak ada data berhasil di-scrape!")
        return pd.DataFrame()

    combined = pd.concat(all_dfs, ignore_index=True)

    # Simpan gabungan
    combined_path = os.path.join(output_dir, "all_reviews_raw.csv")
    combined.to_csv(combined_path, index=False, encoding="utf-8-sig")
    log.info(f"\nFile gabungan disimpan: {combined_path}")
    log.info(f"Total baris: {len(combined):,}")

    return combined


# ─── Summary Report ─────────────────────────────────────────────────────────────

def print_summary(df: pd.DataFrame) -> None:
    """Tampilkan ringkasan dataset hasil scraping."""
    print("\n" + "=" * 55)
    print("  RINGKASAN DATASET HASIL SCRAPING")
    print("=" * 55)
    print(f"  Total ulasan      : {len(df):,}")
    print(f"  Aplikasi          : {df['app_name'].nunique()}")
    print(f"  Periode ulasan    : {df['review_date'].min()} s/d {df['review_date'].max()}")
    print(f"  Ulasan duplikat   : {df.duplicated(subset='review_text').sum()}")
    print(f"  Ulasan kosong     : {df['review_text'].isna().sum()}")
    print()
    print("  Distribusi Sentimen:")
    dist = df.groupby(["app_name", "sentiment"]).size().unstack(fill_value=0)
    print(dist.to_string())
    print()
    print("  Distribusi Rating:")
    rating_dist = df.groupby("rating").size().rename("jumlah")
    for rating, count in rating_dist.items():
        bar = "█" * (count * 20 // rating_dist.max())
        print(f"    ⭐ {rating}  {bar}  {count:,}")
    print("=" * 55)


# ─── Entry Point ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    config = load_config("config.yaml")
    df = scrape_all(config)

    if not df.empty:
        print_summary(df)
        print("\nScraping selesai! Lanjut ke notebook 02_eda.ipynb")
