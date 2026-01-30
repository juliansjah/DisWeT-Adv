# DisWeT — Disaggregated Weather-based Energy Tool

**DisWeT** (Disaggregated/Disentalting Weather-based Energy Tool) adalah perangkat lunak analisis energi tingkat lanjut yang dirancang untuk keperluan **riset ilmiah, audit energi, dan evaluasi kebijakan**. 

Tool ini menjembatani kesenjangan antara data tagihan energi bulanan (low resolution) dan data cuaca jam-an (high resolution) menggunakan algoritma statistik robust.

---

## ✨ Fitur Unggulan & Kelebihan

### 1. 🔬 Scientific-Grade Quality Control (QC)
Tidak sekadar memproses data, DisWeT melakukan audit kualitas data yang ketat:
*   **Completeness Check**: Mendeteksi persentase data hilang.
*   **Physical Validity**: Memastikan variabel cuaca berada dalam rentang fisika yang wajar (misal: suhu bumi).
*   **Temporal Consistency**: Mendeteksi lonjakan tidak wajar (spikes) pada data time-series.
*   **Traceability**: Mencatat setiap tindakan manipulasi data (seperti interpolasi) dalam log sistem untuk transparansi metodologi.

### 2. ⚖️ Mass Balance Calibration
Menjamin akurasi tinggi dengan prinsip konservasi energi:
*   Total energi hasil downscaling (jam-an) dijamin **sama persis** dengan total tagihan bulanan.
*   Error agregasi dijamin **0.00%**.

### 3. 🎲 Uncertainty Quantification (Monte Carlo)
Bukan hanya memberikan satu angka estimasi, DisWeT menghitung ketidakpastian dengan mengintegrasikan berbagai sumber variabilitas:

*   **Occupant Behavior Variance (OBV)**: Memodelkan variabilitas perilaku penghuni yang bersifat stokastik.
*   **Technology Degradation Rate (TDR)**: Memperhitungkan penurunan performa peralatan seiring waktu (default: 0.8%/tahun).
*   **Anthropogenic Heat Feedback (AHF)**: Mengestimasi dampak panas buangan manusia/peralatan terhadap beban pendinginan.
*   **Low-Carbon Correction Factor (LLCF)**: Faktor koreksi untuk emisi karbon rendah.
*   **Monte Carlo Simulation**: Membangkitkan ribuan skenario untuk menghasilkan rentang kepercayaan (confidence intervals 95%).

### 4. 📉 Impact Analysis Engine
Dirancang khusus untuk mengukur dampak intervensi (Pre vs Post):
*   Menghitung **Reduction Ratio** (persentase penghematan).
*   Membandingkan baseline sebelum dan sesudah intervensi dengan normalisasi cuaca.

### 5. 📊 Automated Reporting & Sensitivity Analysis
Platform analisis lengkap yang siap untuk publikasi:
*   **All-in-One PDF Report**: Secara otomatis menggabungkan hasil Quality Control (QC) dan Analisis Dampak menjadi satu laporan profesional.
*   **Sensitivity Analysis & Tornado Chart**: Menguji ketahanan hasil terhadap perubahan parameter dan memvisualisasikan dekomposisi ketidakpastian menggunakan Tornado Chart.

### 6. ⚡ Real-time Edge Ingestion
Dukungan penuh untuk integrasi perangkat keras IoT:
*   **MQTT Protocol**: Standar industri untuk komunikasi perangkat hemat daya.
*   **Automatic Buffering**: Data dari sensor (Smart Meter/Weather Station) ditangkap dan disimpan secara otomatis untuk analisis lanjutan.

---

## 1. Instalasi

### 1.1. Prasyarat
*   Python **>= 3.9**
*   OS: Linux / macOS / Windows
*   Library tambahan untuk fitur Edge: `paho-mqtt`

### 1.2. Instalasi (Mode Developer)
Disarankan menggunakan mode editable agar setiap perubahan kode langsung terdeteksi.

```bash
git clone <repository-url>
cd diswet
pip install -e .
pip install paho-mqtt fpdf2 scipy pandas seaborn matplotlib pytest openpyxl # Instalasi dependensi lengkap
```

