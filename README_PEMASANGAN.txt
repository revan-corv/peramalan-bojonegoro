PANDUAN PEMASANGAN APLIKASI FORECAST HARGA BERAS - SATU HALAMAN

Isi paket:
- app.py: aplikasi utama satu halaman, termasuk pemilihan data, pengaturan model, evaluasi, forecast, dan tab hasil.
- common.py: fungsi pemrosesan data, pelatihan Random Forest, evaluasi, dan pembanding Colab.
- data_beras_bojonegoro.csv: data bawaan.
- requirements.txt: daftar dependensi.
- .streamlit/config.toml: konfigurasi tampilan Streamlit.

CARA MEMASANG DI GITHUB:
1. Unduh dan ekstrak ZIP ini.
2. Buka repository GitHub yang digunakan oleh Streamlit Community Cloud.
3. Ganti file app.py, common.py, data_beras_bojonegoro.csv, dan requirements.txt di folder utama repository dengan file dari paket ini.
4. Unggah juga folder .streamlit beserta config.toml.
5. Pastikan pengaturan aplikasi Streamlit Community Cloud menunjuk ke file utama: app.py (folder utama/root).
6. Commit perubahan ke branch yang dipakai aplikasi, biasanya main.
7. Tunggu Streamlit melakukan deploy ulang. Jika belum berubah, buka Manage app lalu Reboot app.

CATATAN PENTING:
- Aplikasi ini dirancang sebagai satu halaman. Tidak ada navigasi ke halaman Coba-coba Sendiri atau halaman Hasil Penelitian terpisah.
- Jangan menghapus folder bernama streamlit sebelum memeriksa isinya. Yang perlu dipastikan adalah Streamlit menjalankan app.py di root repository.
- Jika repository memiliki folder pages/ atau pemanggilan st.navigation/st.page_link untuk halaman lama, hapus/lepaskan hanya setelah memastikan file tersebut memang khusus untuk navigasi dua halaman lama.
- Di sidebar, tombol “Samakan dengan Colab” dan “Kembalikan awal” tersedia di bagian “Langkah 2 · Atur model”. Parameter Random Forest tetap dapat diubah secara manual.
