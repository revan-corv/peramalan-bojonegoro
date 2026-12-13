"""Forecast harga beras dengan Random Forest (Streamlit).

Alur mengikuti notebook Colab: fitur lag -> split kronologis -> evaluasi
-> latih ulang pada seluruh data -> forecast rekursif.
"""
import io
import re
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GridSearchCV, TimeSeriesSplit

st.set_page_config(page_title="Forecast Harga Beras", layout="wide")

DATA_PATH = Path(__file__).parent / "data_beras_bojonegoro.csv"
BULAN_ID = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
            "Agustus", "September", "Oktober", "November", "Desember"]
BULAN_KODE = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "mei": 5, "may": 5,
              "jun": 6, "jul": 7, "agu": 8, "aug": 8, "sep": 9, "okt": 10,
              "oct": 10, "nov": 11, "des": 12, "dec": 12}
TEAL, ORANGE, GREY = "#1f7a7a", "#e07a3f", "#9aa5b1"

st.markdown(
    """
    <style>
    .block-container {padding-top: 2.2rem; max-width: 1200px;}
    [data-testid="stMetricValue"] {font-size: 1.6rem;}
    h1 {font-size: 1.9rem !important;}
    </style>
    """,
    unsafe_allow_html=True,
)


def nama_bulan(ts):
    return f"{BULAN_ID[ts.month - 1]} {ts.year}"


# ----------------------------------------------------------------------------
# Membaca data
# ----------------------------------------------------------------------------
def parse_harga(v):
    """Ubah nilai harga (angka atau teks format Indonesia) menjadi float."""
    if pd.isna(v):
        return np.nan
    if isinstance(v, (int, float, np.number)):
        return float(v)
    t = re.sub(r"[^0-9,.-]", "", str(v).replace("Rp", "").replace("rp", ""))
    if "," in t and "." in t:
        t = t.replace(".", "").replace(",", ".")
    elif "," in t:
        t = t.replace(",", ".")
    elif "." in t:
        bagian = t.split(".")
        if all(len(p) == 3 for p in bagian[1:]):
            t = "".join(bagian)
    try:
        return float(t)
    except ValueError:
        return np.nan


def parse_bulan(v):
    if pd.isna(v):
        return np.nan
    if isinstance(v, (int, float, np.number)):
        return int(v)
    s = str(v).strip().lower()
    return int(s) if s.isdigit() else BULAN_KODE.get(s[:3], np.nan)


def load_builtin():
    df = pd.read_csv(DATA_PATH, parse_dates=["Tanggal"])
    return df.set_index("Tanggal").sort_index()


def parse_upload(file):
    """Baca CSV/Excel. Mendukung format (Tahun, Bulan, ...) atau (Tanggal, ...)."""
    name = file.name.lower()
    if name.endswith((".xlsx", ".xls")):
        raw = pd.read_excel(file, header=None)
    else:
        raw = pd.read_csv(file, header=None, sep=None, engine="python")

    mode, hdr = None, None
    for i in range(min(len(raw), 30)):
        vals = [str(v).strip().lower() for v in raw.iloc[i]]
        if "tahun" in vals and "bulan" in vals:
            mode, hdr = "tahun_bulan", i
            break
        if any(v in ("tanggal", "date", "periode", "bulan") for v in vals):
            mode, hdr = "tanggal", i
            break
    if mode is None:
        raise ValueError("Header tidak ditemukan. Gunakan kolom 'Tahun' + 'Bulan' atau 'Tanggal'.")

    df = raw.iloc[hdr + 1:].copy()
    df.columns = [str(c).strip() for c in raw.iloc[hdr]]
    df = df.dropna(how="all")

    if mode == "tahun_bulan":
        kt = next(c for c in df.columns if c.lower() == "tahun")
        kb = next(c for c in df.columns if c.lower() == "bulan")
        df[kt] = pd.to_numeric(df[kt], errors="coerce").ffill()
        df["_b"] = df[kb].apply(parse_bulan)
        df = df.dropna(subset=[kt, "_b"])
        tgl = pd.to_datetime(dict(year=df[kt].astype(int), month=df["_b"].astype(int), day=1))
        isi = df.drop(columns=[kt, kb, "_b"])
    else:
        kd = next(c for c in df.columns if c.lower() in ("tanggal", "date", "periode", "bulan"))
        tgl = pd.to_datetime(df[kd], errors="coerce")
        isi = df.drop(columns=[kd])
        ok = tgl.notna()
        tgl, isi = tgl[ok], isi[ok]

    isi = isi.loc[:, [c for c in isi.columns if c.lower() != "nan"]].apply(lambda s: s.map(parse_harga))
    isi = isi.loc[:, isi.notna().mean() >= 0.8]
    if isi.empty:
        raise ValueError("Tidak ada kolom harga numerik yang terbaca.")
    isi.index = pd.DatetimeIndex(tgl).to_period("M").to_timestamp()
    isi = isi[~isi.index.duplicated(keep="last")].sort_index()
    isi.index.name = "Tanggal"
    return isi