---

## 2. Penggunaan (Workflow)

Workflow utama DisWeT terdiri dari:
*   **Langkah 1**: Quality Control Data Cuaca (dan Perbaikan Otomatis)
*   **Langkah 2**: Menjalankan Analisis
*   **Langkah 3**: Verifikasi Kalibrasi
*   **Langkah 4**: Integrasi Edge Device (Real-time Data)

### Langkah 1: Quality Control Data Cuaca
Sebelum menjalankan simulasi, periksa kualitas data cuaca Anda menggunakan tool QC bawaan.

```bash
python3 check_weather.py "Input Data Cuaca 2006_2025.xlsx"
```
*Output: Laporan statistik dan grafik distribusi di folder `qc_output/`.*

**Jika ditemukan anomali (misal nilai -999 atau outlier ekstrem), jalankan perbaikan otomatis:**
```bash
python3 fix_weather_data.py "Input Data Cuaca 2006_2025.xlsx"
```
*Output: File baru `Input Data Cuaca 2006_2025_Fixed.xlsx` yang bersih dan siap dianalisis.*

### Langkah 2: Menjalankan Analisis
Jalankan engine utama. Sistem akan otomatis mendeteksi file `_Fixed.xlsx` jika tersedia.

```bash
python3 run_analysis.py
```
Atau menggunakan CLI:
```bash
python3 -m diswet.cli run \
  --weather data/weather_hourly.csv \
  --energy data/energy_monthly.csv \
  --intervention-date 2020-01-01 \
  --out outputs/result.json
```

### Langkah 3: Verifikasi Kalibrasi
Pastikan hasil downscaling valid secara matematis.

```bash
python3 verify_calibration.py
```

### Langkah 4: Integrasi Edge Device (Real-time Data)
DisWeT mendukung ingest data langsung dari perangkat edge (sensor IoT/Smart Meter) melalui protokol MQTT.

> **Catatan:** Langkah ini bersifat **opsional**. Jika tidak ada perangkat edge yang terhubung, Anda dapat melewati langkah ini.

1.  Jalankan layanan Ingestion:
    ```bash
    python3 run_edge_ingestion.py --broker test.mosquitto.org --topic diswet/sensors
    ```
2.  Kirim data dari perangkat (Format JSON):
    ```json
    {
      "timestamp": "2023-10-27 10:00:00",
      "T2M": 28.5,
      "RH2M": 70,
      "kWh": 1.5,
      "device_id": "sensor-01"
    }
    ```
3.  Data akan tersimpan otomatis di `data/edge_buffer.csv` dan siap dianalisis.

---

## 3. Struktur Output

DisWeT menghasilkan output dalam format JSON yang tervalidasi dan siap untuk analisis lanjutan.

```json
{
  "hourly_energy": {
    "index": ["2020-01-01 00:00:00", "..."] ,
    "kWh_mean": [1.23, 1.25],   // Estimasi energi rata-rata
    "kWh_std": [0.10, 0.11]     // Deviasi standar (ketidakpastian)
  },
  "impact": {
    "reduction_ratio": 0.43,    // Penghematan 43%
    "pre_mean": 921.0,
    "post_mean": 521.2
  }
}
```

---

## 4. Arsitektur & Metodologi

### 4.1. Metodologi Ilmiah (Scientific Rationale)
DisWeT dibangun di atas dua pilar utama fisika dan statistik untuk memastikan hasil yang dapat dipertanggungjawabkan secara akademis.

#### 1. Pendekatan Monte Carlo
Ketidakpastian dalam konsumsi energi gedung didominasi oleh perilaku penghuni yang bersifat stokastik (acak). Model deterministik tradisional seringkali gagal menangkap dinamika ini, menghasilkan estimasi yang terlalu kaku.

*   **Scientific Rationale**: Perilaku manusia tidak deterministik. Dengan menggunakan simulasi Monte Carlo, DisWeT membangkitkan ribuan skenario operasional yang mungkin terjadi ("what-if scenarios").
*   **Signifikansi**: Pendekatan ini mengubah output dari sekadar "estimasi titik" (point estimate) menjadi **Distribusi Probabilitas** yang lengkap. Ini memungkinkan peneliti untuk menghitung risiko dan confidence interval (misal: 95% CI), standar emas dalam pelaporan ilmiah.

