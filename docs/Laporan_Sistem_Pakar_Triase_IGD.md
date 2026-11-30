# Laporan Sistem Pakar Triase IGD

**Kelompok 1**
**Aulia Gita Pratiwi - 25/572701/PPA/07197**
**Hamzah Arman Husni - 25/572189/PPA/07186**
**Nabila Hermawan - 25/572261/PPA/07190**
**ST SYAKIRAH - 25/573284/PPA/07217**

**Nama aplikasi** · Perlu ke IGD?  
**Versi yang ditinjau** · `sistem-pakar-triase-igd`, commit `c42879d`

## 1. Deskripsi

**Perlu ke IGD?** adalah prototipe sistem pakar yang merekomendasikan tingkat kegawatan **Emergency Severity Index (ESI) 1–5** berdasarkan informasi pengkajian. ESI 1 adalah tingkat paling gawat dalam skala aplikasi. Sistem menampilkan rekomendasi, alasan, aturan yang terpicu, dan peringatan yang relevan dengan kasus.

**Mode masyarakat umum** memandu pasien atau keluarga dengan pertanyaan bertahap. Keluhan teks bebas dapat dipetakan ke istilah dalam basis pengetahuan melalui pencocokan sinonim lokal atau Claude jika diaktifkan. **Mode perawat** menyediakan formulir untuk usia, jenis kelamin, status kehamilan bila memilih perempuan, temuan, awal keluhan, skala dan lokasi nyeri, riwayat, obat, tanda vital, kesadaran (AVPU), dan perkiraan *resource* atau jenis pemeriksaan dan tindakan yang dibutuhkan.

| Komponen | Lokasi | Isi dan peran |
|---|---|---|
| **TBox** | `kb/triage-ontology.ttl` | 33 kelas, 32 properti relasi, dan 38 properti nilai. Contohnya, `ofPatient` menghubungkan satu kasus triase dengan pasien yang diperiksa. |
| **ABox statis** | `kb/knowledge.ttl`, `kb/evidence.ttl` | Fakta rujukan seperti jenis temuan, pilihan status kehamilan, ambang tanda vital, level ESI, metadata aturan, dan statistik agregat MC-MED. |
| **ABox kasus** | `app/engine.py`, fungsi `case_graph()` | Triple RDF yang dibentuk dari jawaban dalam satu konsultasi. Contohnya, kasus ini memiliki temuan `AbdominalPain` dan pasiennya memiliki status `Preg_Yes`. |
| **Basis aturan** | `kb/rules/*.rq` | 24 aturan yang didaftarkan di `knowledge.ttl`, termasuk `Z01` untuk memilih rekomendasi akhir. |
| **Mesin dan antarmuka** | `app/engine.py`, `app/main.py`, `web/` | Menjalankan inferensi, melayani formulir melalui FastAPI, serta menampilkan hasil, jejak aturan, dan penjelajah graph. |

Sumber aturan yang tercatat meliputi *ESI Version 4 Implementation Handbook* (Gilboy dkk., edisi 2012), Sepsis-3 (Singer dkk., 2016), *shock index* (Allgöwer dan Burri, 1967), dan panduan stroke (Powers dkk., 2019). MC-MED digunakan sebagai sumber statistik agregat. Aplikasi web memakai folder `kb/`. Folder `kb-tanda-vital/` berisi demo mandiri dengan cakupan tanda vital dewasa.

## 2. Workflow dan Cara Kerja

1. **Pengguna mengisi pengkajian.** API memvalidasi usia, rentang nilai masukan, dan pilihan yang dikenali knowledge graph. Pada mode perawat, kebutuhan *resource* dianggap sudah dinilai, termasuk ketika jumlahnya nol. Pada mode masyarakat umum, `C00` dapat memperkirakan *resource* dari keluhan yang dikenali.
2. **Jawaban menjadi fakta RDF.** Node `Patient` menyimpan konteks orangnya, termasuk status kehamilan, riwayat, dan obat. Node `TriageCase` menyimpan fakta satu konsultasi, seperti temuan, tanda vital, dan hasil triase. Panah `ofPatient` menghubungkan kedua node.
3. **Mesin mencocokkan fakta dengan aturan.** Aplikasi dapat menggunakan GraphDB atau RDFLib. Penalaran OWL 2 RL menangani konsekuensi struktur ontologi, misalnya hubungan transitif antarlevel ESI. Keputusan triase dijalankan melalui SPARQL. Bagian `WHERE` memeriksa syarat, dan bagian `INSERT` menambahkan fakta ketika syarat terpenuhi.
4. **Aturan diulang hingga graph kasus stabil.** Proses ini disebut *forward chaining*. Misalnya, `D01` dapat menandai kasus sebagai *danger zone*. `E01` dapat memakai tanda tersebut bersama kandidat dari `C01` untuk mengusulkan ESI 2. `C01` sendiri menghitung bobot *resource* dan mengusulkan ESI 3 untuk bobot minimal dua, ESI 4 untuk bobot satu, atau ESI 5 untuk bobot nol jika kebutuhan sudah dinilai.
5. **Sistem memilih dan menjelaskan hasil.** `Z01` memilih angka ESI terkecil dari kandidat sebagai tingkat paling gawat. Aturan yang terpicu menulis catatan `Inference` berisi kasus, aturan, hasil, dan alasan. Catatan ini bisa ditelusuri melalui **Detail teknis sistem pakar → Jejak aturan**. Claude dapat membantu menyusun narasi dari hasil jika diaktifkan. Mesin aturan menentukan level ESI.

