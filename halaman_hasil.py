"""Halaman 1: hasil perhitungan Google Colab, dijelaskan dengan bahasa sederhana."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from common import BULAN_ID, GREY, ORANGE, TEAL, hasil_colab, kategori_mape, nama_bulan, rp

R = hasil_colab()
s = R["series"]
tu, fc, m = R["tabel_uji"], R["forecast"], R["metrik"]

LAYOUT = dict(margin=dict(l=10, r=10, t=10, b=10), height=380, hovermode="x unified",
              legend=dict(orientation="h", y=1.1), plot_bgcolor="white",
              xaxis=dict(showgrid=False, title=None),
              yaxis=dict(gridcolor="#eef0f2", title="Harga (Rp/kg)", tickformat=","))

harga_akhir = s.iloc[-1]
f_awal, f_akhir = fc["Prediksi"].iloc[0], fc["Prediksi"].iloc[-1]
selisih = f_akhir - harga_akhir
if abs(selisih) / harga_akhir < 0.01:
    arah = "cenderung **stabil**"
elif selisih > 0:
    arah = "cenderung **naik**"
else:
    arah = "cenderung **turun**"

# ----------------------------------------------------------------------------
st.title("Ramalan Harga Beras Bojonegoro 2026")
st.caption("Beras Kualitas Bawah I · Metode Random Forest · Hasil perhitungan Google Colab")

st.info(
    "Halaman ini berisi **hasil akhir penelitian**. Tidak ada yang perlu diatur, cukup baca dari atas ke bawah. "
    "Ingin mencoba pengaturan sendiri? Buka halaman **Coba-coba Sendiri** di menu sebelah kiri.",
    icon=":material/info:",
)

st.header("Ringkasan")
c = st.columns(4)
with c[0].container(border=True):
    st.metric(f"Harga terakhir ({nama_bulan(s.index[-1])})", rp(harga_akhir) + "/kg")
with c[1].container(border=True):
    st.metric("Ramalan Januari 2026", rp(f_awal) + "/kg", delta=rp(f_awal - harga_akhir), delta_color="off")
with c[2].container(border=True):
    st.metric("Ramalan Desember 2026", rp(f_akhir) + "/kg", delta=rp(selisih), delta_color="off")
with c[3].container(border=True):
    st.metric("Tingkat kesalahan", f"{m['MAPE']:.2f}%", help="Rata-rata persentase meleset pada uji coba tahun 2025.")

kat, _ = kategori_mape(m["MAPE"])
st.markdown(
    f"Model memperkirakan harga beras sepanjang 2026 {arah}, di kisaran "
    f"**{rp(fc['Prediksi'].min())} – {rp(fc['Prediksi'].max())} per kg**. "
    f"Saat diuji pada data 2025, tebakan model rata-rata meleset sekitar **{rp(m['MAE'])} per kg** "
    f"(**{m['MAPE']:.2f}%**), tergolong akurasi **{kat}**."
)

# ----------------------------------------------------------------------------
st.header("1. Melihat data masa lalu")
st.write(
    "Data yang dipakai adalah harga bulanan beras kualitas bawah I di Kabupaten Bojonegoro, "
    f"{nama_bulan(s.index[0])} sampai {nama_bulan(s.index[-1])} ({len(s)} bulan). "
    "Sumber: Pusat Informasi Harga Pangan Strategis Nasional (Bank Indonesia)."
)
fig = go.Figure(go.Scatter(x=s.index, y=s.values, mode="lines", line=dict(color=TEAL, width=2.5), name="Harga"))
fig.update_layout(**LAYOUT, showlegend=False)
st.plotly_chart(fig)
c = st.columns(3)
for col, (lbl, val, tgl) in zip(c, [
    ("Harga terendah", s.min(), s.idxmin()), ("Harga tertinggi", s.max(), s.idxmax()),
    ("Rata-rata", s.mean(), None)]):
    with col.container(border=True):
        st.metric(lbl, rp(val) + "/kg", delta=nama_bulan(tgl) if tgl is not None else None, delta_color="off")

# ----------------------------------------------------------------------------
st.header("2. Bagaimana model belajar?")
contoh = fc.iloc[0]
st.markdown(
    "Model **Random Forest** bisa dibayangkan sebagai sekumpulan pohon keputusan. Setiap pohon menebak harga, "
    "lalu semua tebakan **dirata-ratakan**. Untuk menebak harga satu bulan, model melihat **harga tiga bulan sebelumnya**."
)
with st.container(border=True):
    st.markdown(
        f"**Contoh:** untuk meramal **Januari 2026**, model melihat harga Oktober ({rp(contoh['Lag 3'])}), "
        f"November ({rp(contoh['Lag 2'])}), dan Desember 2025 ({rp(contoh['Lag 1'])}). "
        f"Dari pola itu, hasil tebakannya adalah **{rp(contoh['Prediksi'])}**."
    )
st.write(
    f"Agar adil, data dibagi dua. Tahun **2020–2024** ({R['n_latih']} bulan) dipakai model untuk belajar, "
    f"sedangkan tahun **2025** ({R['n_uji']} bulan) disembunyikan dulu dan dipakai sebagai ujian."
)
s_latih = s.loc[R["idx_latih"][0] - pd.DateOffset(months=3):R["idx_latih"][-1]]
fig = go.Figure()
fig.add_scatter(x=s_latih.index, y=s_latih.values, name="Bahan belajar (2020–2024)", line=dict(color=GREY, width=2.5))
s_uji = s.loc["2024-12-01":]
fig.add_scatter(x=s_uji.index, y=s_uji.values, name="Bahan ujian (2025)", line=dict(color=TEAL, width=2.5))
fig.update_layout(**LAYOUT)
st.plotly_chart(fig)

# ----------------------------------------------------------------------------
st.header("3. Seberapa akurat tebakannya?")
st.write("Model menebak harga setiap bulan di 2025 tanpa melihat jawabannya, lalu dibandingkan dengan harga sebenarnya.")
fig = go.Figure()
fig.add_scatter(x=tu.index, y=tu["Aktual"], name="Harga sebenarnya", mode="lines+markers",
                line=dict(color=TEAL, width=2.5))
fig.add_scatter(x=tu.index, y=tu["Prediksi"], name="Tebakan model", mode="lines+markers",
                line=dict(color=ORANGE, width=2.5, dash="dot"))
fig.update_layout(**LAYOUT)
st.plotly_chart(fig)

c = st.columns(3)
with c[0].container(border=True):
    st.metric("Rata-rata meleset (MAE)", rp(m["MAE"]) + "/kg")
    st.caption("Selisih rata-rata antara tebakan dan harga sebenarnya.")
with c[1].container(border=True):
    st.metric("Meleset dalam persen (MAPE)", f"{m['MAPE']:.2f}%")
    st.caption("Selisih rata-rata dibanding harga sebenarnya. Di bawah 10% dianggap sangat baik.")
with c[2].container(border=True):
    st.metric("Penalti kesalahan besar (RMSE)", rp(m["RMSE"]) + "/kg")
    st.caption("Mirip MAE, tetapi lebih menyoroti bulan dengan kesalahan besar.")
bulan_terburuk = tu["Abs Error"].idxmax()
st.write(
    f"Bulan dengan selisih terbesar adalah **{nama_bulan(bulan_terburuk)}** "
    f"(meleset {rp(tu.loc[bulan_terburuk, 'Abs Error'])}). Selisih terkecil terjadi di "
    f"**{nama_bulan(tu['Abs Error'].idxmin())}** ({rp(tu['Abs Error'].min())})."
)

# ----------------------------------------------------------------------------
st.header("4. Ramalan Januari – Desember 2026")
st.write(
    "Setelah lulus uji, model belajar dari seluruh data (2020–2025) lalu meramal 12 bulan ke depan. "
    "Ramalan bulan pertama dipakai sebagai bahan untuk meramal bulan berikutnya, begitu seterusnya."
)
hist = s.loc["2024-01-01":]
fig = go.Figure()
fig.add_scatter(x=hist.index, y=hist.values, name="Harga sebenarnya", line=dict(color=TEAL, width=2.5))
fig.add_scatter(x=fc.index, y=fc["Atas"], line=dict(width=0), showlegend=False, hoverinfo="skip")
fig.add_scatter(x=fc.index, y=fc["Bawah"], line=dict(width=0), fill="tonexty",
                fillcolor="rgba(224,122,63,0.18)", name="Kisaran kemungkinan", hoverinfo="skip")
sambung = pd.concat([hist.iloc[[-1]], fc["Prediksi"]])
fig.add_scatter(x=sambung.index, y=sambung.values, name="Ramalan 2026", mode="lines+markers",
                line=dict(color=ORANGE, width=2.5, dash="dot"))
fig.update_layout(**LAYOUT)
st.plotly_chart(fig)

tabel = pd.DataFrame({
    "Bulan": [nama_bulan(d) for d in fc.index],
    "Ramalan (Rp/kg)": fc["Prediksi"].round(0).astype(int),
    "Kisaran bawah": fc["Bawah"].round(0).astype(int),
    "Kisaran atas": fc["Atas"].round(0).astype(int),
})
st.dataframe(tabel, hide_index=True)
st.download_button("Unduh ramalan (CSV)", tabel.to_csv(index=False).encode(), "ramalan_2026.csv", "text/csv")

datar = fc["Prediksi"].round(0)
mulai_datar = next((d for i, d in enumerate(datar.index) if (datar.iloc[i:] == datar.iloc[-1]).all()), None)
catatan_datar = (
    f" Mulai sekitar {BULAN_ID[mulai_datar.month - 1]} 2026 ramalan hampir tidak berubah karena model memakai "
    "hasil tebakannya sendiri sebagai bahan, jadi semakin jauh bulannya semakin tidak pasti."
    if mulai_datar is not None and mulai_datar > datar.index[2] else ""
)
st.warning(
    "**Perlu diingat:** ini perkiraan berdasarkan pola harga tiga bulan sebelumnya. Faktor lain seperti cuaca, "
    "panen, kebijakan pemerintah, dan inflasi tidak ikut dihitung." + catatan_datar +
    " Gunakan sebagai gambaran umum, bukan kepastian harga.",
    icon=":material/warning:",
)

# ----------------------------------------------------------------------------
with st.expander("Detail teknis (untuk yang ingin tahu lebih dalam)"):
    st.markdown("**Parameter model terbaik** (dipilih lewat GridSearchCV dengan TimeSeriesSplit pada data latih)")
    bp = R["best_params"]
    st.dataframe(pd.DataFrame({"Nilai": {k: str(v) for k, v in bp.items()}}))
    st.write(f"MAE validasi model awal: {rp(R['mae_cv_awal'], 2)}  ·  model terbaik: {rp(R['mae_cv_terbaik'], 2)}")
    st.markdown("**Metrik lengkap data uji 2025**")
    st.dataframe(pd.DataFrame({"Nilai": {
        "MAE (Rp/kg)": m["MAE"], "MSE": m["MSE"], "RMSE (Rp/kg)": m["RMSE"],
        "MAPE (%)": m["MAPE"], "WAPE (%)": m["WAPE"]}}).round(4))
    st.markdown("**Tabel pengujian 2025**")
    t = tu.copy()
    t.insert(0, "Bulan", [nama_bulan(d) for d in t.index])
    st.dataframe(t.round(2), hide_index=True)
    st.markdown("**Seberapa penting tiap harga bulan sebelumnya**")
    imp = R["importance"].rename(index={"Lag_1": "1 bulan sebelumnya", "Lag_2": "2 bulan sebelumnya",
                                        "Lag_3": "3 bulan sebelumnya"})
    fig = go.Figure(go.Bar(x=imp.values, y=imp.index, orientation="h", marker_color=TEAL))
    fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), height=220, plot_bgcolor="white")
    st.plotly_chart(fig)
    st.markdown("**10 kombinasi parameter terbaik**")
    st.dataframe(R["tabel_gs"].head(10).round(3), hide_index=True)
