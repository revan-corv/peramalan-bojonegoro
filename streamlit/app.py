"""Aplikasi satu halaman untuk forecast harga beras."""
import streamlit as st

st.set_page_config(page_title="Forecast Harga Beras Bojonegoro", layout="wide")

st.markdown(
    """
    <style>
    .block-container {padding-top: 2.2rem; max-width: 1150px;}
    [data-testid="stMetricValue"] {font-size: 1.55rem;}
    h1 {font-size: 1.9rem !important;}
    h2 {font-size: 1.35rem !important; margin-top: 1.2rem;}
    </style>
    """,
    unsafe_allow_html=True,
)

"""Halaman 2: ruang coba-coba. Pengguna bebas mengubah data dan pengaturan model."""
import io

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from common import (BULAN_ID, GREY, ORANGE, TARGET_COLAB, TEAL, cari_parameter, hasil_colab, jalankan,
                    kategori_mape, load_builtin, nama_bulan, parse_upload, rapikan_series, rp)

COLAB = hasil_colab()

# ----------------------------------------------------------------------------
# Nilai awal pengaturan (disimpan di session_state agar bisa diubah lewat tombol)
# ----------------------------------------------------------------------------
DEFAULTS = {"k_est": 100, "k_batas": False, "k_depth": 5, "k_split": 2, "k_leaf": 1, "k_feat": "1.0",
            "k_boot": True, "k_lags": 3, "k_bulan": False, "k_splitmode": "80:20", "k_splitval": 12,
            "k_eval": "One-step-ahead"}
for k, v in DEFAULTS.items():
    st.session_state.setdefault(k, v)
st.session_state.setdefault("k_mode", "manual")


def isi_pengaturan(p):
    st.session_state["k_est"] = int(p["n_estimators"])
    st.session_state["k_batas"] = p["max_depth"] is not None
    if p["max_depth"] is not None:
        st.session_state["k_depth"] = int(p["max_depth"])
    st.session_state["k_split"] = int(p["min_samples_split"])
    st.session_state["k_leaf"] = int(p["min_samples_leaf"])
    st.session_state["k_feat"] = str(p["max_features"])


def terapkan_tuning():
    isi_pengaturan(st.session_state["tuned"]["params"])


def samakan_colab():
    st.session_state["k_mode"] = "colab"
    isi_pengaturan(COLAB["best_params"])
    st.session_state.update({"k_boot": True, "k_lags": 3, "k_bulan": False,
                             "k_splitmode": "Jumlah bulan terakhir", "k_splitval": 12,
                             "k_eval": "One-step-ahead"})


def atur_sendiri():
    # Beralih ke konfigurasi manual tanpa mengubah nilai parameter yang sedang dipakai.
    st.session_state["k_mode"] = "manual"


# ----------------------------------------------------------------------------
# Sidebar
# ----------------------------------------------------------------------------
sb = st.sidebar
sb.divider()
sb.subheader("Langkah 1 · Pilih data")
sumber = sb.radio("Sumber data", ["Data bawaan (Bojonegoro)", "Unggah CSV/Excel", "Input manual"],
                  label_visibility="collapsed")

try:
    if sumber.startswith("Data bawaan"):
        tabel_data = load_builtin()
    elif sumber.startswith("Unggah"):
        file = sb.file_uploader("File data", type=["csv", "xlsx", "xls"],
                                help="Format: kolom Tahun + Bulan, atau kolom Tanggal, lalu satu atau lebih kolom harga.")
        if file is None:
            st.title("Forecast Harga Beras")
            st.info("Unggah file data di sidebar untuk memulai. Contoh format: kolom **Tanggal** dan **Harga**, "
                    "atau kolom **Tahun**, **Bulan**, dan kolom harga.")
            st.stop()
        tabel_data = parse_upload(file)
    else:
        sb.caption("Isi tabel di bawah, bisa tempel dari Excel. Tanggal diisi tanggal 1 tiap bulan.")
        kosong = pd.DataFrame({"Tanggal": pd.Series(dtype="datetime64[ns]"), "Harga": pd.Series(dtype="float")})
        edit = sb.data_editor(kosong, num_rows="dynamic", key="editor_manual",
                              column_config={"Tanggal": st.column_config.DateColumn(format="MMM YYYY"),
                                             "Harga": st.column_config.NumberColumn(format="%.0f")})
        edit = edit.dropna()
        if len(edit) < 20:
            st.title("Forecast Harga Beras")
            st.info(f"Data manual baru {len(edit)} baris. Minimal sekitar 20 bulan agar model bisa belajar.")
            st.stop()
        tabel_data = edit.set_index(pd.to_datetime(edit["Tanggal"]))[["Harga"]]