### Contoh hubungan antarnode pada aturan B06

Pada **Kasus 01**, pasien berusia 70 tahun memiliki temuan kepala terbentur (`MinorHeadInjury`) dan melaporkan penggunaan pengencer darah. ABox mengaitkan pengencer darah dengan penanda `Risk_Bleeding`. Ketika `B06` mencocokkan kedua fakta tersebut, aturan menambahkan kandidat ESI 2 sekaligus catatan yang menjelaskan hasilnya.

```mermaid
flowchart TB
    I["Inference<br/>Catatan B06 untuk Kasus 01"]
    R["Rule<br/>B06: cedera kepala dan risiko perdarahan"]
    C["TriageCase<br/>Kasus 01: kepala terbentur dan memakai pengencer darah"]
    E["ESILevel<br/>ESI 2"]
    I -->|"usedRule"| R
    I -->|"aboutCase"| C
    I -->|"concluded"| E
    C -->|"candidateESI"| E
```

Panah `concluded` mencatat **hasil aturan B06**. Panah `candidateESI` mencatat **kandidat untuk Kasus 01**. Saat `Z01` memilih kandidat itu, mesin juga mencatat `recommendedESI`. Nama kelas dan properti didefinisikan dalam TBox, sedangkan hubungan konkret pada diagram ditulis ke graph kasus saat aturan berjalan.

## 3. Hasil

### Hasil skenario uji

Tiga skenario formulir dan satu skenario tindak lanjut `B06` diverifikasi dengan memuat tiga berkas pengetahuan dan menjalankan 24 aturan SPARQL proyek langsung pada RDFLib. Aturan dijalankan sesuai prioritas sampai graph stabil, kemudian `Z01` dijalankan.

| Skenario fiktif | Masukan utama | Kandidat ESI | Rekomendasi aktual | Aturan terpicu |
|---|---|---|---|---|
| Distres napas berat | Laki-laki, 67 tahun, distres napas berat, SpO₂ 88%, tanpa *resource* yang dipilih | 1, 2, 5 | **ESI 1** | `A01`, `A02`, `C01`, `D01`, `E01`, `Z01` |
| Nyeri perut saat hamil | Perempuan, 30 tahun, hamil, nyeri perut bawah skala 5, laboratorium dan pencitraan | 2, 3 | **ESI 2** | `B09`, `C01`, `Z01` |
| Pergelangan kaki terkilir | Perempuan, 28 tahun, tidak hamil, nyeri skala 3, satu jenis *resource* berupa opsi EKG atau rontgen | 4 | **ESI 4** | `C01`, `Z01` |
| Kepala terbentur dan memakai pengencer darah | Usia 70 tahun, `MinorHeadInjury`, pengencer darah, tanpa *resource* yang dipilih | 2, 5 | **ESI 2** | `B06`, `C01`, `Z01` |

Keempat rekomendasi sesuai hasil yang diharapkan. Pada kasus nyeri perut saat hamil, `C01` mengusulkan ESI 3 dari dua *resource* dan `B09` mengusulkan ESI 2 dari kombinasi keluhan dan status kehamilan. `Z01` memilih ESI 2. Kandidat ESI 5 pada skenario distres napas berat dan kepala terbentur muncul dari `C01` karena kebutuhan *resource* ditandai telah dinilai dengan bobot nol.

### Statistik pendukung dari MC-MED

Statistik agregat dalam `kb/evidence.ttl` menunjukkan perbedaan luaran pada kunjungan dewasa dengan ESI tercatat 3–5.

| Kelompok dalam data historis | Kunjungan | Rawat inap | Luaran kritis |
|---|---:|---:|---:|
| Dengan tanda vital di *danger zone* | 17.239 | 29,83% | 1,34% |
| Tanpa tanda vital di *danger zone* | 71.673 | 17,21% | 0,60% |

Luaran kritis dalam proyek berarti masuk ICU dari IGD atau meninggal di rumah sakit. Angka ini menunjukkan hubungan pada data historis. Untuk mengukur akurasi aplikasi, rekomendasi sistem perlu dibandingkan dengan penilaian rujukan untuk kasus yang sama.

### Cakupan verifikasi

Pengujian empat skenario mencakup aturan SPARQL dan fakta RDF. Browser, layanan Claude, paritas GraphDB, serta *closure* OWL 2 RL belum diverifikasi dalam pengujian ini. Percobaan menjalankan `tests/test_rules.py` terhenti saat pengumpulan tes karena `pyshacl` belum terpasang. Lingkungan lokal juga belum memiliki `owlrl`.

## 4. Kesimpulan

**Perlu ke IGD?** menggabungkan ontologi RDF/OWL, fakta dalam knowledge graph, dan aturan SPARQL untuk menghasilkan rekomendasi ESI yang dapat ditelusuri. Catatan `Inference` menghubungkan kasus dengan aturan dan kesimpulannya, sehingga pengguna bisa melihat dari mana kandidat ESI berasal. Empat skenario yang dijalankan langsung menghasilkan ESI 1, 2, 4, dan 2 sesuai harapan.

Hasil tersebut mendukung fungsi aturan pada skenario yang diuji. Proyek masih berstatus prototipe pendidikan dan ketepatan klinisnya belum divalidasi pakar. Statistik pendukung berasal dari populasi dewasa, sedangkan kualitas rekomendasi kasus bergantung pada kelengkapan fakta pengkajian dan cakupan aturan.