def rapikan_series(s, interpolasi):
    """Pastikan deret bulanan lengkap tanpa celah."""
    s = s.dropna().sort_index()
    s.index = s.index.to_period("M").to_timestamp()
    s = s[~s.index.duplicated(keep="last")]
    penuh = pd.date_range(s.index.min(), s.index.max(), freq="MS")
    hilang = penuh.difference(s.index)
    if len(hilang):
        if not interpolasi:
            raise ValueError(
                "Ada bulan yang kosong: " + ", ".join(nama_bulan(d) for d in hilang[:8])
                + (" ..." if len(hilang) > 8 else "")
                + ". Lengkapi data atau aktifkan interpolasi di sidebar."
            )
        s = s.reindex(penuh).interpolate()
    return s.astype(float)


# ----------------------------------------------------------------------------
# Model
# ----------------------------------------------------------------------------
def buat_supervised(s, n_lags, pakai_bulan):
    df = pd.DataFrame({"y": s})
    for k in range(1, n_lags + 1):
        df[f"Lag_{k}"] = s.shift(k)
    if pakai_bulan:
        df["Bulan"] = s.index.month
    df = df.dropna()
    return df, [c for c in df.columns if c != "y"]


def hitung_n_uji(n, mode, nilai):
    if mode == "Jumlah bulan terakhir":
        return int(nilai)
    persen = {"80:20": 0.2, "70:30": 0.3, "90:10": 0.1}[mode]
    return max(1, round(n * persen))


def metrik(y, p):
    y, p = np.asarray(y, float), np.asarray(p, float)
    mse = mean_squared_error(y, p)
    nz = y != 0
    return {
        "MAE": mean_absolute_error(y, p),
        "RMSE": float(np.sqrt(mse)),
        "MAPE": float(np.mean(np.abs(y[nz] - p[nz]) / np.abs(y[nz])) * 100),
        "R2": r2_score(y, p) if len(y) > 1 else np.nan,
    }


def buat_model(params):
    return RandomForestRegressor(n_jobs=-1, **params)


def prediksi_rekursif(model, riwayat, tanggal, n_lags, pakai_bulan, feat_cols):
    """Prediksi multi-langkah: hasil prediksi dipakai sebagai lag bulan berikutnya."""
    hist = list(map(float, riwayat))
    rows = []
    for t in tanggal:
        fitur = {f"Lag_{k}": hist[-k] for k in range(1, n_lags + 1)}
        if pakai_bulan:
            fitur["Bulan"] = t.month
        x = np.array([[fitur[c] for c in feat_cols]], dtype=np.float32)
        per_pohon = np.array([e.predict(x)[0] for e in model.estimators_])
        mean = float(per_pohon.mean())
        rows.append((t, mean, np.percentile(per_pohon, 10), np.percentile(per_pohon, 90)))
        hist.append(mean)
    return pd.DataFrame(rows, columns=["Tanggal", "Prediksi", "Bawah", "Atas"]).set_index("Tanggal")