except Exception as e:
    st.title("Forecast Harga Beras")
    st.error(f"Gagal membaca data: {e}")
    st.stop()

target = tabel_data.columns[0]
if tabel_data.shape[1] > 1:
    idx = list(tabel_data.columns).index(TARGET_COLAB) if TARGET_COLAB in tabel_data.columns else 0
    target = sb.selectbox("Harga yang diramal", tabel_data.columns, index=idx)
interpolasi = sb.checkbox("Isi bulan kosong secara otomatis", value=False,
                          help="Jika ada bulan yang tidak punya data, nilainya diisi dari rata-rata tetangganya.")

kunci_extra = f"{sumber}|{target}"
extra_all = st.session_state.setdefault("extra", {})
extra = extra_all.get(kunci_extra, {})
s_dasar = tabel_data[target].dropna()
if extra:
    tambahan = pd.Series(extra, dtype=float)
    tambahan.index = pd.DatetimeIndex(tambahan.index)
    s_dasar = pd.concat([s_dasar, tambahan])
    s_dasar = s_dasar[~s_dasar.index.duplicated(keep="last")]
try:
    series = rapikan_series(s_dasar, interpolasi)
except ValueError as e:
    st.title("Forecast Harga Beras")
    st.error(str(e))
    st.stop()

sb.subheader("Langkah 2 · Atur model")
b1, b2 = sb.columns(2)
b1.button("Samakan dengan Colab", on_click=samakan_colab, use_container_width=True,
          help="Mengisi semua pengaturan sesuai hasil di halaman Hasil Penelitian.")
b2.button("Atur Sendiri", on_click=atur_sendiri, use_container_width=True,
          help="Gunakan dan ubah parameter secara manual sesuai kebutuhan.")
if st.session_state["k_mode"] == "colab":
    sb.caption("Mode aktif: konfigurasi Google Colab. Anda tetap dapat mengubah parameter di bawah.")
else:
    sb.caption("Mode aktif: konfigurasi manual. Atur parameter model sesuai kebutuhan.")

split_mode = sb.selectbox("Pembagian data belajar : ujian", ["80:20", "70:30", "90:10", "Jumlah bulan terakhir"],
                          key="k_splitmode",
                          help="Contoh 80:20 berarti 80% data awal untuk belajar dan 20% data terbaru untuk ujian.")
