# Perlu ke IGD? · Sistem Pakar Triase IGD

**Perlu ke IGD?** adalah prototipe sistem pakar yang merekomendasikan tingkat kegawatan **Emergency Severity Index (ESI) 1-5** dari informasi pengkajian. ESI 1 adalah tingkat paling gawat. Pengetahuan disimpan sebagai knowledge graph OWL/RDF, keputusan diambil oleh **24 aturan IF-THEN** dalam SPARQL yang dijalankan dengan *forward chaining*, dan setiap kesimpulan disertai alasan, aturan yang terpicu, serta sumber pustakanya.

Proyek akhir mata kuliah **Sistem Pakar Lanjut**, Magister Kecerdasan Artifisial, FMIPA Universitas Gadjah Mada.

> [!IMPORTANT]
> Aplikasi ini untuk tujuan pendidikan. Hasilnya bukan diagnosis dan belum divalidasi pakar klinis. Dalam keadaan darurat, telepon **119** atau segera ke IGD terdekat.

**Coba aplikasinya:** https://sistempakar-triase-igd.static.hf.space

![Layar hasil](docs/screenshots/laptop-1366-07-hasil.png)

## Tim (Kelompok 1)

| Nama | NIM |
| --- | --- |
| Aulia Gita Pratiwi | 25/572701/PPA/07197 |
| Hamzah Arman Husni | 25/572189/PPA/07186 |
| Nabila Hermawan | 25/572261/PPA/07190 |
| ST Syakirah | 25/573284/PPA/07217 |

Laporan lengkap: [`Laporan_Sistem_Pakar_Triase_IGD.md`](<Laporan_Sistem_Pakar_Triase_IGD.md>). Pegangan presentasi tim: [`Presentasi Sistem Pakar Triase IGD.docx`](<Presentasi Sistem Pakar Triase IGD.docx>).

## Daftar isi