@st.cache_data(show_spinner="Melatih model...")
def jalankan(series, n_lags, pakai_bulan, split_mode, split_val, mode_eval,
             params, latih_ulang, horizon):
    sup, feat = buat_supervised(series, n_lags, pakai_bulan)
    n_uji = hitung_n_uji(len(sup), split_mode, split_val)
    n_latih = len(sup) - n_uji
    if n_latih < 10:
        raise ValueError(f"Data latih hanya {n_latih} observasi. Kurangi data uji atau jumlah lag.")
    latih, uji = sup.iloc[:n_latih], sup.iloc[n_latih:]

    model = buat_model(params).fit(latih[feat], latih["y"])
    pred_latih = model.predict(latih[feat])

    if mode_eval == "One-step-ahead":
        pred_uji = model.predict(uji[feat])
    else:
        riwayat = series.loc[: latih.index[-1]].values
        pred_uji = prediksi_rekursif(model, riwayat, uji.index, n_lags, pakai_bulan, feat)["Prediksi"].values

    tabel = pd.DataFrame({"Aktual": uji["y"].values, "Prediksi": pred_uji}, index=uji.index)
    tabel["Error"] = tabel["Aktual"] - tabel["Prediksi"]
    tabel["Abs Error"] = tabel["Error"].abs()
    tabel["APE (%)"] = tabel["Abs Error"] / tabel["Aktual"].abs() * 100

    model_akhir = buat_model(params).fit(sup[feat], sup["y"]) if latih_ulang else model
    tgl_f = pd.date_range(series.index[-1] + pd.offsets.MonthBegin(1), periods=horizon, freq="MS")
    forecast = prediksi_rekursif(model_akhir, series.values, tgl_f, n_lags, pakai_bulan, feat)

    return {
        "n_latih": n_latih, "n_uji": n_uji, "tabel_uji": tabel,
        "m_uji": metrik(uji["y"], pred_uji), "m_latih": metrik(latih["y"], pred_latih),
        "idx_latih": latih.index, "forecast": forecast,
        "importance": pd.Series(model_akhir.feature_importances_, index=feat).sort_values(),
        "feat": feat,
    }


