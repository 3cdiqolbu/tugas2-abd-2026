---
title: Wind City - Chicago Crime Intelligence
emoji: 🚨
colorFrom: blue
colorTo: red
sdk: docker
app_port: 8501
pinned: false
---

# Wind City — Chicago Crime Intelligence

Dashboard analitik Big Data interaktif untuk mengeksplorasi pola kriminalitas Kota Chicago (2001–2024) sekaligus mengevaluasi model prediksi peluang penangkapan (*arrest prediction*). Dikembangkan untuk **Tugas 2** mata kuliah **Analisis Big Data**.

---

## Tautan Produk Data

* **Live Dashboard (Streamlit Cloud):** https://chicago-crime-abd.streamlit.app
* **Dataset Bersih (Hugging Face):** https://huggingface.co/datasets/3cdiqolbu/chicago-crime-clean
* **Video Demo (3–5 Menit):** *(Akan ditambahkan setelah sesi rekaman bersama)*

---

## Anggota Kelompok dan Peran

Identitas lengkap (nama, NIM, akun GitHub) tercantum di [`identitas.md`](identitas.md). Pembagian peran kelompok **Wind City**:

| No | Nama | GitHub | Peran / Kontribusi Utama |
|:--:|------|--------|--------------------------|
| 1 | **Tricahyo Diqolbu** | `@3cdiqolbu` | **Lead Architect / Data Engineer, ML & DevOps Lead** — Pipeline ETL offline (Polars), partisi Parquet & hosting Hugging Face (`hf://`), integrasi query engine DuckDB, pipeline pelatihan model ML offline (`src/train.py`, `models/model_report.json`), unit test (`pytest`), CI/CD GitHub Actions (`ruff`, `pytest`), dan deployment Streamlit Cloud. |
| 2 | **M. Rayhan Shaffarukhan Alkamaly** | `@rayhanalkamaly` | **Analytics, Query & UI Engineer** — Perancangan kueri analitik agregat, antarmuka Streamlit & konfigurasi tema (`.streamlit/config.toml`), 5 tab visualisasi interaktif (termasuk tab Model ML), perumusan 7 insight utama, audit grafik, serta dokumentasi kepatuhan UU PDP. |

---

## Arsitektur Data & Deployment

Dokumen perancangan awal tersedia di [`docs/architecture.md`](docs/architecture.md). Alur data produk akhir berjalan sebagai berikut:

```text
Raw Chicago Crime CSV (2001–2024)
        │
        ▼  ETL Offline (Polars: cleaning, type casting, filtering)
Parquet Berpartisi Tahun (year=2001 ... year=2024 / data.parquet)
        │
        ▼  Hosting Publik (Hugging Face: hf://datasets/3cdiqolbu/chicago-crime-clean)
DuckDB In-Process Query Engine (partition pruning & agregasi langsung dari Parquet)
        │
        ├──▶ Dashboard Streamlit (5 tab analitik + filter sidebar, seluruh output agregat)
        └──▶ Training Offline (src/train.py -> models/model_report.json)