1. [Deskripsi](#deskripsi)
2. [Komponen sistem pakar](#komponen-sistem-pakar)
3. [Cara kerja](#cara-kerja)
4. [Fitur antarmuka](#fitur-antarmuka)
5. [Hasil](#hasil)
6. [Kesimpulan dan batasan](#kesimpulan-dan-batasan)
7. [Dokumen proyek](#dokumen-proyek)
8. [Instalasi](#instalasi)
9. [Demo daring (Hugging Face Spaces)](#demo-daring-hugging-face-spaces)
10. [Pengujian](#pengujian)
11. [Struktur folder](#struktur-folder)
12. [API](#api)
13. [Data dan lisensi](#data-dan-lisensi)

## Deskripsi

Aplikasi melayani dua jenis pengguna dengan satu basis pengetahuan yang sama.

- **Mode pasien atau keluarga** memandu pengguna dengan enam pertanyaan bertahap dan memberi saran tindakan dalam bahasa sehari-hari. Keluhan teks bebas dipetakan ke istilah di basis pengetahuan melalui pencocokan sinonim lokal, atau melalui Claude bila diaktifkan.
- **Mode perawat** menyediakan formulir triase lengkap: usia, jenis kelamin, status kehamilan (bila perempuan), temuan, onset keluhan, skala dan lokasi nyeri, riwayat penyakit, obat, tanda vital, kesadaran (AVPU), dan perkiraan *resource*, yaitu jenis pemeriksaan dan tindakan yang dibutuhkan. Bagian formulir diberi label A, B, C, dan D sesuai empat *decision point* algoritma ESI.

Claude hanya bertugas di tepi sistem: membaca teks bebas, menjelaskan hasil, dan menjawab pertanyaan tentang knowledge graph. **Level ESI selalu diputuskan oleh aturan**, tidak pernah oleh model bahasa.

## Komponen sistem pakar

| Komponen | Lokasi | Isi dan peran |
| --- | --- | --- |
| **TBox** (ontologi) | `kb/triage-ontology.ttl` | 33 kelas, 32 properti relasi, dan 38 properti nilai. Contohnya, `ofPatient` menghubungkan satu kasus triase dengan pasien yang diperiksa. |
| **ABox statis** (pengetahuan) | `kb/knowledge.ttl`, `kb/evidence.ttl` | Fakta rujukan: jenis temuan, pilihan status kehamilan, ambang tanda vital, level ESI, metadata aturan, sinonim keluhan, pertanyaan dialog, dan statistik agregat MC-MED. |
| **ABox kasus** (working memory) | `app/engine.py`, fungsi `case_graph()` | Triple RDF yang dibentuk dari jawaban satu konsultasi. Contohnya, kasus memiliki temuan `AbdominalPain` dan pasiennya memiliki status `Preg_Yes`. |
| **Basis aturan** | `kb/rules/*.rq` | 24 aturan SPARQL yang didaftarkan di `knowledge.ttl`: A01-A03, B01-B12, C00-C02, D01, E01, F01, G01, G02, dan Z01 untuk memilih rekomendasi akhir. |
| **Mesin inferensi** | `app/engine.py` | Forward chaining sampai titik tetap, resolusi konflik Z01, dan closure OWL 2 RL (`owlrl`) yang dihitung sekali saat knowledge base dimuat. |
| **Fasilitas penjelasan** | aturan `.rq`, `summarize()` | Setiap aturan yang terpicu menulis node `ex:Inference` (PROV-O) berisi kasus, aturan, kesimpulan, alasan, dan fakta yang digunakan. |
| **Lapisan bahasa** | `app/nlu.py`, `app/llm.py` | NLU lokal (regex, sinonim SKOS, deteksi negasi) dan Claude untuk ekstraksi fakta, narasi, penjelasan KG-RAG, serta agen SPARQL. |
| **Antarmuka** | `app/main.py`, `web/` | FastAPI melayani formulir, hasil, jejak aturan, penjelajah graph, dan editor SPARQL. |

Sumber aturan meliputi *ESI Version 4 Implementation Handbook* (Gilboy dkk., edisi 2012), Sepsis-3 (Singer dkk., 2016), *shock index* (Allgöwer dan Burri, 1967), dan panduan stroke AHA/ASA (Powers dkk., 2019). MC-MED digunakan sebagai sumber statistik agregat. Aplikasi web menggunakan folder `kb/`, sedangkan folder `kb-tanda-vital/` berisi demo mandiri dengan cakupan tanda vital dewasa.

Penjelasan lengkap: [Representasi Pengetahuan](<01 - Representasi Pengetahuan.md>), [Penalaran dan Penjelasan](<02 - Penalaran dan Penjelasan.md>), dan [Memahami Berkas TTL](<05 - Memahami Berkas TTL.md>).

## Cara kerja

1. **Pengguna mengisi pengkajian.** API memvalidasi usia, rentang nilai masukan, dan pilihan yang dikenali knowledge graph. Pada mode perawat, kebutuhan *resource* dianggap sudah dinilai, termasuk ketika jumlahnya nol. Pada mode pasien atau keluarga, aturan `C00` memperkirakan *resource* dari keluhan yang dikenali.
2. **Jawaban menjadi fakta RDF.** Node `Patient` menyimpan konteks orangnya (status kehamilan, riwayat, obat). Node `TriageCase` menyimpan fakta satu konsultasi (temuan, tanda vital, hasil triase). Properti `ofPatient` menghubungkan keduanya.
3. **Mesin mencocokkan fakta dengan aturan.** Penalaran OWL 2 RL menangani konsekuensi struktur ontologi, misalnya hubungan transitif antarlevel ESI. Keputusan triase dijalankan melalui SPARQL: bagian `WHERE` memeriksa syarat (IF), bagian `INSERT` menambahkan fakta ketika syarat terpenuhi (THEN).
4. **Aturan diulang sampai graph kasus stabil** (*forward chaining*). Contohnya, `D01` menandai kasus sebagai *danger zone*. `E01` memakai tanda tersebut bersama kandidat dari `C01` untuk mengusulkan ESI 2. `C01` menghitung bobot *resource* dan mengusulkan ESI 3 untuk bobot minimal dua, ESI 4 untuk bobot satu, atau ESI 5 untuk bobot nol bila kebutuhan sudah dinilai.
5. **Sistem memilih dan menjelaskan hasil.** `Z01` memilih angka ESI terkecil dari semua kandidat sebagai tingkat paling gawat. Catatan `Inference` dari setiap aturan dapat ditelusuri melalui **Detail teknis sistem pakar → Jejak aturan**. Claude membantu menyusun narasi bila diaktifkan, sedangkan level ESI tetap ditentukan mesin aturan.

### Contoh hubungan antarnode pada aturan B06

Pasien berusia 70 tahun memiliki temuan kepala terbentur (`MinorHeadInjury`) dan melaporkan penggunaan pengencer darah. ABox mengaitkan pengencer darah dengan penanda `Risk_Bleeding`. Ketika `B06` mencocokkan kedua fakta tersebut, aturan menambahkan kandidat ESI 2 sekaligus catatan yang menjelaskan hasilnya.

```mermaid
flowchart TB
    I["Inference<br/>Catatan B06 untuk Kasus 01"]
    R["Rule<br/>B06: cedera kepala dan risiko perdarahan"]
    C["TriageCase<br/>Kasus 01: kepala terbentur dan minum pengencer darah"]
    E["ESILevel<br/>ESI 2"]
    I -->|"usedRule"| R
    I -->|"aboutCase"| C
    I -->|"concluded"| E
    C -->|"candidateESI"| E
```

Panah `concluded` mencatat **hasil aturan B06**, sedangkan `candidateESI` mencatat **kandidat untuk kasus tersebut**. Saat `Z01` memilih kandidat itu, mesin juga mencatat `recommendedESI`. Nama kelas dan properti didefinisikan dalam TBox, sedangkan hubungan konkret pada diagram ditulis ke graph kasus saat aturan berjalan.

## Fitur antarmuka

- **Hasil triase** dengan level ESI, saran tindakan, dasar keputusan (aturan beserta sitasi), dan ringkasan serah terima **SBAR** untuk mode perawat.
- **Penjelasan AI (Claude)**: tombol Detail klinis, Insight, Detail teknis, TBox, dan ABox, ditambah kolom pertanyaan bebas. Pertanyaan bebas dijawab oleh agen yang dapat menjalankan query SPARQL ke knowledge graph; untuk perawat, query yang digunakan ditampilkan.
- **Panel Detail teknis sistem pakar**:
  - *Alur ESI*: status empat decision point A-D dan resolusi konflik.
  - *Jejak aturan*: aturan yang terpicu, alasannya, query SPARQL, dan triple yang ditambahkan.
  - *Siklus inferensi*: putar ulang forward chaining per siklus sampai titik tetap.
  - *Basis pengetahuan*: katalog 24 aturan beserta sumber pustakanya.
  - *Graph*: tiga tampilan, yaitu **Kasus ini** (lajur Aturan, Inferensi, Skala ESI 1-5, Kasus, ABox, TBox), **Knowledge base lengkap** (setiap kelas TBox berisi individu ABox-nya), dan **Kerangka TBox**, ditambah tautan ke WebVOWL. Tersedia contoh kasus untuk setiap level ESI, kotak cari, dan panel info setiap simpul.
  - *Query SPARQL*: agen Claude yang menulis dan memperbaiki query, kamus 13 query siap jalan (`kb/queries/*.rq`), dan editor manual hanya-baca.
- **Tampilan HP**: formulir ringkas dengan daftar yang dapat dibuka-tutup, tab panel satu baris, dan graph kasus yang tersusun dari atas ke bawah.

| Graph kasus (ABox + TBox) | Query SPARQL |
| --- | --- |
| ![Graph kasus](docs/screenshots/graph-kasus.png) | ![Query SPARQL](docs/screenshots/query-sparql.png) |

![Knowledge base lengkap](docs/screenshots/graph-knowledge-base.png)

## Hasil

### Skenario uji

Tiga skenario formulir dan satu skenario tindak lanjut `B06` diverifikasi dengan memuat tiga berkas pengetahuan dan menjalankan 24 aturan SPARQL langsung pada RDFLib. Aturan dijalankan sesuai prioritas sampai graph stabil, kemudian `Z01` dijalankan.

| Skenario fiktif | Masukan utama | Kandidat ESI | Rekomendasi | Aturan terpicu |
| --- | --- | --- | --- | --- |
| Distres napas berat | Laki-laki, 67 tahun, distres napas berat, SpO₂ 88%, tanpa *resource* | 1, 2, 5 | **ESI 1** | `A01`, `A02`, `C01`, `D01`, `E01`, `Z01` |
| Nyeri perut saat hamil | Perempuan, 30 tahun, hamil, nyeri perut bawah skala 5, laboratorium dan pencitraan | 2, 3 | **ESI 2** | `B09`, `C01`, `Z01` |
| Pergelangan kaki terkilir | Perempuan, 28 tahun, tidak hamil, nyeri skala 3, satu *resource* (EKG atau rontgen) | 4 | **ESI 4** | `C01`, `Z01` |
| Kepala terbentur dan minum pengencer darah | Usia 70 tahun, `MinorHeadInjury`, pengencer darah, tanpa *resource* | 2, 5 | **ESI 2** | `B06`, `C01`, `Z01` |

Keempat rekomendasi sesuai harapan. Pada kasus nyeri perut saat hamil, `C01` mengusulkan ESI 3 dari dua *resource* dan `B09` mengusulkan ESI 2 dari kombinasi keluhan dan status kehamilan, lalu `Z01` memilih ESI 2. Kandidat ESI 5 pada skenario distres napas berat dan kepala terbentur berasal dari `C01`, karena kebutuhan *resource* telah dinilai dengan bobot nol.

### Statistik pendukung dari MC-MED

Statistik agregat dalam `kb/evidence.ttl` menunjukkan perbedaan luaran pada kunjungan dewasa dengan ESI tercatat 3-5.

| Kelompok dalam data historis | Kunjungan | Rawat inap | Luaran kritis |
| --- | ---: | ---: | ---: |
| Dengan tanda vital di *danger zone* | 17.239 | 29,83% | 1,34% |
| Tanpa tanda vital di *danger zone* | 71.673 | 17,21% | 0,60% |

Luaran kritis berarti masuk ICU dari IGD atau meninggal di rumah sakit. Angka ini menunjukkan hubungan pada data historis. Untuk mengukur akurasi aplikasi, rekomendasi sistem perlu dibandingkan dengan penilaian rujukan untuk kasus yang sama.

### Cakupan verifikasi

Laporan mencatat bahwa pengujian empat skenario di atas mencakup aturan SPARQL dan fakta RDF, sedangkan browser, layanan Claude, paritas GraphDB, dan closure OWL 2 RL berada di luar cakupan pengujian tersebut. Repository ini menyertakan rangkaian tes otomatis yang mencakup bagian tersebut; lihat [Pengujian](#pengujian).

## Kesimpulan dan batasan

**Perlu ke IGD?** menggabungkan ontologi RDF/OWL, fakta dalam knowledge graph, dan aturan SPARQL untuk menghasilkan rekomendasi ESI yang dapat ditelusuri. Catatan `Inference` menghubungkan kasus dengan aturan dan kesimpulannya, sehingga pengguna dapat melihat asal setiap kandidat ESI. Empat skenario uji menghasilkan ESI 1, 2, 4, dan 2 sesuai harapan.

Batasan yang perlu diketahui:

- Proyek masih berstatus prototipe pendidikan, dan ketepatan klinisnya belum divalidasi pakar. Aturan B06, B08, dan B12 ditandai `skos:editorialNote` untuk validasi klinis.
- Statistik pendukung berasal dari populasi IGD dewasa di Amerika Serikat (MC-MED).
- Kualitas rekomendasi bergantung pada kelengkapan fakta pengkajian dan cakupan aturan.
- SHACL (`kb/shapes.ttl`) adalah spesifikasi formal batasan data; di runtime, batasan yang sama ditegakkan oleh validasi API.
- Langkah lanjutan: uji dengan vignette kasus berlabel pakar (akurasi, Cohen's kappa, tingkat under-triage dan over-triage), menjalankan SHACL sebelum inferensi, dan migrasi ke ESI versi 5.

## Dokumen proyek

| Dokumen | Berkas |
| --- | --- |
| Laporan Kelompok 1 (versi commit `c42879d`) | [`Laporan_Sistem_Pakar_Triase_IGD.md`](<Laporan_Sistem_Pakar_Triase_IGD.md>) |
| Pegangan presentasi tim (naskah demo, bank pertanyaan) | [`Presentasi Sistem Pakar Triase IGD.docx`](<Presentasi Sistem Pakar Triase IGD.docx>) |
| Laporan akhir (PDF/Word) | [`docs/Laporan Akhir - Sistem Pakar Triase IGD.pdf`](<docs/Laporan Akhir - Sistem Pakar Triase IGD.pdf>) · sumber: [`docs/Laporan Akhir.md`](<docs/Laporan Akhir.md>) |
| Presentasi kelas | [`deck/Presentasi Sistem Pakar Triase IGD.pptx`](<deck/Presentasi Sistem Pakar Triase IGD.pptx>) |
| Materi pendukung (PPT) | [`deck/Materi Representasi Pengetahuan dan Penalaran.pptx`](<deck/Materi Representasi Pengetahuan dan Penalaran.pptx>) |
| Dokumen pendukung (PDF/Word) | [`docs/Dokumen Pendukung - Representasi Pengetahuan dan Penalaran.pdf`](<docs/Dokumen Pendukung - Representasi Pengetahuan dan Penalaran.pdf>) |
| Bahan ajar TBox, ABox, dan aturan (PDF) | [`docs/Bahan Ajar - TBox, ABox, dan Aturan Sistem Pakar Triase IGD.pdf`](<docs/Bahan Ajar - TBox, ABox, dan Aturan Sistem Pakar Triase IGD.pdf>) · ringkasan: [`docs/Ringkasan - TBox, ABox, dan Aturan Sistem Pakar Triase IGD.pdf`](<docs/Ringkasan - TBox, ABox, dan Aturan Sistem Pakar Triase IGD.pdf>) |
| Asal pengetahuan (kutipan buku ESI dan data MC-MED) | [`docs/Asal Pengetahuan - Kutipan Buku ESI dan Data MC-MED.pdf`](<docs/Asal Pengetahuan - Kutipan Buku ESI dan Data MC-MED.pdf>) |
| Catatan teknis | [Roadmap](<00 - Roadmap Sistem Pakar Triase IGD.md>) · [Representasi Pengetahuan](<01 - Representasi Pengetahuan.md>) · [Penalaran dan Penjelasan](<02 - Penalaran dan Penjelasan.md>) · [Audit Klinis](<03 - Audit Klinis dan Rencana Perbaikan.md>) · [Data dan Sumber Pengetahuan](<04 - Data dan Sumber Pengetahuan.md>) · [Memahami Berkas TTL](<05 - Memahami Berkas TTL.md>) · [Asal Pengetahuan](<06 - Asal Pengetahuan (Buku dan Data).md>) |

Membangun ulang: `node deck/build_deck.js`, `node deck/build_materi.js` (perlu `npm install` di `deck/`), dan `python tools/md_to_doc.py` (perlu Microsoft Word di Windows).

## Instalasi

### Prasyarat

- Python 3.10 atau lebih baru
- Google Chrome (untuk uji end-to-end Playwright)
- Docker Desktop (opsional, untuk GraphDB; tanpa GraphDB aplikasi menggunakan rdflib in-memory)
- Node.js 18+ (opsional, hanya untuk membangun ulang PPT di `deck/`)

### 1. Siapkan Python

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Di macOS/Linux, aktifkan dengan `source .venv/bin/activate`.

### 2. Jalankan GraphDB (opsional)

```powershell
docker run -d --name graphdb11 -p 7201:7200 ontotext/graphdb:11.5.2
```

Tunggu sekitar 30 detik sampai GraphDB siap di http://127.0.0.1:7201, lalu buat repository `triage-es` dan muat knowledge base:

```powershell
python -m app.graphdb
```

Keluaran yang diharapkan: tiga graph dimuat (`graph/tbox`, `graph/pengetahuan`, `graph/bukti`) beserta jumlah triple eksplisit dan hasil reasoner OWL 2 RL. Bila Docker Desktop bermasalah di Windows, jalankan `tools/perbaiki_docker.ps1`.

### 3. Jalankan aplikasi

```powershell
uvicorn app.main:app --port 8000
```

Buka http://localhost:8000. Tambahkan `?presentasi` untuk langsung membuka panel detail teknis.

### 4. Aktifkan Claude API (opsional)

Salin `.env.example` menjadi `.env` di folder proyek, lalu isi kuncinya:

```text
ANTHROPIC_API_KEY=sk-ant-...
CLAUDE_MODEL=claude-haiku-5-5
```

Aplikasi membaca `.env` saat dijalankan (`app/__init__.py`). Berkas ini tercantum di `.gitignore` sehingga tidak ikut ter-commit. Mulai ulang server setelah mengubahnya. Tanpa kunci, aplikasi berjalan penuh dalam mode lokal: ekstraksi beralih ke NLU lokal dan narasi beralih ke templat.

### Variabel lingkungan

| Variabel | Bawaan | Fungsi |
| --- | --- | --- |
| `KG_BACKEND` | `auto` | `graphdb`, `rdflib`, atau `auto` (GraphDB bila repository aktif) |
| `GRAPHDB_URL` | `http://127.0.0.1:7201` | Alamat GraphDB |
| `GRAPHDB_REPO` | `triage-es` | Nama repository |
| `ANTHROPIC_API_KEY` | | Kunci Claude API |
| `CLAUDE_MODEL` | `claude-haiku-5-5` | Model Claude |
| `LLM_ENABLED` | `1` | `0` untuk mematikan Claude API |
| `LLM_DAILY_BUDGET_USD` | `10` | Batas biaya Claude per hari (UTC), dihitung dari jumlah token |
| `AI_REQUESTS_PER_IP` | `30` | Batas permintaan AI per alamat IP setiap 10 menit |

## Demo daring (Hugging Face Spaces)

| Alamat | Keterangan |
| --- | --- |
| https://sistempakar-triase-igd.static.hf.space | Alamat ringkas (Space `SistemPakar/triase-igd`), menampilkan aplikasi beserta dokumen proyek |
| https://hamzaharman-sistem-pakar-triase-igd.hf.space | Aplikasi langsung (Space `Hamzaharman/sistem-pakar-triase-igd`) |

- Backend di Space menggunakan rdflib tanpa GraphDB; hasil penalarannya identik dengan GraphDB.
- Space menggunakan SDK Gradio di ZeroGPU: aplikasi FastAPI dipasang ke `gr.Server` (`space/space_app.py`). GPU tidak digunakan.
- Membangun ulang dan mengunggah: `python tools/build_space.py`, lalu `hf upload Hamzaharman/sistem-pakar-triase-igd build/hf-space . --repo-type space`.
- Kunci Claude API dipasang sebagai secret `ANTHROPIC_API_KEY` di pengaturan Space.
- **Batas biaya:** `LLM_DAILY_BUDGET_USD` menghentikan AI setelah biaya harian tercapai, dan `AI_REQUESTS_PER_IP` membatasi permintaan per pengunjung. Setelah kuota habis, pengunjung dapat memasukkan kunci API sendiri; kunci itu tidak disimpan di server. Sebagai pengaman kedua, pasang batas bulanan workspace di Konsol Anthropic.

## Pengujian

```powershell
python -m pytest -q
```

Total 85 tes:

| Berkas | Jumlah | Cakupan |
| --- | ---: | --- |
| `tests/test_rules.py` | 56 | Kasus emas aturan (termasuk kasus batas ambang), uji SHACL, dan uji paritas GraphDB = rdflib (dilewati bila GraphDB tidak aktif) |
| `tests/test_sparql.py` | 12 | Pengaman SPARQL hanya-baca, kamus query, skala ESI pada graph kasus, dan graph knowledge base |
| `tests/test_dialog.py` | 7 | Dialog percakapan mode perawat |
| `tests/test_llm.py` | 2 | Konteks KG-RAG (TBox, ABox, jejak) dan perilaku saat Claude tidak tersedia |
| `tests/test_e2e.py` | 8 | End-to-end Playwright di Chrome yang terpasang (`pytest.ini` menggunakan `--browser-channel chrome`) |

Tangkapan layar semua tahap di ukuran laptop dan HP (server harus berjalan):

```powershell
python tools/capture.py
```

## Struktur folder

```text
app/            backend FastAPI: engine.py (mesin inferensi), graphview.py (data penjelajah graph),
                sparql.py (SPARQL hanya-baca), graphdb.py, dialog.py, nlu.py, llm.py, main.py
kb/             knowledge base: ontologi, pengetahuan, bukti MC-MED agregat, SHACL, rules/*.rq,
                queries/*.rq (kamus query), graphdb/repo-config.ttl
kb-tanda-vital/ demo mandiri knowledge graph tanda vital dewasa
web/            antarmuka statis (index.html, app.css, app.js)
tests/          pytest: aturan, SPARQL, dialog, LLM, end-to-end Playwright
tools/          capture.py, build_space.py, md_to_doc.py, anotasi_sumber.py, dan skrip pendukung lain
space/          berkas khusus Hugging Face Space aplikasi (space_app.py, README, requirements)
space-pintu/    Space statis berlink ringkas (SistemPakar/triase-igd)
deck/           pembangun PPT (pptxgenjs) dan berkas presentasi
docs/           laporan, bahan ajar, dokumen pendukung, tangkapan layar
.claude/        agent ux-auditor dan skill ui-audit untuk audit tampilan
```

## API

| Metode | Path | Fungsi |
| --- | --- | --- |
| POST | `/api/assess` | Fakta terstruktur (usia, temuan, nyeri, tanda vital, riwayat) → level ESI, saran, jejak penalaran |
| POST | `/api/parse` | Keluhan teks bebas → ID temuan di knowledge graph |
| POST | `/api/explain` | Penjelasan Claude (KG-RAG): `aspect` = `klinis`, `insight`, `teknis`, `tbox`, `abox`, atau `question` bebas yang dijawab agen SPARQL. Inferensi dijalankan ulang di server; level ESI tidak dapat diubah AI |
| POST | `/api/sparql` | Menjalankan query SPARQL hanya-baca (SELECT, ASK, CONSTRUCT, DESCRIBE), opsional dengan fakta kasus `ex:KasusIni`. Tidak menggunakan kuota AI |
| POST | `/api/sparql/ask` | Agen Claude untuk pertanyaan ke knowledge graph atau perbaikan query yang gagal |
| GET | `/api/queries` | Kamus query (`kb/queries/*.rq`) |
| POST | `/api/graph/case` | Graph satu kasus: aturan, inferensi, skala ESI, fakta, ABox, dan TBox yang terlibat |
| GET | `/api/graph/kb` | Seluruh knowledge base, individu dikelompokkan per kelas |
| GET | `/api/graph/tbox` | Kerangka TBox (subClassOf dan object property) |
| GET | `/api/graph/node?iri=` | Tetangga satu simpul knowledge base |
| GET | `/api/vocab` | Pilihan jawaban formulir (riwayat, obat, wilayah tubuh, onset, resource) dari knowledge graph |
| POST | `/api/session`, `/api/chat` | Dialog percakapan (mode perawat) |
| GET | `/api/rules` | Katalog aturan beserta sumbernya |
| GET | `/api/findings` | Daftar temuan klinis |
| GET | `/api/health` | Jumlah triple, aturan, backend, status dan anggaran LLM |

## Data dan lisensi

- Statistik di `kb/evidence.ttl` adalah **angka agregat** dari MC-MED 1.0.0 (Kansal dkk., *Scientific Data* 2025). Data tingkat kunjungan berlisensi PhysioNet *credentialed* dan **tidak** disertakan di repository ini; skrip `kb/build_evidence.py` menghitung ulang agregat bila Anda memiliki akses.
- Aturan triase mengacu pada Gilboy N, Tanabe P, Travers D, Rosenau AM. *Emergency Severity Index (ESI): A Triage Tool for Emergency Department Care, Version 4*. AHRQ Publication No. 12-0014, 2011.