@st.cache_data(show_spinner="Mencari parameter terbaik...")
def cari_parameter(series, n_lags, pakai_bulan, split_mode, split_val, grid, seed):
    sup, feat = buat_supervised(series, n_lags, pakai_bulan)
    n_latih = len(sup) - hitung_n_uji(len(sup), split_mode, split_val)
    latih = sup.iloc[:n_latih]
    n_splits = max(2, min(4, n_latih // 8))
    gs = GridSearchCV(
        RandomForestRegressor(random_state=seed, n_jobs=1),
        dict(grid), cv=TimeSeriesSplit(n_splits=n_splits),
        scoring="neg_mean_absolute_error", n_jobs=-1,
    )
    gs.fit(latih[feat], latih["y"])
    hasil = pd.DataFrame(gs.cv_results_)
    hasil["MAE CV"] = -hasil["mean_test_score"]
    hasil = hasil.sort_values("rank_test_score")[["rank_test_score", "params", "MAE CV"]]
    hasil["params"] = hasil["params"].astype(str)
    return gs.best_params_, -gs.best_score_, hasil.rename(columns={"rank_test_score": "Peringkat", "params": "Parameter"})


# ----------------------------------------------------------------------------
# Sidebar
# ----------------------------------------------------------------------------
DEFAULTS = {"k_est": 100, "k_batas": False, "k_depth": 5, "k_split": 2,
            "k_leaf": 1, "k_feat": "1.0", "k_boot": True}
for k, v in DEFAULTS.items():
    st.session_state.setdefault(k, v)


def terapkan_tuning():
    best = st.session_state["tuned"]["params"]
    st.session_state["k_est"] = int(best["n_estimators"])
    st.session_state["k_batas"] = best["max_depth"] is not None
    if best["max_depth"] is not None:
        st.session_state["k_depth"] = int(best["max_depth"])
    st.session_state["k_split"] = int(best["min_samples_split"])
    st.session_state["k_leaf"] = int(best["min_samples_leaf"])
    st.session_state["k_feat"] = str(best["max_features"])


sb = st.sidebar
sb.header("Data")
sumber = sb.radio("Sumber data", ["Data bawaan (Bojonegoro)", "Unggah CSV/Excel", "Input manual"],
                  label_visibility="collapsed")

try:
    if sumber.startswith("Data bawaan"):
        tabel_data = load_builtin()
    elif sumber.startswith("Unggah"):
        file = sb.file_uploader("File data", type=["csv", "xlsx", "xls"],
                                help="Format: kolom Tahun + Bulan, atau kolom Tanggal, lalu satu/lebih kolom harga.")
        if file is None:
            st.title("Forecast Harga Beras")
            st.info("Unggah file data di sidebar untuk memulai. Contoh format: kolom **Tanggal** dan **Harga**, "
                    "atau kolom **Tahun**, **Bulan**, dan kolom harga.")
            st.stop()
        tabel_data = parse_upload(file)
    else:
        sb.caption("Isi tabel di bawah (bisa tempel dari Excel). Tanggal diisi tanggal 1 tiap bulan.")
        kosong = pd.DataFrame({"Tanggal": pd.Series(dtype="datetime64[ns]"), "Harga": pd.Series(dtype="float")})
        edit = sb.data_editor(kosong, num_rows="dynamic", key="editor_manual",
                              column_config={"Tanggal": st.column_config.DateColumn(format="MMM YYYY"),
                                             "Harga": st.column_config.NumberColumn(format="%.0f")})
        edit = edit.dropna()
        if len(edit) < 20:
            st.title("Forecast Harga Beras")
            st.info(f"Data manual baru {len(edit)} baris. Minimal sekitar 20 bulan agar model bisa dilatih.")
            st.stop()
        tabel_data = edit.set_index(pd.to_datetime(edit["Tanggal"]))[["Harga"]]
except Exception as e:
    st.title("Forecast Harga Beras")
    st.error(f"Gagal membaca data: {e}")
    st.stop()

target = tabel_data.columns[0]
if tabel_data.shape[1] > 1:
    default_idx = list(tabel_data.columns).index("Beras Kualitas Bawah I") if "Beras Kualitas Bawah I" in tabel_data.columns else 0
    target = sb.selectbox("Kolom yang diramal", tabel_data.columns, index=default_idx)
interpolasi = sb.checkbox("Isi bulan kosong dengan interpolasi", value=False)

# data tambahan (diisi dari tab Data)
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

sb.header("Pengaturan model")
split_mode = sb.selectbox("Pembagian data latih : uji", ["80:20", "70:30", "90:10", "Jumlah bulan terakhir"])
split_val = 12
if split_mode == "Jumlah bulan terakhir":
    split_val = sb.number_input("Jumlah bulan uji", 3, max(3, len(series) // 2), 12)

n_lags = sb.slider("Jumlah lag (bulan sebelumnya)", 1, 12, 3,
                   help="Lag 3 berarti model memakai harga 1, 2, dan 3 bulan sebelumnya sebagai fitur.")
pakai_bulan = sb.checkbox("Tambahkan fitur nomor bulan (musiman)", value=False)

sb.subheader("Random Forest")
n_est = sb.number_input("n_estimators", 10, 1000, step=10, key="k_est", help="Jumlah pohon.")
batas = sb.checkbox("Batasi max_depth", key="k_batas")
max_depth = sb.slider("max_depth", 1, 30, key="k_depth") if batas else None
min_split = sb.number_input("min_samples_split", 2, 50, key="k_split")
min_leaf = sb.number_input("min_samples_leaf", 1, 50, key="k_leaf")
max_feat_raw = sb.selectbox("max_features", ["1.0", "0.5", "sqrt", "log2"], key="k_feat",
                            help="1.0 = semua fitur dipertimbangkan di setiap split.")
bootstrap = sb.checkbox("bootstrap", key="k_boot")
with sb.expander("Lanjutan"):
    criterion = st.selectbox("criterion", ["squared_error", "absolute_error", "friedman_mse"])
    seed = st.number_input("random_state", 0, 9999, 42)

params = dict(
    n_estimators=int(n_est), max_depth=max_depth, min_samples_split=int(min_split),
    min_samples_leaf=int(min_leaf),
    max_features=float(max_feat_raw) if max_feat_raw[0].isdigit() else max_feat_raw,
    bootstrap=bootstrap, criterion=criterion, random_state=int(seed),
)

sb.header("Evaluasi dan forecast")
mode_eval = sb.radio("Cara evaluasi data uji", ["One-step-ahead", "Rekursif"],
                     help="One-step-ahead: lag selalu memakai harga aktual (seperti di Colab). "
                          "Rekursif: lag memakai hasil prediksi sendiri, lebih ketat dan realistis untuk jangka panjang.")
latih_ulang = sb.checkbox("Latih ulang dengan seluruh data sebelum forecast", value=True)
horizon = sb.slider("Horizon forecast (bulan)", 1, 36, 12)

with sb.expander("Cari parameter otomatis (GridSearch)"):
    st.caption("Memakai TimeSeriesSplit hanya pada data latih.")
    g_est = st.multiselect("n_estimators", [50, 100, 200, 300, 500], default=[100, 200])
    g_depth = st.multiselect("max_depth", [None, 3, 5, 8, 12], default=[None, 5],
                             format_func=lambda x: "Tanpa batas" if x is None else str(x))
    g_split = st.multiselect("min_samples_split", [2, 4, 6, 10], default=[2, 4])
    g_leaf = st.multiselect("min_samples_leaf", [1, 2, 3, 5], default=[1, 2])
    g_feat = st.multiselect("max_features", ["1.0", "0.5", "sqrt", "log2"], default=["1.0", "sqrt"])
    grid = {"n_estimators": g_est, "max_depth": g_depth, "min_samples_split": g_split,
            "min_samples_leaf": g_leaf,
            "max_features": [float(f) if f[0].isdigit() else f for f in g_feat]}
    n_kombinasi = int(np.prod([len(v) for v in grid.values()]))
    st.caption(f"{n_kombinasi} kombinasi")
    if st.button("Jalankan pencarian", disabled=n_kombinasi == 0 or n_kombinasi > 300):
        try:
            grid_key = tuple((k, tuple(v)) for k, v in grid.items())
            best, skor, tabel_gs = cari_parameter(series, n_lags, pakai_bulan, split_mode, split_val,
                                                  grid_key, int(seed))
            st.session_state["tuned"] = {"params": best, "mae": skor, "tabel": tabel_gs}
        except Exception as e:
            st.error(f"Pencarian gagal: {e}")
    if n_kombinasi > 300:
        st.warning("Maksimal 300 kombinasi.")
    if "tuned" in st.session_state:
        t = st.session_state["tuned"]
        st.success(f"Terbaik: {t['params']}\n\nMAE validasi: {t['mae']:,.1f}")
        st.button("Terapkan ke pengaturan di atas", on_click=terapkan_tuning)

# ----------------------------------------------------------------------------
# Halaman utama
# ----------------------------------------------------------------------------
st.title("Forecast Harga Beras")
st.caption(f"Random Forest Regression · {target} · "
           f"{nama_bulan(series.index[0])} – {nama_bulan(series.index[-1])}")

try:
    hasil = jalankan(series, n_lags, pakai_bulan, split_mode, int(split_val), mode_eval,
                     params, latih_ulang, horizon)
except Exception as e:
    st.error(f"Model tidak dapat dilatih: {e}")
    st.stop()

mu, ml, tu = hasil["m_uji"], hasil["m_latih"], hasil["tabel_uji"]
fc = hasil["forecast"]

st.subheader("Ringkasan")
c = st.columns(4)
for col, (lbl, val) in zip(c, [
    ("Model", f"RF · {params['n_estimators']} pohon"),
    ("Skenario", split_mode if split_mode != "Jumlah bulan terakhir" else f"{int(split_val)} bln uji"),
    ("Data latih", f"{hasil['n_latih']} observasi"),
    ("Data uji", f"{hasil['n_uji']} observasi"),
]):
    with col.container(border=True):
        st.metric(lbl, val)

st.subheader("Hasil evaluasi")
c = st.columns(4)
for col, (lbl, val) in zip(c, [
    ("MAE (Rp/kg)", f"{mu['MAE']:,.2f}"), ("RMSE (Rp/kg)", f"{mu['RMSE']:,.2f}"),
    ("MAPE", f"{mu['MAPE']:.2f}%"), ("R²", f"{mu['R2']:.4f}"),
]):
    with col.container(border=True):
        st.metric(lbl, val)
st.caption(f"Evaluasi pada data uji dengan cara **{mode_eval}**. "
           f"Fitur: {', '.join(hasil['feat'])}.")

tab1, tab2, tab3, tab4, tab5 = st.tabs(
    ["Aktual vs Prediksi", "Detail Pengujian", "Forecast", "Data", "Konfigurasi Model"])

LAYOUT = dict(margin=dict(l=10, r=10, t=10, b=10), height=420, hovermode="x unified",
              legend=dict(orientation="h", y=1.08), yaxis_title="Harga (Rp/kg)",
              plot_bgcolor="white", xaxis=dict(showgrid=False, title=None),
              yaxis=dict(gridcolor="#eef0f2", title="Harga (Rp/kg)"))

with tab1:
    tampil_latih = st.checkbox("Tampilkan juga data latih", value=False)
    fig = go.Figure()
    if tampil_latih:
        s_latih = series.loc[hasil["idx_latih"]]
        fig.add_scatter(x=s_latih.index, y=s_latih.values, name="Aktual (latih)",
                        line=dict(color=GREY, width=1.5))
    fig.add_scatter(x=tu.index, y=tu["Aktual"], name="Aktual", mode="lines+markers",
                    line=dict(color=TEAL, width=2.5))
    fig.add_scatter(x=tu.index, y=tu["Prediksi"], name="Prediksi", mode="lines+markers",
                    line=dict(color=ORANGE, width=2.5, dash="dot"))
    fig.update_layout(**LAYOUT)
    st.plotly_chart(fig)
    st.caption("Garis hijau menunjukkan data aktual, garis putus-putus oranye menunjukkan prediksi model.")
    with st.expander("Cara membaca metrik"):
        st.markdown(
            "- **MAE**: rata-rata selisih absolut prediksi dan aktual (Rp/kg).\n"
            "- **RMSE**: seperti MAE tetapi lebih sensitif pada kesalahan besar.\n"
            "- **MAPE**: rata-rata kesalahan dalam persen terhadap harga aktual.\n"
            "- **R²**: seberapa baik model menjelaskan variasi data uji. Nilai negatif berarti "
            "model lebih buruk daripada sekadar memakai rata-rata data uji.\n\n"
            "Data uji yang sedikit membuat metrik mudah berubah, jadi bandingkan beberapa konfigurasi "
            "sebelum menyimpulkan.")

with tab2:
    tampil = tu.copy()
    tampil.insert(0, "Bulan", [nama_bulan(d) for d in tampil.index])
    st.dataframe(tampil.round(2), hide_index=True)
    fig = go.Figure(go.Bar(x=tu.index, y=tu["Error"], marker_color=[TEAL if e >= 0 else ORANGE for e in tu["Error"]]))
    fig.update_layout(**{**LAYOUT, "height": 300, "yaxis_title": "Error (aktual − prediksi)"})
    st.plotly_chart(fig)
    st.markdown("**Latih vs uji**")
    st.dataframe(pd.DataFrame({"Data latih": ml, "Data uji": mu}).T.round(4))
    st.caption("Jika error data latih jauh lebih kecil daripada data uji, model cenderung overfitting. "
               "Coba kecilkan max_depth atau naikkan min_samples_leaf.")
    st.download_button("Unduh tabel pengujian (CSV)", tampil.to_csv(index=False).encode(),
                       "pengujian.csv", "text/csv")

with tab3:
    n_hist = st.slider("Riwayat yang ditampilkan (bulan)", 12, len(series), min(36, len(series)))
    hist = series.iloc[-n_hist:]
    fig = go.Figure()
    fig.add_scatter(x=hist.index, y=hist.values, name="Aktual", line=dict(color=TEAL, width=2.5))
    fig.add_scatter(x=fc.index, y=fc["Atas"], line=dict(width=0), showlegend=False, hoverinfo="skip")
    fig.add_scatter(x=fc.index, y=fc["Bawah"], line=dict(width=0), fill="tonexty",
                    fillcolor="rgba(224,122,63,0.18)", name="Rentang 10–90% pohon", hoverinfo="skip")
    sambung = pd.concat([hist.iloc[[-1]].rename("Prediksi"), fc["Prediksi"]])
    fig.add_scatter(x=sambung.index, y=sambung.values, name="Forecast", mode="lines+markers",
                    line=dict(color=ORANGE, width=2.5, dash="dot"))
    fig.update_layout(**LAYOUT)
    st.plotly_chart(fig)
    out = fc.copy()
    out.insert(0, "Bulan", [nama_bulan(d) for d in out.index])
    out = out.rename(columns={"Prediksi": "Prediksi (Rp/kg)", "Bawah": "Batas bawah", "Atas": "Batas atas"})
    st.dataframe(out.round(2), hide_index=True)
    st.caption("Forecast bersifat rekursif: prediksi bulan ini menjadi lag bulan berikutnya, sehingga "
               "ketidakpastian membesar untuk bulan yang jauh. Rentang diambil dari sebaran prediksi antar pohon, "
               "bukan interval kepercayaan statistik.")
    buf = io.BytesIO()
    out.to_excel(buf, index=False)
    d1, d2, _ = st.columns([1, 1, 3])
    d1.download_button("Unduh CSV", out.to_csv(index=False).encode(), "forecast.csv", "text/csv")
    d2.download_button("Unduh Excel", buf.getvalue(), "forecast.xlsx",
                       "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

with tab4:
    st.markdown("**Tambah data baru**")
    st.caption(f"Data terakhir saat ini: {nama_bulan(series.index[-1])}. Tambahkan harga bulan berikutnya "
               "(atau timpa bulan yang sudah ada) lalu model otomatis dilatih ulang.")
    berikut = series.index[-1] + pd.offsets.MonthBegin(1)
    with st.form("tambah", clear_on_submit=False):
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
        st.write(f"Data tambahan aktif: {len(extra)} bulan")
        st.dataframe(pd.DataFrame({"Bulan": [nama_bulan(pd.Timestamp(k)) for k in sorted(extra)],
                                   "Harga": [extra[k] for k in sorted(extra)]}), hide_index=True)
        if st.button("Hapus semua data tambahan"):
            extra_all[kunci_extra] = {}
            st.rerun()
    st.divider()
    ringkas = series.describe().round(2)
    st.markdown(f"**Data yang dipakai model** ({len(series)} bulan)")
    ca, cb = st.columns([2, 1])
    ca.dataframe(series.rename("Harga").to_frame().assign(Bulan=[nama_bulan(d) for d in series.index])
                 [["Bulan", "Harga"]].iloc[::-1], hide_index=True, height=320)
    cb.dataframe(ringkas.rename("Nilai"), height=320)
    st.download_button("Unduh data lengkap (CSV)", series.rename("Harga").to_csv().encode(),
                       "data_lengkap.csv", "text/csv")

with tab5:
    ca, cb = st.columns(2)
    with ca:
        st.markdown("**Parameter yang dipakai**")
        st.dataframe(pd.DataFrame({"Nilai": {k: str(v) for k, v in params.items()}}))
    with cb:
        st.markdown("**Kepentingan fitur**")
        imp = hasil["importance"]
        fig = go.Figure(go.Bar(x=imp.values, y=imp.index, orientation="h", marker_color=TEAL))
        fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), height=260, plot_bgcolor="white",
                          xaxis=dict(gridcolor="#eef0f2"))
        st.plotly_chart(fig)
    if "tuned" in st.session_state:
        st.markdown("**Hasil pencarian parameter (10 teratas)**")
        st.dataframe(st.session_state["tuned"]["tabel"].head(10).round(3), hide_index=True)
