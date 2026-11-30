# Instrumen Uji Pengguna Dashboard BFord

Hasil diisi pada `docs/rekap_uji_pengguna.xlsx`.

## Persiapan

- Responden: minimal 5 orang per siklus. Usahakan mewakili peran pada Bab I.4 (manajer cabang, kitchen lead,
  staf pengadaan, pemilik/keuangan, manajer kanal online). Mahasiswa boleh memerankan persona setelah membaca
  deskripsi singkatnya.
- Perangkat: laptop dengan browser Chrome/Firefox, dashboard sudah terbuka di halaman Ringkasan dengan filter awal.
- Penguji membawa stopwatch dan lembar catatan. Penguji tidak membantu selama tugas berjalan, kecuali responden
  menyerah (tugas dicatat gagal).
- Durasi per responden sekitar 15 menit.

## Naskah pembuka (dibacakan)

"Terima kasih sudah bersedia. Yang diuji adalah dashboard, bukan Anda. Silakan berpikir dengan suara keras saat
mengerjakan tugas. Tidak ada jawaban salah; kalau bingung, katakan saja apa yang membuat bingung."

## Bagian A. Uji 3 detik (visual hierarchy)

1. Minta responden menutup mata, tampilkan halaman Ringkasan, lalu minta responden membuka mata.
2. Setelah 3 detik, tutup layar.
3. Tanyakan: "Apa hal paling penting di halaman tadi, dan tombol apa yang akan Anda klik pertama?"
4. Jawaban dianggap benar bila responden menyebut kartu pendapatan bersih (kartu hitam) atau tombol
   "Unduh data (CSV)". Isi 1 (benar) atau 0 (salah).

Target: minimal 80% benar.

## Bagian B. Lima tugas

Bacakan satu per satu. Waktu dihitung sejak tugas selesai dibacakan sampai responden menyebut jawaban.

| Kode | Tugas | Kunci jawaban |
|---|---|---|
| T1 | Temukan pendapatan bersih per hari cabang Medan Office pada periode penuh. | Filter cabang = Medan Office, kartu hitam KPI |
| T2 | Sebutkan station dapur penyebab utama keterlambatan saat pesanan online menumpuk. | Pesanan & Dapur, V-04: Fryer (lalu Assembly) |
| T3 | Temukan bahan dengan waste tertinggi dan nilai waste-nya. | Inventaris, V-07: Selada romaine |
| T4 | Sebutkan menu yang bermargin di bawah 25%. | Food Cost & Profit / insight: Truffle Brie Double, Wagyu Smash Royale, Black Angus Gruyere |
| T5 | Buka detail cabang Batam Harbour dan sebutkan zona delivery tersibuk. | Ringkasan → tombol Batam Harbour, atau halaman Delivery (pilih Batam Harbour di peta) |

Catat untuk tiap tugas: Berhasil (1/0), Waktu (detik), Salah (jumlah klik atau langkah keliru), dan catatan
kualitatif (komentar, titik bingung).

Target: tiap tugas berhasil minimal 80%.

## Bagian C. Kuesioner SUS (Brooke, 1996)

Skala 1 = sangat tidak setuju sampai 5 = sangat setuju.

1. Saya rasa saya akan sering memakai dashboard ini.
2. Dashboard ini terasa rumit tanpa perlu.
3. Dashboard ini mudah dipakai.
4. Saya butuh bantuan orang teknis untuk bisa memakai dashboard ini.
5. Fitur-fitur dashboard ini terpadu dengan baik.
6. Terlalu banyak hal yang tidak konsisten di dashboard ini.
7. Kebanyakan orang akan cepat belajar memakai dashboard ini.
8. Dashboard ini canggung dipakai.
9. Saya merasa yakin saat memakai dashboard ini.
10. Saya perlu belajar banyak hal sebelum bisa memakai dashboard ini.

Skor = [(Q1-1)+(5-Q2)+(Q3-1)+(5-Q4)+(Q5-1)+(5-Q6)+(Q7-1)+(5-Q8)+(Q9-1)+(5-Q10)] × 2,5. Rumus sudah ada di
file rekap. Target rata-rata ≥ 68.

## Bagian D. Pertanyaan penutup

1. Bagian mana yang paling membantu?
2. Bagian mana yang paling membingungkan?
3. Apa satu hal yang ingin Anda ubah?