#### 2. Gaussian Noise ($\mathcal{N}(0, \sigma)$)
DisWeT menyuntikkan *Gaussian White Noise* ke dalam profil beban dasar.

*   **Scientific Rationale (Central Limit Theorem)**: Konsumsi energi total gedung adalah agregasi dari ratusan perangkat dan keputusan individu yang saling independen. Menurut Teorema Limit Pusat (CLT), penjumlahan dari banyak variabel acak independen akan konvergen ke distribusi Normal (Gaussian), terlepas dari distribusi asalnya.
*   **Aplikasi**: DisWeT memodelkan fluktuasi acak ini sebagai $\epsilon \sim \mathcal{N}(0, \sigma_{hist})$, di mana $\sigma_{hist}$ dikalibrasi dari variabilitas historis. Hal ini menjamin bahwa variabilitas sintetik yang dihasilkan memiliki karakteristik statistik yang sama dengan fenomena fisik di dunia nyata.

#### 3. Konservasi Energi (Mass Balance Calibration)
*   **Masalah**: Downscaling statistik seringkali menghasilkan bias di mana total energi jam-an tidak sama dengan total tagihan bulanan.
*   **Solusi**: DisWeT menerapkan *Mass Balance Constraint*. Setelah simulasi Monte Carlo, kurva beban dinormalisasi sehingga $\sum E_{hourly} = E_{monthly}$. Ini menjamin error agregasi tepat **0.00%**.

#### 4. Traceability & Quality Control
*   **Physical Range Filter (Scientific Validity)**: Data cuaca sering mengandung error sensor (misal: -999, -9999) atau nilai ekstrem yang tidak mungkin. DisWeT menerapkan filter ketat: setiap nilai di luar rentang fisika wajar (default: -50°C s.d +60°C) dianggap sebagai **Missing Value (NaN)** dan akan diimputasi ulang. Ini menjamin analisis tidak terdistorsi oleh 72+ data anomali (misal < -10°C) yang sering ditemukan pada dataset mentah.
*   **Temporal Consistency**: Lonjakan suhu mendadak (>5°C/jam) ditandai sebagai potensi anomali. Meskipun tidak dihapus secara otomatis (karena bisa jadi front cuaca ekstrem), sistem memberikan peringatan keras agar pengguna memverifikasi data tersebut.
*   Setiap manipulasi data (interpolasi gap, pembuangan outlier) dicatat dalam log. Jika gap data melebihi batas toleransi (misal > 24 jam), sistem memberikan peringatan keras (*Critical Alert*) karena interpolasi linear tidak lagi valid secara meteorologis.

#### 5. Pembersihan Data Komprehensif (Data Cleaning)
DisWeT menerapkan standar pembersihan data yang ketat untuk menjamin integritas analisis:
*   **Deteksi Outlier Statistik**: Selain filter fisik, sistem menggunakan metode **Z-score** (> 3 SD) untuk mendeteksi anomali statistik yang mungkin lolos dari filter fisik namun tidak wajar secara distribusi probabilitas.
*   **Penanganan Data Hilang**:
    *   *Penghapusan*: Baris data dihapus jika anomali sangat kecil (<1%) dan tidak signifikan.
    *   *Imputasi/Interpolasi*: Untuk gap data time-series, digunakan interpolasi linear (untuk gap pendek) atau imputasi berbasis rata-rata bergerak (moving average) untuk menjaga kontinuitas temporal.
*   **Standarisasi Format**: Memastikan konsistensi unit (misal: Celcius, kWh) dan format datetime ISO-8601 di seluruh dataset.

