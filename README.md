# 🇮🇩 Analisis Sentimen Ulasan Aplikasi Indonesia

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/)
[![Transformers](https://img.shields.io/badge/🤗-IndoBERT-yellow)](https://huggingface.co/indobenchmark/indobert-base-p1)
[![Streamlit](https://img.shields.io/badge/Demo-Streamlit-red)](https://share.streamlit.io)

Proyek end-to-end NLP untuk mengklasifikasikan sentimen ulasan pengguna aplikasi populer Indonesia (Gojek, Tokopedia, Shopee) menggunakan Machine Learning klasik dan IndoBERT.

---

## Gambaran Proyek

| | |
|---|---|
| **Dataset** | ~9.000 ulasan dari 3 aplikasi (Play Store) |
| **Bahasa** | Indonesia |
| **Task** | Klasifikasi 3 kelas: Positif / Netral / Negatif |
| **Model terbaik** | IndoBERT fine-tuned |
| **Akurasi** | _[isi setelah training]_ |

---

## Hasil Model

| Model | Accuracy | F1 (macro) |
|-------|----------|-----------|
| Logistic Regression + TF-IDF | — | — |
| SVM + TF-IDF | — | — |
| IndoBERT (fine-tuned) | — | — |

---

## Struktur Proyek

```
sentiment-analysis-indonesia/
├── config.yaml                   # Konfigurasi scraping & parameter
├── requirements.txt
├── data/
│   ├── raw/                      # Hasil scraping (tidak di-commit)
│   └── processed/                # Data setelah cleaning
├── notebooks/
│   ├── 01_data_collection.ipynb
│   ├── 02_eda.ipynb
│   ├── 03_preprocessing.ipynb
│   ├── 04_modeling_baseline.ipynb
│   └── 05_modeling_indobert.ipynb
├── src/
│   ├── scraper.py
│   ├── preprocessor.py
│   ├── train.py
│   └── evaluate.py
└── app/
    └── streamlit_app.py
```

---

## Cara Menjalankan

```bash
# 1. Clone & install
git clone https://github.com/USERNAME/sentiment-analysis-indonesia
cd sentiment-analysis-indonesia
pip install -r requirements.txt

# 2. Scraping data
python src/scraper.py

# 3. Jalankan notebook secara berurutan
jupyter notebook notebooks/

# 4. Jalankan demo Streamlit
streamlit run app/streamlit_app.py
```

---

## Highlights Teknis

- **Preprocessing bahasa Indonesia**: normalisasi slang, stemming dengan PySastrawi, custom stopword
- **Perbandingan model**: ML klasik vs transformer untuk konteks bahasa Indonesia
- **Model interpretability**: SHAP values untuk menjelaskan prediksi per-teks
- **Live demo**: input teks bebas → prediksi sentimen real-time

---

*Dibuat sebagai portofolio data science · [Nama Kamu] · [Tahun]*
