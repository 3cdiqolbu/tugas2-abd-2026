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

* **Live Dashboard (Streamlit Cloud):** [https://chicago-crime-abd.streamlit.app](https://chicago-crime-abd.streamlit.app)
* **Dataset Bersih (Hugging Face):** [https://huggingface.co/datasets/3cdiqolbu/chicago-crime-clean](https://huggingface.co/datasets/3cdiqolbu/chicago-crime-clean)
* **Video Demo (3–5 Menit):** *(Akan ditambahkan setelah sesi rekaman bersama)*

---

## Anggota Kelompok dan Peran

Identitas lengkap (nama, NIM, akun GitHub) tercantum di [`identitas.md`](identitas.md). Pembagian peran kelompok **Wind City**:

| No | Nama | GitHub | Peran / Kontribusi Utama |
|:--:|------|--------|--------------------------|
| 1 | **Tricahyo Diqolbu** | `@3cdiqolbu` | **Data Backend dan Repo & Deploy Maintainer** — Pipeline ETL offline (Polars), partisi Parquet & hosting Hugging Face (`hf://`), optimasi akses DuckDB, pipeline pelatihan model ML offline (`src/train.py`, `models/model_report.json`), unit test (`pytest`), CI/CD GitHub Actions (`ruff`, `pytest`, *keep-alive*), dan deployment Streamlit Cloud. |
| 2 | **M. Rayhan Shaffarukhan Alkamaly** | `@rayhanalkamaly` | **Aplikasi Frontend** — Perancangan kueri analitik agregat, antarmuka Streamlit & konfigurasi tema (`.streamlit/config.toml`), 5 tab visualisasi interaktif (termasuk tab Model ML), perumusan 7 insight utama, audit grafik, serta dokumentasi etika data dan UU PDP. |

---

## Arsitektur Data, Deploy & CI/CD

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
```

---

## Insight Utama

Insight berikut dihasilkan dashboard dengan filter tahun 2019–2023 (semua kategori dan distrik) dan berubah mengikuti filter.

1. **Arah tren kasus (Tab 1, grafik tren bulanan).** Rata-rata kasus bulanan pada paruh kedua periode meningkat dari 18.751 menjadi 20.138 kasus per bulan (+7,4%). Puncak tertinggi terjadi pada Juli 2019 (24.702 kasus) dan terendah pada April 2020 (12.714 kasus).
2. **Pola musiman (Tab 1).** Rata-rata kasus tertinggi jatuh pada bulan Juli (21.730 kasus per bulan) dan terendah pada Februari (16.479), selisih 31,9%.
3. **Hari dan jam rawan (Tab 1, heatmap).** Di luar pukul 00.00 dan 12.00 (yang diduga sering terisi sebagai waktu default ketika jam kejadian tidak diketahui), kasus terbanyak terjadi pada Jumat pukul 15.00 (9.638 kasus), dan Jumat juga hari dengan total kasus tertinggi.
4. **Kesenjangan penindakan (Tab 2, bar chart arrest rate).** Theft adalah kategori dengan kasus terbanyak (252.110) tetapi arrest rate hanya 6,1%, dibanding rata-rata keseluruhan 14,9%. Di antara 10 kategori teratas, arrest rate terendah adalah Deceptive Practice (2,9%) dan tertinggi Weapons Violation (62,4%).
5. **Beban insiden per distrik (Tab 2, box plot).** Distrik 6 memiliki median insiden harian tertinggi (40 kasus per hari), sedangkan Distrik 20 terendah (12). Distrik yang menyumbang kurang dari 0,5% total kasus dikecualikan karena datanya terlalu sedikit untuk dibandingkan. Distrik dengan beban harian tertinggi menjadi prioritas alokasi patroli, dan titik di luar kotak pada box plot menandai hari dengan lonjakan insiden.
6. **Area dan lokasi rawan (Tab 3, peta dan bar chart).** Community Area 25 mencatat kasus terbanyak (63.485 kasus, 5,4% dari total terfilter), dan jenis lokasi yang paling sering adalah Street (26,0%).
7. **Faktor penentu penangkapan (Tab 5, model).** Model mencapai ROC-AUC 0,8662 pada data uji (2024). Fitur yang paling berpengaruh adalah Jenis kejahatan (70,3%). Recall 77,4% berarti model berhasil mendeteksi sebanyak itu dari kasus yang benar-benar berujung penangkapan. Precision hanya 33,8%, sehingga hasil ini lebih tepat dipakai untuk memahami faktor penentu penindakan daripada sebagai dasar keputusan per kasus.

---

## Etika Data dan UU PDP

Pengolahan data mengacu pada prinsip UU No. 27 Tahun 2022 tentang Pelindungan Data Pribadi.

**Apakah dataset memuat data pribadi?** Dataset adalah data terbuka City of Chicago Data Portal. Kolom yang dipertahankan (13 kolom analitik) tidak memuat nama, nomor identitas, nomor telepon, maupun identitas korban atau pelaku. Yang ada hanya jenis kejahatan, waktu, status penangkapan, wilayah, dan koordinat lokasi kejadian.

**Risiko yang mungkin muncul dari dashboard**
- Koordinat dan waktu yang sangat rinci dapat membantu menelusuri satu kejadian tertentu.
- Filter yang terlalu sempit dapat menghasilkan hitungan sangat kecil sehingga mengarah ke kejadian individual.
- Hasil model prediksi dapat disalahgunakan untuk menilai individu atau kelompok tertentu.

**Cara tim melindunginya**
- Minimisasi data: hanya 13 kolom analitik yang dipertahankan pada tahap ETL.
- Agregasi: seluruh grafik dan tabel memakai data agregat; tidak ada baris kejadian individual yang ditampilkan.
- Peta memakai grid koordinat yang dibulatkan 3 desimal, sehingga titik kejadian individual tidak ditampilkan.
- Unduhan CSV hanya berisi ringkasan agregat per tahun, distrik, dan kategori.
- Model memakai 8 fitur konteks kejadian tanpa atribut demografis, dievaluasi secara global untuk analisis akademik, dan tidak dimaksudkan untuk profiling individu atau keputusan penegakan hukum otomatis.

**Keterbatasan:** analisis bersifat deskriptif. Precision model yang rendah (33,8%) menunjukkan prediksi per kasus tidak boleh dijadikan dasar tindakan. Data berhenti pada 4 Juli 2024, sehingga tahun 2024 belum lengkap.

---

## Pernyataan Penggunaan AI (AI Disclosure Statement)

- **Apakah menggunakan AI?** Ya.
- **Alat yang digunakan:**
  - M. Rayhan Shaffarukhan Alkamaly: Claude (Anthropic).
  - Tricahyo Diqolbu: Google Gemini.
- **Komponen yang dibantu AI:**
  - Rayhan: kueri DuckDB (`src/queries.py`), filter sidebar, tab visualisasi dan narasi insight, tab model prediksi, draf dokumen arsitektur dan README, serta panduan Git dan deployment.
  - Tricahyo: boilerplate pipeline ETL Polars, skrip pelatihan model ML (src/train.py) dan unit test (tests/test_model_report.py), debugging konfigurasi DuckDB/hf:// dan GitHub Actions CI, serta penyusunan dokumentasi arsitektur, evaluasi model, dan deployment pada README.md.
- **Verifikasi:** hasil kueri diuji terhadap data penuh (8.014.867 baris) dan dicocokkan dengan angka pada dokumen arsitektur; tampilan diuji manual di dashboard.
- **Komitmen Tim:** Seluruh anggota tim memahami sepenuhnya kode yang diserahkan dan bertanggung jawab penuh atas integritas serta fungsionalitas aplikasi saat evaluasi/presentasi.