#### 6. Pengujian Signifikansi Statistik (Statistical Significance)
Untuk memastikan bahwa hasil penghematan energi bukan kebetulan semata, DisWeT melakukan uji hipotesis formal:
*   **Hipotesis**: $H_0$: Tidak ada perbedaan signifikan antara mean konsumsi energi Pre dan Post intervensi.
*   **Metode Uji Otomatis**:
    *   Sistem secara otomatis menguji normalitas data (Shapiro-Wilk).
    *   Jika data berdistribusi Normal, digunakan **Independent t-test** (Welch's t-test).
    *   Jika tidak Normal, sistem beralih ke uji non-parametrik **Mann-Whitney U Test**.
*   **Output**: Menghasilkan *p-value* dan *Confidence Interval* (95%). Jika $p < 0.05$, perubahan dinyatakan signifikan secara statistik.

#### 7. Validasi Otomatis & Monitoring
Sistem dilengkapi dengan mekanisme validasi real-time untuk data cuaca:
*   **Anomaly Detection**: Algoritma statistik memonitor aliran data masuk untuk mendeteksi penyimpangan mendadak.
*   **Range Validation**: Validasi batas atas/bawah yang dapat dikonfigurasi.
*   **Logging**: Seluruh insiden kualitas data dicatat dalam log audit untuk keperluan evaluasi berkala.


### 4.2. Visualisasi & Output Ilmiah
DisWeT menghasilkan output visual dan tabular yang siap untuk publikasi ilmiah:
*   **Probabilistic Time-Series**: Grafik konsumsi energi dengan *shaded confidence intervals* yang menunjukkan rentang ketidakpastian model.
*   **Correlation Plots**: Scatter plot dengan garis regresi untuk memvalidasi hubungan fisik antara Suhu Luar (T2M) dan Konsumsi Energi.
*   **Energy Distribution & Seasonality**: Boxplot bulanan dan distribusi konsumsi untuk analisis musiman yang mendalam.
*   **QC PDF Report**: Laporan terpisah yang mendokumentasikan kualitas data input (missing values, spikes, physical limits) sebagai bukti validitas data.
*   **Tornado Chart**: Visualisasi sensitivitas yang memetakan dampak perubahan parameter (suhu, kelembaban) terhadap hasil penghematan energi.
*   **Impact Summary Table**: Tabel kuantitatif yang merinci *Reduction Ratio*, *CO2 Avoided*, dan *Cost Savings* dengan presisi tinggi.

### 4.3. Prinsip Desain
*   **Scientific Traceability**: Setiap langkah data transformation tercatat.
*   **Fail-Fast Validation**: Sistem akan menolak input yang tidak valid (misal: struktur kolom salah, gap data terlalu besar) di awal proses.
*   **Separation of Concerns**: Logika inti (Core) terpisah dari I/O dan CLI.

---

## 5. Protokol Pengujian, Validasi, dan Kalibrasi

DisWeT menerapkan standar ketat untuk menjamin keandalan hasil analisis.

### 5.1. Protokol Pengujian (Testing)
Pengujian perangkat lunak dilakukan untuk memastikan fungsionalitas kode bebas error.
*   **Metoda**: Automated Unit Testing & Integration Testing menggunakan framework `pytest`.
*   **Cara Menjalankan**:
    ```bash
    python3 -m pytest 6_tests
    ```
*   **Standar**: Coverage mencakup seluruh fungsi kritis (Core Engine, I/O, Models).
*   **Kriteria Keberhasilan**: 
    *   100% Tests Passed (Semua unit test harus lulus).
    *   Tidak ada *deprecation warnings* dari library pihak ketiga.
    *   Struktur data output (JSON/CSV) valid sesuai skema.

### 5.2. Protokol Validasi (Validation)
Validasi data dan model dilakukan untuk memastikan hasil analisis masuk akal secara fisik dan statistik.
*   **Dasar Validasi**: Prinsip Fisika Bangunan dan Statistik Inferensial.
*   **Proses**:
    1.  **Validasi Input**: Pengecekan rentang fisik (Physical Range Check) pada data cuaca (misal: suhu -50°C s.d +60°C).
    2.  **Validasi Statistik**: Uji normalitas (Shapiro-Wilk) dan deteksi outlier (Z-score > 3).
    3.  **Uji Signifikansi**: Menggunakan *Independent t-test* atau *Mann-Whitney U Test* untuk memvalidasi signifikansi dampak intervensi (p-value < 0.05).
*   **Dasar Penentuan Validitas**: 
    *   Data cuaca dengan *gap* > 24 jam ditandai sebagai *Critical Risk*.
    *   Hasil dampak dinyatakan valid hanya jika uji statistik menunjukkan signifikansi (p < 0.05).

### 5.3. Protokol Kalibrasi (Calibration)
Kalibrasi dilakukan untuk menjamin konsistensi antara model simulasi dan data tagihan riil.
*   **Metoda**: *Mass Balance Calibration* (Kalibrasi Keseimbangan Massa).
*   **Standar**: Prinsip Konservasi Energi ($\sum E_{hourly} = E_{monthly}$).
*   **Kriteria Hasil**:
    *   **Error Agregasi**: Wajib **0.00%**. Total energi hasil downscaling jam-an harus sama persis dengan total tagihan bulanan.
    *   Setiap penyimpangan > 0.01% dianggap sebagai kegagalan kalibrasi dan akan membatalkan proses analisis.

---

## 6. Troubleshooting & Interpretasi Pesan Error

Berikut adalah penjelasan mengenai pesan error/warning yang mungkin muncul saat menjalankan `run_analysis.py` atau `check_weather.py`:

### 6.1. Critical Data Quality (Gap > 24h)
**Pesan:** `CRITICAL DATA QUALITY: Found gap of 72 consecutive hours. Interpolation over >24h introduces significant uncertainty.`

*   **Penyebab**: Ditemukan data kosong (NaN) atau tidak valid (misal: -999, atau di luar rentang -50°C s.d +60°C) selama lebih dari 24 jam berturut-turut.
*   **Implikasi**: Engine akan tetap berjalan menggunakan interpolasi linear/time-based untuk mengisi kekosongan tersebut. Namun, akurasi hasil pada periode tersebut akan berkurang.
*   **Solusi**: Periksa file Excel input (misal: `Input Data Cuaca 2006_2025.xlsx`) pada tanggal yang ditunjukkan di laporan QC. Cari nilai `-999` atau sel kosong, dan jika memungkinkan, ganti dengan data riil dari sumber lain.

### 6.2. Statistical Outlier Alert
**Pesan:** `Statistical Outlier Alert: Found 523 data points with Z-score > 3.`

*   **Arti**: Ditemukan nilai suhu yang secara statistik "ekstrem" (menyimpang jauh dari rata-rata), namun masih dalam batas fisika yang wajar.
*   **Tindakan**: Tidak perlu tindakan khusus jika data tersebut memang merefleksikan gelombang panas (heatwave) atau kondisi ekstrem nyata. Sistem tetap menggunakan data ini.

### 6.3. Matplotlib Info Messages
**Pesan:** `INFO:matplotlib.category:Using categorical units to plot a list of strings...`

*   **Arti**: Ini adalah pesan informasi (bukan error) dari library visualisasi yang mendeteksi bahwa sumbu X grafik (misal: nama bulan) diperlakukan sebagai kategori.
*   **Tindakan**: Abaikan pesan ini. Grafik tetap akan ter-generate dengan benar. (Note: Pada versi terbaru, log ini telah disembunyikan secara otomatis).

### 6.4. Solusi Otomatis (Auto-Fix Tool)
Jika Anda mengalami masalah **Critical Data Quality** (gap data atau nilai -999), telah disediakan tool otomatis untuk memperbaikinya.

**Cara Menggunakan:**
1.  Jalankan script perbaikan:
    ```bash
    python3 fix_weather_data.py "Input Data Cuaca 2006_2025.xlsx"
    ```
2.  Script akan otomatis:
    *   Mendeteksi nilai error (misal: -999).
    *   Menggantinya dengan interpolasi linear yang valid.
    *   Menyimpan file baru dengan akhiran `_Fixed.xlsx` (misal: `Input Data Cuaca 2006_2025_Fixed.xlsx`).
3.  Gunakan file `_Fixed.xlsx` tersebut untuk analisis selanjutnya.