split_val = 12
if split_mode == "Jumlah bulan terakhir":
    split_val = sb.number_input("Jumlah bulan untuk ujian", 3, max(3, len(series) // 2), key="k_splitval")

n_lags = sb.slider("Berapa bulan ke belakang yang dilihat", 1, 12, key="k_lags",
                   help="3 berarti model melihat harga 1, 2, dan 3 bulan sebelumnya untuk menebak bulan ini.")
pakai_bulan = sb.checkbox("Pertimbangkan juga nama bulan (pola musiman)", key="k_bulan",
                          help="Berguna jika harga punya pola tahunan, misalnya naik tiap musim paceklik.")

sb.markdown("**Pengaturan Random Forest**")
n_est = sb.number_input("Jumlah pohon (n_estimators)", 10, 1000, step=10, key="k_est",
                        help="Lebih banyak pohon biasanya lebih stabil, tetapi perhitungan lebih lama.")
batas = sb.checkbox("Batasi kedalaman pohon", key="k_batas",
                    help="Pohon yang terlalu dalam bisa menghafal data (overfitting). Membatasinya membuat model lebih sederhana.")
max_depth = sb.slider("Kedalaman maksimal (max_depth)", 1, 30, key="k_depth") if batas else None
min_split = sb.number_input("Minimal data untuk memecah cabang (min_samples_split)", 2, 50, key="k_split",
                            help="Semakin besar, pohon semakin sederhana.")
min_leaf = sb.number_input("Minimal data di ujung cabang (min_samples_leaf)", 1, 50, key="k_leaf",
                           help="Semakin besar, tebakan semakin halus dan tidak terpengaruh data aneh.")
max_feat_raw = sb.selectbox("Fitur yang dipertimbangkan tiap pecahan (max_features)",
                            ["1.0", "0.5", "sqrt", "log2"], key="k_feat",
                            help="1.0 = semua fitur dipakai. sqrt/log2 = hanya sebagian dipilih acak, membuat pohon lebih beragam.")
bootstrap = sb.checkbox("Pohon belajar dari contekan acak (bootstrap)", key="k_boot",
                        help="Setiap pohon belajar dari sampel acak data. Disarankan aktif.")
with sb.expander("Pengaturan lanjutan"):
    criterion = st.selectbox("Ukuran kesalahan saat memecah (criterion)",
                             ["squared_error", "absolute_error", "friedman_mse"])
    seed = st.number_input("random_state", 0, 9999, 42, help="Angka tetap agar hasil bisa diulang persis sama.")

params = dict(
    n_estimators=int(n_est), max_depth=max_depth, min_samples_split=int(min_split),
    min_samples_leaf=int(min_leaf),
    max_features=float(max_feat_raw) if max_feat_raw[0].isdigit() else max_feat_raw,
    bootstrap=bootstrap, criterion=criterion, random_state=int(seed),
)

sb.subheader("Langkah 3 · Ramalan")
mode_eval = sb.radio("Cara menguji model", ["One-step-ahead", "Rekursif"], key="k_eval",
                     help="One-step-ahead: setiap bulan ditebak memakai harga asli bulan-bulan sebelumnya (seperti di Colab). "
                          "Rekursif: model memakai tebakannya sendiri, lebih sulit tetapi lebih realistis untuk ramalan jauh.")
latih_ulang = sb.checkbox("Belajar ulang dari seluruh data sebelum meramal", value=True)
horizon = sb.slider("Berapa bulan ke depan diramal", 1, 36, 12)

with sb.expander("Cari pengaturan terbaik otomatis"):
    st.caption("Komputer mencoba banyak kombinasi lalu memilih yang kesalahannya paling kecil. "
               "Hanya memakai data belajar, tidak mengintip data ujian.")
    g_est = st.multiselect("Jumlah pohon", [50, 100, 200, 300, 500], default=[100, 200])
    g_depth = st.multiselect("Kedalaman maksimal", [None, 3, 5, 8, 12], default=[None, 5],
                             format_func=lambda x: "Tanpa batas" if x is None else str(x))
    g_split = st.multiselect("min_samples_split", [2, 4, 6, 10], default=[2, 4])
    g_leaf = st.multiselect("min_samples_leaf", [1, 2, 3, 5], default=[1, 2])
    g_feat = st.multiselect("max_features", ["1.0", "0.5", "sqrt", "log2"], default=["1.0", "sqrt"])
    grid = {"n_estimators": g_est, "max_depth": g_depth, "min_samples_split": g_split,
            "min_samples_leaf": g_leaf, "max_features": [float(f) if f[0].isdigit() else f for f in g_feat]}
    n_kombinasi = int(np.prod([len(v) for v in grid.values()]))
    st.caption(f"{n_kombinasi} kombinasi akan dicoba")
    if st.button("Mulai mencari", disabled=n_kombinasi == 0 or n_kombinasi > 300):
        try:
            grid_key = tuple((k, tuple(v)) for k, v in grid.items())
            best, skor, tabel_gs = cari_parameter(series, n_lags, pakai_bulan, split_mode, int(split_val),
                                                  grid_key, int(seed))
            st.session_state["tuned"] = {"params": best, "mae": skor, "tabel": tabel_gs}
        except Exception as e:
            st.error(f"Pencarian gagal: {e}")
    if n_kombinasi > 300:
        st.warning("Maksimal 300 kombinasi.")
    if "tuned" in st.session_state:
        t = st.session_state["tuned"]
        st.success(f"Terbaik: {t['params']}\n\nMAE validasi: {t['mae']:,.1f}")
        st.button("Pakai pengaturan ini", on_click=terapkan_tuning)

# ----------------------------------------------------------------------------
# Halaman utama
# ----------------------------------------------------------------------------
st.title("Forecast Harga Beras")
st.caption(f"{target} · data {nama_bulan(series.index[0])} – {nama_bulan(series.index[-1])} ({len(series)} bulan)")

with st.expander("Panduan singkat: cara memakai halaman ini", expanded=False):
    st.markdown(
        "1. **Pilih data** di sidebar. Boleh pakai data bawaan, unggah file sendiri, atau ketik manual. "
        "Anda juga bisa menambah harga bulan baru di tab **Data**.\n"
        "2. **Atur model** di sidebar. Tidak paham istilahnya? Arahkan kursor ke tanda tanya (?) di sebelah pengaturan. "
        "Tombol **Samakan dengan Colab** mengisi parameter sesuai Google Colab, sedangkan **Atur Sendiri** memungkinkan Anda mengubah parameter secara manual.\n"
        "3. **Lihat hasilnya** di bawah. Hasil langsung berubah setiap pengaturan diganti.\n\n"
        "Hasil pembanding Google Colab tetap digunakan saat Anda memilih **Samakan dengan Colab**.")

try:
    hasil = jalankan(series, n_lags, pakai_bulan, split_mode, int(split_val), mode_eval,
                     params, latih_ulang, horizon)
except Exception as e:
    st.error(f"Model tidak dapat dilatih: {e}")
    st.stop()

mu, ml, tu = hasil["m_uji"], hasil["m_latih"], hasil["tabel_uji"]
fc = hasil["forecast"]
kat, tingkat = kategori_mape(mu["MAPE"])

st.subheader("Hasil singkat")
pesan = (f"Pada data ujian ({nama_bulan(tu.index[0])} – {nama_bulan(tu.index[-1])}), tebakan model rata-rata meleset "
         f"**{rp(mu['MAE'])} per kg** atau **{mu['MAPE']:.2f}%** dari harga sebenarnya. Tingkat akurasinya **{kat}**.")
getattr(st, tingkat)(pesan, icon=":material/target:")

sama_dgn_colab = (tu.index.equals(COLAB["tabel_uji"].index) and target == TARGET_COLAB and mode_eval == "One-step-ahead")
if sama_dgn_colab:
    d = mu["MAE"] - COLAB["metrik"]["MAE"]
    if abs(d) < 0.5:
        st.caption(f"Sama dengan hasil Colab (MAE {rp(COLAB['metrik']['MAE'])}).")
    else:
        st.caption(f"Dibanding hasil Colab (MAE {rp(COLAB['metrik']['MAE'])}), pengaturan ini "
                   f"{'lebih buruk' if d > 0 else 'lebih baik'} sebesar {rp(abs(d))} per kg.")
else:
    st.caption(f"Pembanding: hasil Colab MAE {rp(COLAB['metrik']['MAE'])}. Perbandingan yang adil hanya jika data uji, "
               "harga yang diramal, dan cara uji sama dengan Colab (tekan **Samakan dengan Colab**).")

c = st.columns(4)
for col, (lbl, val, bantuan) in zip(c, [
    ("Rata-rata meleset (MAE)", rp(mu["MAE"]) + "/kg", "Selisih rata-rata tebakan dan harga sebenarnya. Makin kecil makin baik."),
    ("Penalti kesalahan besar (RMSE)", rp(mu["RMSE"]) + "/kg", "Seperti MAE, tetapi kesalahan besar dihitung lebih berat."),
    ("Meleset dalam persen (MAPE)", f"{mu['MAPE']:.2f}%", "Di bawah 10% sangat baik, 10–20% baik, 20–50% cukup."),
    ("R²", f"{mu['R2']:.3f}", "Makin dekat 1 makin baik. Negatif berarti lebih buruk daripada sekadar menebak harga rata-rata."),
]):
    with col.container(border=True):
        st.metric(lbl, val, help=bantuan)

tab1, tab2, tab3, tab4, tab5 = st.tabs(
    ["Tebakan vs sebenarnya", "Detail pengujian", "Ramalan", "Data", "Pengaturan & penjelasan"])

LAYOUT = dict(margin=dict(l=10, r=10, t=10, b=10), height=400, hovermode="x unified",
              legend=dict(orientation="h", y=1.1), plot_bgcolor="white",
              xaxis=dict(showgrid=False, title=None),
              yaxis=dict(gridcolor="#eef0f2", title="Harga (Rp/kg)", tickformat=","))

with tab1:
    tampil_latih = st.checkbox("Tampilkan juga data bahan belajar", value=False)
    fig = go.Figure()
    if tampil_latih:
        s_latih = series.loc[hasil["idx_latih"]]
        fig.add_scatter(x=s_latih.index, y=s_latih.values, name="Bahan belajar", line=dict(color=GREY, width=1.5))
    fig.add_scatter(x=tu.index, y=tu["Aktual"], name="Harga sebenarnya", mode="lines+markers",
                    line=dict(color=TEAL, width=2.5))
    fig.add_scatter(x=tu.index, y=tu["Prediksi"], name="Tebakan model", mode="lines+markers",
                    line=dict(color=ORANGE, width=2.5, dash="dot"))
    fig.update_layout(**LAYOUT)
    st.plotly_chart(fig)
    st.caption("Makin berdekatan garis hijau dan oranye, makin bagus modelnya.")

with tab2:
    tampil = tu.copy()
    tampil.insert(0, "Bulan", [nama_bulan(d) for d in tampil.index])
    st.dataframe(tampil.rename(columns={"Error": "Selisih (aktual − tebakan)", "Abs Error": "Selisih mutlak",
                                        "APE (%)": "Selisih (%)"}).round(2), hide_index=True)
    fig = go.Figure(go.Bar(x=tu.index, y=tu["Error"], marker_color=[TEAL if e >= 0 else ORANGE for e in tu["Error"]]))
    fig.update_layout(**{**LAYOUT, "height": 280, "yaxis_title": "Selisih (Rp/kg)", "showlegend": False})
    st.plotly_chart(fig)
    st.caption("Batang hijau: tebakan lebih rendah dari harga sebenarnya. Batang oranye: tebakan lebih tinggi.")
    st.markdown("**Nilai kesalahan: bahan belajar vs ujian**")
    st.dataframe(pd.DataFrame({"Bahan belajar": ml, "Ujian": mu}).T[["MAE", "RMSE", "MAPE", "R2"]].round(3))
    st.caption("Jika kesalahan saat belajar jauh lebih kecil daripada saat ujian, model kemungkinan menghafal data "
               "(overfitting). Coba batasi kedalaman pohon atau naikkan min_samples_leaf.")
    st.download_button("Unduh tabel pengujian (CSV)", tampil.to_csv(index=False).encode(), "pengujian.csv", "text/csv")

with tab3:
    n_hist = st.slider("Berapa bulan riwayat ditampilkan", 12, len(series), min(36, len(series)))
    hist = series.iloc[-n_hist:]
    fig = go.Figure()
    fig.add_scatter(x=hist.index, y=hist.values, name="Harga sebenarnya", line=dict(color=TEAL, width=2.5))
    fig.add_scatter(x=fc.index, y=fc["Atas"], line=dict(width=0), showlegend=False, hoverinfo="skip")
    fig.add_scatter(x=fc.index, y=fc["Bawah"], line=dict(width=0), fill="tonexty",
                    fillcolor="rgba(224,122,63,0.18)", name="Kisaran kemungkinan", hoverinfo="skip")
    sambung = pd.concat([hist.iloc[[-1]].rename("Prediksi"), fc["Prediksi"]])
    fig.add_scatter(x=sambung.index, y=sambung.values, name="Ramalan", mode="lines+markers",
                    line=dict(color=ORANGE, width=2.5, dash="dot"))
    fig.update_layout(**LAYOUT)
    st.plotly_chart(fig)
    out = fc.copy()
    out.insert(0, "Bulan", [nama_bulan(d) for d in out.index])
    out = out.rename(columns={"Prediksi": "Ramalan (Rp/kg)", "Bawah": "Kisaran bawah", "Atas": "Kisaran atas"})
    st.dataframe(out.round(0), hide_index=True)
    st.caption("Ramalan bulan pertama dipakai untuk meramal bulan berikutnya, jadi bulan yang jauh lebih tidak pasti. "
               "Kisaran diambil dari perbedaan tebakan antar pohon, bukan perhitungan statistik resmi.")
    buf = io.BytesIO()
    out.to_excel(buf, index=False)
    d1, d2, _ = st.columns([1, 1, 3])
    d1.download_button("Unduh CSV", out.to_csv(index=False).encode(), "ramalan.csv", "text/csv")
    d2.download_button("Unduh Excel", buf.getvalue(), "ramalan.xlsx",
                       "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

with tab4:
    st.markdown("**Tambah harga bulan baru**")
    st.caption(f"Data terakhir saat ini: {nama_bulan(series.index[-1])}. Isi harga bulan berikutnya "
               "(atau timpa bulan yang sudah ada), model akan otomatis belajar ulang.")
    berikut = series.index[-1] + pd.offsets.MonthBegin(1)
    with st.form("tambah"):
        f1, f2, f3, f4 = st.columns([2, 1, 2, 1])
        b = f1.selectbox("Bulan", range(1, 13), index=berikut.month - 1, format_func=lambda m: BULAN_ID[m - 1])
        th = f2.number_input("Tahun", 2000, 2100, berikut.year)
        harga = f3.number_input("Harga (Rp/kg)", 0.0, step=50.0, value=float(series.iloc[-1]))
        f4.write("")
        kirim = f4.form_submit_button("Tambah")
    if kirim:
        extra_all.setdefault(kunci_extra, {})[pd.Timestamp(int(th), int(b), 1)] = float(harga)
        st.rerun()
    if extra:
        st.write(f"Data tambahan yang aktif: {len(extra)} bulan")
        st.dataframe(pd.DataFrame({"Bulan": [nama_bulan(pd.Timestamp(k)) for k in sorted(extra)],
                                   "Harga": [extra[k] for k in sorted(extra)]}), hide_index=True)
        if st.button("Hapus semua data tambahan"):
            extra_all[kunci_extra] = {}
            st.rerun()
    st.divider()
    st.markdown(f"**Data yang dipakai model** ({len(series)} bulan)")
    ca, cb = st.columns([2, 1])
    ca.dataframe(series.rename("Harga").to_frame().assign(Bulan=[nama_bulan(d) for d in series.index])
                 [["Bulan", "Harga"]].iloc[::-1], hide_index=True, height=320)
    cb.dataframe(series.describe().round(2).rename("Nilai"), height=320)
    st.download_button("Unduh data lengkap (CSV)", series.rename("Harga").to_csv().encode(),
                       "data_lengkap.csv", "text/csv")

with tab5:
    ca, cb = st.columns(2)
    with ca:
        st.markdown("**Pengaturan yang sedang dipakai**")
        st.dataframe(pd.DataFrame({"Nilai": {k: str(v) for k, v in params.items()}}))
    with cb:
        st.markdown("**Harga bulan mana yang paling berpengaruh**")
        imp = hasil["importance"].rename(index=lambda n: n.replace("Lag_", "").join(["", " bulan sebelumnya"])
                                         if n.startswith("Lag_") else "Nama bulan")
        fig = go.Figure(go.Bar(x=imp.values, y=imp.index, orientation="h", marker_color=TEAL))
        fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), height=260, plot_bgcolor="white",
                          xaxis=dict(gridcolor="#eef0f2"))
        st.plotly_chart(fig)
    if "tuned" in st.session_state:
        st.markdown("**Hasil pencarian otomatis (10 teratas)**")
        st.dataframe(st.session_state["tuned"]["tabel"].head(10).round(3), hide_index=True)
