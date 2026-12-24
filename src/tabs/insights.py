import streamlit as st

from src import queries as q
from src.tabs.common import MONTHS, fmt_int, fmt_pct, fmt_signed, insight

DAYS = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]


def trend(filters):
    df = q.get_monthly_trend(**filters)
    if len(df) < 6:
        return
    half = len(df) // 2
    first = df["cases"].iloc[:half].mean()
    last = df["cases"].iloc[half:].mean()
    change = (last - first) / first * 100 if first else 0.0
    direction = "meningkat" if change > 2 else "menurun" if change < -2 else "relatif stabil"
    peak = df.loc[df["cases"].idxmax()]
    low = df.loc[df["cases"].idxmin()]
    insight(
        "Insight 1: Arah tren kasus",
        f"Rata-rata kasus bulanan pada paruh kedua periode {direction} "
        f"({fmt_int(first)} menjadi {fmt_int(last)} kasus per bulan, {fmt_signed(change)}). "
        f"Puncak tertinggi terjadi pada {MONTHS[peak['month'].month - 1]} {peak['month'].year} "
        f"({fmt_int(peak['cases'])} kasus) dan terendah pada {MONTHS[low['month'].month - 1]} "
        f"{low['month'].year} ({fmt_int(low['cases'])} kasus).",
    )


def seasonality(filters):
    df = q.get_monthly_trend(**filters)
    if len(df) < 12:
        st.caption("Pilih rentang minimal 12 bulan untuk melihat pola musiman.")
        return
    avg = df.groupby(df["month"].dt.month)["cases"].mean()
    hi, lo = int(avg.idxmax()), int(avg.idxmin())
    if not avg.loc[lo]:
        return
    gap = (avg.loc[hi] - avg.loc[lo]) / avg.loc[lo] * 100
    insight(
        "Insight 2: Pola musiman",
        f"Rata-rata kasus tertinggi jatuh pada bulan {MONTHS[hi - 1]} "
        f"({fmt_int(avg.loc[hi])} kasus per bulan) dan terendah pada {MONTHS[lo - 1]} "
        f"({fmt_int(avg.loc[lo])}), selisih {fmt_pct(gap)}. "
        "Pola ini dapat dipakai untuk menyesuaikan intensitas patroli dengan musim.",
    )


def peak_time(filters):
    df = q.get_hour_heatmap(**filters)
    if df.empty:
        return
    valid = df[~df["hour"].isin([0, 12])]
    if valid.empty:
        return
    top = valid.loc[valid["cases"].idxmax()]
    day_total = df.groupby("dow")["cases"].sum()
    busiest_day = int(day_total.idxmax())
    insight(
        "Insight 3: Hari dan jam rawan",
        f"Di luar pukul 00.00 dan 12.00 (yang diduga sering terisi sebagai waktu default "
        f"ketika jam kejadian tidak diketahui), kasus terbanyak terjadi pada "
        f"{DAYS[int(top['dow']) - 1]} pukul {int(top['hour']):02d}.00 "
        f"({fmt_int(top['cases'])} kasus). Hari dengan total kasus tertinggi adalah "
        f"{DAYS[busiest_day - 1]}. Informasi ini membantu menyusun jadwal patroli "
        "berdasarkan kombinasi hari dan jam.",
    )


def arrest_gap(filters):
    df = q.get_type_arrest_gap(**filters)
    if df.empty:
        return
    kpi = q.get_kpi(**filters)
    top = df.iloc[0]
    lo = df.loc[df["arrest_rate"].idxmin()]
    hi = df.loc[df["arrest_rate"].idxmax()]
    insight(
        "Insight 4: Kesenjangan penindakan",
        f"{top['primary_type'].title()} adalah kategori dengan kasus terbanyak "
        f"({fmt_int(top['cases'])}) dengan arrest rate {fmt_pct(top['arrest_rate'])}, "
        f"dibanding rata-rata keseluruhan {fmt_pct(kpi['arrest_rate'])}. Di antara 10 kategori "
        f"teratas, arrest rate terendah adalah {lo['primary_type'].title()} "
        f"({fmt_pct(lo['arrest_rate'])}) dan tertinggi {hi['primary_type'].title()} "
        f"({fmt_pct(hi['arrest_rate'])}). Kategori bervolume tinggi dengan arrest rate rendah "
        "menjadi kandidat evaluasi strategi investigasi.",
    )


def district_load(filters):
    df = q.get_daily_by_district(**filters)
    if df.empty:
        return
    stats = df.groupby("district")["cases"].agg(median="median", total="sum")
    stats["share"] = stats["total"] / stats["total"].sum()
    stats = stats[stats["share"] >= 0.005].sort_values("median", ascending=False)
    if len(stats) < 2:
        return
    insight(
        "Insight 5: Beban insiden per distrik",
        f"Distrik {int(stats.index[0])} memiliki median insiden harian tertinggi "
        f"({fmt_int(stats['median'].iloc[0])} kasus per hari), sedangkan Distrik "
        f"{int(stats.index[-1])} terendah ({fmt_int(stats['median'].iloc[-1])}). "
        "Distrik yang menyumbang kurang dari 0,5% total kasus dikecualikan karena "
        "datanya terlalu sedikit untuk dibandingkan. Distrik dengan beban harian "
        "tertinggi menjadi prioritas alokasi patroli, dan titik di luar kotak pada "
        "box plot menandai hari dengan lonjakan insiden.",
    )


def spatial(filters):
    kpi = q.get_kpi(**filters)
    comm = q.get_top_community(**filters)
    loc = q.get_top_location(**filters)
    if comm.empty or loc.empty or not kpi["total"]:
        return
    c, l = comm.iloc[0], loc.iloc[0]
    insight(
        "Insight 6: Area dan lokasi rawan",
        f"Community Area {int(c['community_area'])} mencatat kasus terbanyak "
        f"({fmt_int(c['cases'])} kasus, {fmt_pct(c['cases'] / kpi['total'] * 100)} dari total "
        f"terfilter). Jenis lokasi yang paling sering adalah {l['location_description'].title()} "
        f"({fmt_pct(l['cases'] / kpi['total'] * 100)}). Konsentrasi ini menunjukkan area dan "
        "tipe lokasi yang layak menjadi fokus pencegahan.",
    )