"""Pintu masuk aplikasi: mengatur menu dan tampilan dasar dua halaman."""
import streamlit as st

st.set_page_config(page_title="Ramalan Harga Beras Bojonegoro", layout="wide")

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

halaman = st.navigation([
    st.Page("halaman_hasil.py", title="Hasil Penelitian", icon=":material/insights:", default=True),
    st.Page("halaman_coba.py", title="Coba-coba Sendiri", icon=":material/tune:"),
])
halaman.run()
