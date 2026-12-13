"""Fungsi bersama untuk kedua halaman."""
import re
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GridSearchCV, TimeSeriesSplit

DATA_PATH = Path(__file__).parent / "data_beras_bojonegoro.csv"
BULAN_ID = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
            "Agustus", "September", "Oktober", "November", "Desember"]
BULAN_KODE = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "mei": 5, "may": 5,
              "jun": 6, "jul": 7, "agu": 8, "aug": 8, "sep": 9, "okt": 10,
              "oct": 10, "nov": 11, "des": 12, "dec": 12}
TEAL, ORANGE, GREY = "#1f7a7a", "#e07a3f", "#9aa5b1"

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
        "MSE": float(mse),
        "RMSE": float(np.sqrt(mse)),
        "MAPE": float(np.mean(np.abs(y[nz] - p[nz]) / np.abs(y[nz])) * 100),
        "WAPE": float(np.sum(np.abs(y - p)) / np.sum(np.abs(y)) * 100),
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
# Format & kalimat penjelas (bahasa awam)
# ----------------------------------------------------------------------------
TARGET_COLAB = "Beras Kualitas Bawah I"


def rp(x, desimal=0):
    teks = f"{abs(x):,.{desimal}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return ("-" if x < 0 else "") + "Rp" + teks


def kategori_mape(mape):
    if mape < 10:
        return "sangat baik", "success"
    if mape < 20:
        return "baik", "success"
    if mape < 50:
        return "cukup", "warning"
    return "kurang baik", "error"


# ----------------------------------------------------------------------------
# Hasil Google Colab (persis sama dengan notebook)
# ----------------------------------------------------------------------------
@st.cache_data(show_spinner="Menghitung ulang hasil Colab (hanya sekali)...")
def hasil_colab():
    """Replikasi notebook: lag 1-3, latih 2020-2024, uji 2025, GridSearch, forecast 2026."""
    series = load_builtin()[TARGET_COLAB].astype(float)
    sup, feat = buat_supervised(series, 3, False)
    latih = sup.loc[sup.index < "2025-01-01"]
    uji = sup.loc[(sup.index >= "2025-01-01") & (sup.index <= "2025-12-01")]
    seed = 42

    awal = dict(n_estimators=100, max_depth=None, min_samples_split=2, min_samples_leaf=1,
                max_features=1.0, bootstrap=True, random_state=seed)
    tscv = TimeSeriesSplit(n_splits=4)
    from sklearn.model_selection import cross_val_score
    mae_cv_awal = -cross_val_score(RandomForestRegressor(n_jobs=-1, **awal), latih[feat], latih["y"],
                                   cv=tscv, scoring="neg_mean_absolute_error", n_jobs=1).mean()

    grid = {"n_estimators": [100, 200], "max_depth": [None, 5], "min_samples_split": [2, 4],
            "min_samples_leaf": [1, 2], "max_features": [1.0, "sqrt"]}
    gs = GridSearchCV(RandomForestRegressor(random_state=seed, bootstrap=True, n_jobs=1), grid,
                      scoring="neg_mean_absolute_error", cv=tscv, n_jobs=-1, refit=True)
    gs.fit(latih[feat], latih["y"])
    tabel_gs = pd.DataFrame(gs.cv_results_)
    tabel_gs["MAE CV"] = -tabel_gs["mean_test_score"]
    tabel_gs["Parameter"] = tabel_gs["params"].astype(str)
    tabel_gs = tabel_gs.sort_values("rank_test_score")[["rank_test_score", "Parameter", "MAE CV"]]
    tabel_gs = tabel_gs.rename(columns={"rank_test_score": "Peringkat"})

    model = gs.best_estimator_
    pred = model.predict(uji[feat])
    tabel_uji = pd.DataFrame({"Aktual": uji["y"].values, "Prediksi": pred}, index=uji.index)
    tabel_uji["Error"] = tabel_uji["Aktual"] - tabel_uji["Prediksi"]
    tabel_uji["Abs Error"] = tabel_uji["Error"].abs()
    tabel_uji["APE (%)"] = tabel_uji["Abs Error"] / tabel_uji["Aktual"] * 100

    final = RandomForestRegressor(**gs.best_params_, bootstrap=True, random_state=seed, n_jobs=-1)
    final.fit(sup[feat], sup["y"])
    tgl = pd.date_range("2026-01-01", periods=12, freq="MS")
    fc = prediksi_rekursif(final, series.values, tgl, 3, False, feat)
    hist = list(series.values) + list(fc["Prediksi"])
    n = len(series)
    for k in (1, 2, 3):
        fc[f"Lag {k}"] = [hist[n + i - k] for i in range(12)]

    return {
        "series": series, "n_latih": len(latih), "n_uji": len(uji), "idx_latih": latih.index,
        "tabel_uji": tabel_uji, "metrik": metrik(uji["y"], pred), "forecast": fc,
        "best_params": gs.best_params_, "mae_cv_awal": mae_cv_awal, "mae_cv_terbaik": -gs.best_score_,
        "tabel_gs": tabel_gs, "importance": pd.Series(final.feature_importances_, index=feat).sort_values(),
        "feat": feat,
    }
