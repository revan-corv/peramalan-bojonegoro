"""Aplikasi satu halaman untuk forecast harga beras di Kabupaten Bojonegoro."""
import streamlit as st

st.set_page_config(
    page_title="Forecast Harga Beras Bojonegoro",
    page_icon="🌾",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ----------------------------------------------------------------------------
# Tema (Light & Dark)
# ----------------------------------------------------------------------------
st.session_state.setdefault("tema", "Light")

THEMES = {
    "Light": {
        "bg_gradient": "radial-gradient(circle at 10% 10%, rgba(13, 148, 136, 0.10) 0%, transparent 45%), radial-gradient(circle at 90% 15%, rgba(99, 102, 241, 0.10) 0%, transparent 45%), linear-gradient(180deg, #F1F5F9 0%, #F8FAFC 100%)",
        "sidebar_bg": "rgba(255, 255, 255, 0.82)",
        "card_bg": "rgba(255, 255, 255, 0.72)",
        "card_hover": "rgba(255, 255, 255, 0.90)",
        "input_bg": "#FFFFFF",
        "popover_bg": "#FFFFFF",
        "border": "rgba(226, 232, 240, 0.9)",
        "text": "#0F172A",
        "muted": "#475569",
        "accent": "#0D9488",
        "accent_2": "#6366F1",
        "accent_soft": "rgba(13, 148, 136, 0.12)",
        "orange": "#EA580C",
        "orange_fill": "rgba(234, 88, 12, 0.16)",
        "grey": "#94A3B8",
        "grid": "rgba(148, 163, 184, 0.18)",
        "shadow": "0 8px 32px rgba(15, 23, 42, 0.06)",
    },
    "Dark": {
        "bg_gradient": "radial-gradient(circle at 12% 12%, rgba(45, 212, 191, 0.12) 0%, transparent 42%), radial-gradient(circle at 88% 18%, rgba(129, 140, 248, 0.12) 0%, transparent 42%), linear-gradient(180deg, #070B14 0%, #0B1120 100%)",
        "sidebar_bg": "rgba(15, 23, 42, 0.78)",
        "card_bg": "rgba(22, 32, 50, 0.62)",
        "card_hover": "rgba(30, 41, 59, 0.78)",
        "input_bg": "#1E293B",
        "popover_bg": "#1E293B",
        "border": "rgba(255, 255, 255, 0.09)",
        "text": "#F8FAFC",
        "muted": "#94A3B8",
        "accent": "#2DD4BF",
        "accent_2": "#818CF8",
        "accent_soft": "rgba(45, 212, 191, 0.14)",
        "orange": "#FB923C",
        "orange_fill": "rgba(251, 146, 60, 0.18)",
        "grey": "#64748B",
        "grid": "rgba(148, 163, 184, 0.12)",
        "shadow": "0 8px 32px rgba(0, 0, 0, 0.45)",
    },
}

T = THEMES[st.session_state["tema"]]

st.markdown(
    f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] {{
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
    }}

    .stApp {{
        background: {T['bg_gradient']};
        background-attachment: fixed;
        color: {T['text']};
    }}

    [data-testid="stHeader"] {{
        background-color: transparent;
    }}

    [data-testid="stSidebar"] {{
        background: {T['sidebar_bg']};
        backdrop-filter: blur(16px);
        -webkit-backdrop-filter: blur(16px);
        border-right: 1px solid {T['border']};
    }}

    [data-testid="stSidebar"] * {{
        color: {T['text']};
    }}

    .block-container {{
        padding-top: 1.6rem;
        padding-bottom: 3rem;
        max-width: 1200px;
    }}

    h1, h2, h3, h4, p, span, label, .stMarkdown {{
        color: {T['text']};
    }}
    [data-testid="stCaptionContainer"] p {{
        color: {T['muted']} !important;
    }}

    /* Glass Hero Banner */
    .hero-card {{
        background: {T['card_bg']};
        backdrop-filter: blur(16px);
        -webkit-backdrop-filter: blur(16px);
        border: 1px solid {T['border']};
        border-radius: 20px;
        padding: 1.5rem 1.8rem;
        margin-bottom: 1.2rem;
        box-shadow: {T['shadow']};
        position: relative;
        overflow: hidden;
    }}
    .hero-card::before {{
        content: "";
        position: absolute;
        top: 0; left: 0; right: 0;
        height: 4px;
        background: linear-gradient(90deg, {T['accent']}, {T['accent_2']}, {T['orange']});
    }}
    .hero-badge {{
        display: inline-flex;
        align-items: center;
        gap: 0.4rem;
        padding: 0.28rem 0.8rem;
        border-radius: 999px;
        background: {T['accent_soft']};
        color: {T['accent']};
        font-size: 0.76rem;
        font-weight: 700;
        letter-spacing: 0.02em;
        margin-bottom: 0.6rem;
        border: 1px solid {T['border']};
    }}
    .hero-title {{
        font-size: 2.05rem;
        font-weight: 800;
        letter-spacing: -0.025em;
        margin: 0 0 0.25rem 0;
        background: linear-gradient(135deg, {T['text']} 0%, {T['accent']} 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }}
    .hero-sub {{
        color: {T['muted']};
        font-size: 0.92rem;
        margin: 0;
    }}

    /* Glass KPI Cards */
    .kpi-card {{
        background: {T['card_bg']};
        backdrop-filter: blur(14px);
        -webkit-backdrop-filter: blur(14px);
        border: 1px solid {T['border']};
        border-radius: 16px;
        padding: 1.1rem 1.2rem;
        box-shadow: {T['shadow']};
        transition: transform 0.2s ease, background 0.2s ease, border-color 0.2s ease;
        height: 100%;
    }}
    .kpi-card:hover {{
        transform: translateY(-3px);
        background: {T['card_hover']};
        border-color: {T['accent']};
    }}
    .kpi-label {{
        font-size: 0.78rem;
        font-weight: 600;
        color: {T['muted']};
        text-transform: uppercase;
        letter-spacing: 0.04em;
        margin-bottom: 0.45rem;
    }}
    .kpi-value {{
        font-size: 1.55rem;
        font-weight: 800;
        color: {T['text']};
        letter-spacing: -0.02em;
        margin-bottom: 0.2rem;
    }}
    .kpi-hint {{
        font-size: 0.75rem;
        color: {T['muted']};
    }}

    /* Metric & Border Containers */
    [data-testid="stVerticalBlockBorderWrapper"] {{
        background: {T['card_bg']};
        backdrop-filter: blur(14px);
        -webkit-backdrop-filter: blur(14px);
        border: 1px solid {T['border']} !important;
        border-radius: 16px !important;
        box-shadow: {T['shadow']};
    }}

    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {{
        gap: 0.5rem;
        background: {T['card_bg']};
        backdrop-filter: blur(12px);
        padding: 0.35rem;
        border-radius: 14px;
        border: 1px solid {T['border']};
    }}
    .stTabs [data-baseweb="tab"] {{
        border-radius: 10px;
        padding: 0.5rem 1rem;
        color: {T['muted']};
        font-weight: 600;
        border: none !important;
    }}
    .stTabs [aria-selected="true"] {{
        background: {T['accent_soft']} !important;
        color: {T['accent']} !important;
    }}

    /* Inputs, Dropdowns & Popovers (high specificity to override Emotion/BaseWeb) */
    html body .stApp div[data-baseweb="select"] > div,
    html body .stApp div[data-baseweb="select"] > div > div,
    html body .stApp div[data-baseweb="input"],
    html body .stApp div[data-baseweb="input"] > div,
    html body .stApp div[data-baseweb="base-input"],
    html body .stApp div[data-testid="stNumberInput"] div[data-baseweb="input"] {{
        background-color: {T['input_bg']} !important;
        border-color: {T['border']} !important;
        color: {T['text']} !important;
        border-radius: 10px !important;
    }}
    html body .stApp div[data-baseweb="select"] span,
    html body .stApp div[data-baseweb="select"] div,
    html body .stApp div[data-baseweb="select"] input,
    html body .stApp div[data-baseweb="input"] input,
    html body .stApp div[data-testid="stNumberInput"] input {{
        color: {T['text']} !important;
        -webkit-text-fill-color: {T['text']} !important;
    }}
    html body .stApp div[data-baseweb="select"] svg {{
        fill: {T['text']} !important;
    }}
    html body .stApp div[data-testid="stNumberInput"] button {{
        background-color: {T['input_bg']} !important;
        color: {T['text']} !important;
        border-color: {T['border']} !important;
    }}
    html body div[data-baseweb="popover"],
    html body div[data-baseweb="popover"] > div,
    html body div[data-baseweb="menu"],
    html body ul[role="listbox"] {{
        background-color: {T['popover_bg']} !important;
        border: 1px solid {T['border']} !important;
        border-radius: 10px !important;
    }}
    html body li[role="option"] {{
        background-color: {T['popover_bg']} !important;
        color: {T['text']} !important;
    }}
    html body li[role="option"]:hover,
    html body li[role="option"][aria-selected="true"] {{
        background-color: {T['accent_soft']} !important;
        color: {T['accent']} !important;
    }}

    /* Buttons */
    html body .stApp .stButton > button,
    html body .stApp .stDownloadButton > button,
    html body .stApp div[data-testid="stFormSubmitButton"] > button,
    html body .stApp button[data-testid="baseButton-secondary"] {{
        border-radius: 12px !important;
        border: 1px solid {T['border']} !important;
        background-color: {T['input_bg']} !important;
        background: {T['input_bg']} !important;
        color: {T['text']} !important;
        font-weight: 600 !important;
        transition: all 0.2s ease;
    }}
    .stButton > button:hover, .stDownloadButton > button:hover, [data-testid="stFormSubmitButton"] > button:hover {{
        border-color: {T['accent']} !important;
        color: {T['accent']} !important;
        transform: translateY(-1px);
    }}

    /* Expander */
    [data-testid="stExpander"] {{
        background: {T['card_bg']};
        backdrop-filter: blur(12px);
        border: 1px solid {T['border']} !important;
        border-radius: 14px !important;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)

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
sb.markdown("### 🎨 Tampilan")
tema_pilihan = sb.radio("Tema", ["Light", "Dark"], horizontal=True, key="tema", label_visibility="collapsed")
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
            st.markdown('<div class="hero-badge">🌾 Random Forest · Time Series Forecasting</div>', unsafe_allow_html=True)
            st.title("Forecast Harga Beras Kabupaten Bojonegoro")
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
            st.markdown('<div class="hero-badge">🌾 Random Forest · Time Series Forecasting</div>', unsafe_allow_html=True)
            st.title("Forecast Harga Beras Kabupaten Bojonegoro")
            st.info(f"Data manual baru {len(edit)} baris. Minimal sekitar 20 bulan agar model bisa belajar.")
            st.stop()
        tabel_data = edit.set_index(pd.to_datetime(edit["Tanggal"]))[["Harga"]]
except Exception as e:
    st.markdown('<div class="hero-badge">🌾 Random Forest · Time Series Forecasting</div>', unsafe_allow_html=True)
    st.title("Forecast Harga Beras Kabupaten Bojonegoro")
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
    st.markdown('<div class="hero-badge">🌾 Random Forest · Time Series Forecasting</div>', unsafe_allow_html=True)
    st.title("Forecast Harga Beras Kabupaten Bojonegoro")
    st.error(str(e))
    st.stop()

sb.subheader("Langkah 2 · Atur model")
b1, b2 = sb.columns(2)
b1.button("Akurasi Terbaik", on_click=samakan_colab, use_container_width=True,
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
st.markdown(
    f"""
    <div class="hero-card">
        <div class="hero-badge">🌾 Random Forest · Time Series Forecasting</div>
        <h1 class="hero-title">Forecast Harga Beras Kabupaten Bojonegoro</h1>
        <p class="hero-sub">{target} · data {nama_bulan(series.index[0])} – {nama_bulan(series.index[-1])} ({len(series)} bulan)</p>
    </div>
    """,
    unsafe_allow_html=True,
)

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
    ("Rata-rata meleset (MAE)", rp(mu["MAE"]) + "/kg", "Selisih rata-rata tebakan dan harga sebenarnya"),
    ("Penalti kesalahan besar (RMSE)", rp(mu["RMSE"]) + "/kg", "Kesalahan besar dihitung lebih berat"),
    ("Meleset dalam persen (MAPE)", f"{mu['MAPE']:.2f}%", "< 10% sangat baik · 10–20% baik"),
    ("R² Score", f"{mu['R2']:.3f}", "Makin dekat 1 makin baik"),
]):
    col.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">{lbl}</div>
            <div class="kpi-value">{val}</div>
            <div class="kpi-hint">{bantuan}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

tab1, tab2, tab3, tab4, tab5 = st.tabs(
    ["Tebakan vs sebenarnya", "Detail pengujian", "Ramalan", "Data", "Pengaturan & penjelasan"])

LAYOUT = dict(
    margin=dict(l=10, r=10, t=20, b=10),
    height=400,
    hovermode="x unified",
    legend=dict(orientation="h", y=1.12, font=dict(color=T["text"])),
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor=T["card_bg"],
    font=dict(color=T["text"], family="Plus Jakarta Sans, sans-serif"),
    xaxis=dict(showgrid=False, title=None, tickfont=dict(color=T["muted"])),
    yaxis=dict(gridcolor=T["grid"], title="Harga (Rp/kg)", tickformat=",", tickfont=dict(color=T["muted"])),
)

with tab1:
    tampil_latih = st.checkbox("Tampilkan juga data bahan belajar", value=False)
    fig = go.Figure()
    if tampil_latih:
        s_latih = series.loc[hasil["idx_latih"]]
        fig.add_scatter(x=s_latih.index, y=s_latih.values, name="Bahan belajar", line=dict(color=T["grey"], width=1.5))
    fig.add_scatter(x=tu.index, y=tu["Aktual"], name="Harga sebenarnya", mode="lines+markers",
                    line=dict(color=T["accent"], width=2.5))
    fig.add_scatter(x=tu.index, y=tu["Prediksi"], name="Tebakan model", mode="lines+markers",
                    line=dict(color=T["orange"], width=2.5, dash="dot"))
    fig.update_layout(**LAYOUT)
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Makin berdekatan garis hijau/toska dan oranye, makin bagus modelnya.")

with tab2:
    tampil = tu.copy()
    tampil.insert(0, "Bulan", [nama_bulan(d) for d in tampil.index])
    st.dataframe(tampil.rename(columns={"Error": "Selisih (aktual − tebakan)", "Abs Error": "Selisih mutlak",
                                        "APE (%)": "Selisih (%)"}).round(2), hide_index=True)
    fig = go.Figure(go.Bar(x=tu.index, y=tu["Error"], marker_color=[T["accent"] if e >= 0 else T["orange"] for e in tu["Error"]]))
    fig.update_layout(**{**LAYOUT, "height": 280, "yaxis_title": "Selisih (Rp/kg)", "showlegend": False})
    st.plotly_chart(fig, use_container_width=True)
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
    fig.add_scatter(x=hist.index, y=hist.values, name="Harga sebenarnya", line=dict(color=T["accent"], width=2.5))
    fig.add_scatter(x=fc.index, y=fc["Atas"], line=dict(width=0), showlegend=False, hoverinfo="skip")
    fig.add_scatter(x=fc.index, y=fc["Bawah"], line=dict(width=0), fill="tonexty",
                    fillcolor=T["orange_fill"], name="Kisaran kemungkinan", hoverinfo="skip")
    sambung = pd.concat([hist.iloc[[-1]].rename("Prediksi"), fc["Prediksi"]])
    fig.add_scatter(x=sambung.index, y=sambung.values, name="Ramalan", mode="lines+markers",
                    line=dict(color=T["orange"], width=2.5, dash="dot"))
    fig.update_layout(**LAYOUT)
    st.plotly_chart(fig, use_container_width=True)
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
        fig = go.Figure(go.Bar(x=imp.values, y=imp.index, orientation="h", marker_color=T["accent"]))
        fig.update_layout(
            margin=dict(l=10, r=10, t=10, b=10),
            height=260,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor=T["card_bg"],
            font=dict(color=T["text"], family="Plus Jakarta Sans, sans-serif"),
            xaxis=dict(gridcolor=T["grid"], tickfont=dict(color=T["muted"])),
            yaxis=dict(tickfont=dict(color=T["muted"])),
        )
        st.plotly_chart(fig, use_container_width=True)
    if "tuned" in st.session_state:
        st.markdown("**Hasil pencarian otomatis (10 teratas)**")
        st.dataframe(st.session_state["tuned"]["tabel"].head(10).round(3), hide_index=True)
