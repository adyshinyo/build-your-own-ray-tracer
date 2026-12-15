# Build Your Own Ray Tracer

Ray tracer yang kubangun dari nol dengan Python 3 — tanpa numpy, tanpa
Pillow, tanpa library grafis apa pun. Bahkan file PNG-nya kutulis
sendiri pakai `zlib` bawaan. Terinspirasi dari
[build-your-own-x](https://github.com/codecrafters-io/build-your-own-x):
cara terbaik memahami grafika komputer adalah membangunnya sendiri.

## Cara kerjanya

Untuk tiap piksel, kamera menembakkan satu **sinar** ke dunia:

```
kamera ──sinar──> bola/lantai ──> warna dari cahaya
                      │
                      ├─ bayangan? cek sinar ke lampu, ada penghalang?
                      └─ memantulkan? telusuri sinar pantulnya (rekursi)
sinar lolos ──> langit gradasi biru mega mendung
```

- **Interseksi bola** diselesaikan dengan rumus kuadrat: substitusi
  persamaan sinar `P = O + t·D` ke persamaan bola, diskriminannya
  menentukan kena atau meleset.
- **Diffuse (Lambert)**: permukaan terang sebanding cosinus sudut
  antara normal dan arah lampu.
- **Specular (Blinn-Phong)**: kilau highlight dari vektor tengah
  antara arah lampu dan arah pandang, dipangkatkan `shininess`.
- **Bayangan**: dari titik tabrakan tembak sinar ke lampu; kalau ada
  benda di tengah, titik itu gelap.
- **Refleksi**: sinar pantul ditelusuri rekursif sampai kedalaman 3,
  dicampur sesuai `reflectivity` material.
- **Lantai catur**: bidang `y = -1` dengan corak dua warna biru dari
  paritas `floor(x) + floor(z)`.

## Demo

```
$ python3 examples/demo_render.py 640
Render 640x360 selesai dalam 5.1 detik
Tersimpan: .../render.png
```

Hasilnya: lima bola warna mega mendung (biru tua, tosca, emas, marun,
dan satu bola cermin) di atas lantai catur biru-putih, lengkap dengan
bayangan, highlight, dan pantulan lantai di bola cermin. Argumennya
lebar gambar; makin besar makin lama — ini Python murni, satu sinar
per piksel, tanpa akselerasi.

## Tes

```
$ python3 -m unittest discover -s tests
Ran 10 tests in 0.031s
OK
```

Tesnya memeriksa interseksi bola/lantai, benda terdekat menang,
bayangan menggelapkan, cermin memantulkan bola merah di belakang
kamera, highlight specular, gradasi langit, dan header PNG yang valid.

## Struktur

- `ray_tracer.py` — vektor, sinar, material, bola, lantai, lampu,
  `trace()` rekursif, `render()`, dan penulis PNG.
- `examples/demo_render.py` — render scene bawaan ke `render.png`.
- `tests/test_ray_tracer.py` — 10 tes perilaku.

Lisensi MIT.
