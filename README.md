# 🎵 JSong Lyrics

Kumpulan lirik lagu-lagu Jepang favorit saya, lengkap dengan **furigana** (cara baca kanji) dan **terjemahan bahasa Indonesia**.

## ✨ Tujuan

Saya membuat proyek ini sebagai media belajar **bahasa Jepang** — terutama **kanji** dan **kotoba** (kosakata) — melalui lagu-lagu Jepang yang saya sukai. Dengan membaca lirik sambil mendengarkan lagunya, belajar jadi lebih menyenangkan dan mudah diingat!

## 🎶 Fitur

- 📖 Lirik asli dalam bahasa Jepang
- 💿 Koleksi **AliA**, **Other**, dan **Naruto OP** dengan pencarian judul dan artis di tiap album
- 🔤 Furigana (cara baca) di setiap kanji — bisa ditampilkan per kata atau sekaligus
- 🎨 Tombol **JLPT** untuk mewarnai kanji, kotoba, atau bunpou menurut perkiraan level N5–N1. [Sumber data dan cara memperbarui anotasi](data/README.md)
- 🇮🇩 Terjemahan bahasa Indonesia di setiap baris
- 🎧 Pemutar Spotify / YouTube terintegrasi
- 📱 Tampilan responsif untuk desktop dan mobile
- 💾 Otomatis menyimpan posisi terakhir (lagu & scroll)
- 🔠 Pengaturan ukuran font

## Katalog lagu

Album **Naruto OP** memuat 9 opening Naruto dan 20 opening Naruto Shippuden dalam urutan tayang. Semua 29 lagu bisa dibaca di JSong dengan furigana, terjemahan Indonesia, dan anotasi JLPT. Katalog mencatat tautan lirik Uta-Net. Pemutar menggunakan Spotify untuk 27 lagu dan video Crunchyroll untuk “R★O★C★K★S” dan “Totsugeki Rock”. [Daftar resmi Naruto](https://naruto-official.com/en/anime/naruto1) · [Daftar resmi Naruto Shippuden](https://naruto-official.com/en/anime/naruto2)

Tambahkan lagu ke `index.json` dengan `albumId` yang terdaftar di `data/albums.json`. Isi `spotifyId` atau `youtubeId` untuk pemutar. Entri bisa memakai `lyricsUrl` untuk membuka lirik di sumbernya. Untuk menampilkan furigana dan terjemahan di JSong, simpan JSON lirik dengan nama `penyanyi-judul.json` di `songs/`, isi `file` dengan path-nya, lalu buat ulang anotasi JLPT. [Format contoh](songs/anly-kara-no-kokoro.json) · [Panduan anotasi JLPT](data/README.md)

Sampul AliA memakai logo dari situs band. Sampul Naruto OP memakai visual utama Naruto 2002. Sampul Other menggabungkan empat sampul lagu dari Spotify. Browser memuat sampul langsung dari URL di `data/albums.json`. [AliA](https://www.alialive.jp/) · [Galeri resmi Naruto](https://naruto-official.com/en/special/anime-gallery) · [Spica](https://open.spotify.com/track/1cek46u96NSWBTwqOTayTO) · [Mela!](https://open.spotify.com/track/6IO5nn84TKArsi3cjpIqaD) · [Hana no Tou](https://open.spotify.com/track/1yt4wO7dKCwsfjch8SN9aU) · [Tada Kimi ni Hare](https://open.spotify.com/track/3wJHCry960drNlAUGrJLmz)

## 🌐 Live Demo

👉 [https://tetewheroez.github.io/JSong-Lyrics/](https://tetewheroez.github.io/JSong-Lyrics/)
