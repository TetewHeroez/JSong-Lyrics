# Data level JLPT

`jlpt.json` memuat perkiraan level kanji dan posisi kosakata serta pola tata bahasa yang terdeteksi pada tiap baris lirik. Penyelenggara JLPT tidak menerbitkan daftar resmi kanji, kosakata, atau pola tata bahasa per level untuk ujian saat ini. [FAQ resmi JLPT](https://www.jlpt.jp/e/faq/index.html)

Data diadaptasi dari OpenJLPT dan didistribusikan dengan lisensi CC BY-SA 4.0. OpenJLPT menggunakan daftar JLPT Jonathan Waller, JMdict dan KANJIDIC2 dari EDRDG, serta Tatoeba. Mode Kotoba mencocokkan bentuk kamus dan bacaan, termasuk variasi ejaan yang diperiksa di JMdict. Mode Bunpou mencocokkan sebagian pola OpenJLPT berdasarkan batas kata dan peran tata bahasanya. Teks tanpa kecocokan tampil dengan warna biasa. [Revisi OpenJLPT](https://github.com/evanclan/OpenJLPT/tree/0d1d3410bec90bd4098a7c72de820543cb4f707c) · [Atribusi sumber](https://github.com/evanclan/OpenJLPT/blob/0d1d3410bec90bd4098a7c72de820543cb4f707c/NOTICE.md) · [Lisensi CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)

## Memperbarui anotasi

Jalankan dari folder utama proyek setelah menambah atau mengubah lirik. Script menggunakan Janome dan data JSON OpenJLPT dari revisi yang ditautkan di atas. Pembuatan data sudah diuji dengan Python 3.11. [Dokumentasi Janome](https://mocobeta.github.io/janome/en/)

```sh
python -m pip install Janome==0.5.0
python -B scripts/build_jlpt.py
```

Untuk memakai salinan lokal sumber, jalankan `python -B scripts/build_jlpt.py --source-dir <folder>`. Folder sumber berisi varian `n1` sampai `n5` untuk masing-masing `kanji`, `vocab`, dan `grammar`, misalnya `grammar-n5.json`. Browser memuat hasil dari `data/jlpt.json`.
