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
Bukan hanya memberikan satu angka estimasi, DisWeT menghitung ketidakpastian:
*   Menggunakan simulasi Monte Carlo untuk menghasilkan rentang kepercayaan (confidence intervals).
*   Memberikan nilai Mean dan Standard Deviation (Std) untuk setiap jam.

### 4. 📉 Impact Analysis Engine
Dirancang khusus untuk mengukur dampak intervensi (Pre vs Post):
*   Menghitung **Reduction Ratio** (persentase penghematan).
*   Membandingkan baseline sebelum dan sesudah intervensi dengan normalisasi cuaca.

### 5. 📊 Automated Reporting & Sensitivity Analysis
Platform analisis lengkap yang siap untuk publikasi:
*   **All-in-One PDF Report**: Secara otomatis menggabungkan hasil Quality Control (QC) dan Analisis Dampak menjadi satu laporan profesional.
*   **Sensitivity Analysis**: Menguji ketahanan hasil terhadap perubahan parameter (misal: kenaikan suhu), memberikan wawasan tentang stabilitas model.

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
pip install paho-mqtt  # Untuk fitur Edge/Real-time
```

---

## 2. Penggunaan (Workflow)

### Langkah 1: Quality Control Data Cuaca
Sebelum menjalankan simulasi, periksa kualitas data cuaca Anda menggunakan tool QC bawaan.

```bash
python3 check_weather.py Input_Data_Cuaca.xlsx
```
*Output: Laporan statistik dan grafik distribusi di folder `qc_output/`.*

### Langkah 2: Menjalankan Analisis
Jalankan engine utama untuk melakukan downscaling dan estimasi dampak.

```bash
python3 run_analysis.py
```
Atau menggunakan CLI:
```bash
diswet run \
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
*   **Impact Summary Table**: Tabel kuantitatif yang merinci *Reduction Ratio*, *CO2 Avoided*, dan *Cost Savings* dengan presisi tinggi.

### 4.3. Prinsip Desain
*   **Scientific Traceability**: Setiap langkah data transformation tercatat.
*   **Fail-Fast Validation**: Sistem akan menolak input yang tidak valid (misal: struktur kolom salah, gap data terlalu besar) di awal proses.
*   **Separation of Concerns**: Logika inti (Core) terpisah dari I/O dan CLI.

### 4.3. Alur Proses
1.  **Input**: Energi Bulanan + Cuaca Jam-an.
2.  **Preprocessing**: QC Data, Gap Detection, & Interpolasi.
3.  **Core Engine**:
    *   Matching pola cuaca dengan periode tagihan.
    *   Estimasi profil beban dasar (baseload).
    *   Injeksi variabilitas suhu (Temperature Effect).
    *   Simulasi Monte Carlo (Noise Injection).
4.  **Calibration**: Normalisasi hasil agar jumlah jam-an = total bulanan.
5.  **Impact Calculation**:
    *   Menghitung rasio penghematan.
    *   **Estimasi Dampak Luas**: Konversi ke CO2 Avoided (kg) dan Penghematan Biaya (IDR).
6.  **Output**: Profil beban jam-an probabilistik & Laporan PDF.

---

## 5. Protokol Validasi, Verifikasi, dan Kalibrasi

### 5.1. Pengujian (Testing)
*   **Metode**: Pengujian dilakukan secara otomatis menggunakan framework **pytest**, mencakup:
    *   *Unit Testing*: Menguji fungsi individual (misal: fungsi kalibrasi, fungsi pembacaan file).
    *   *Integration Testing*: Menguji alur kerja penuh dari input hingga output laporan.
*   **Standar**: Mengacu pada prinsip *Test-Driven Development (TDD)* dengan target Code Coverage > 90% (sesuai konfigurasi `pyproject.toml`).
*   **Kriteria Hasil Pengujian**:
    *   Status **PASS** pada seluruh test case.
    *   Tidak ada *Runtime Error*, *Deprecation Warning*, atau *Memory Leak*.
    *   Waktu eksekusi yang wajar (performance check).

### 5.2. Validasi (Validation)
*   **Proses**: Dilakukan validasi berlapis (multi-layer validation):
    1.  *Input Validation*: Memastikan format file dan kolom sesuai skema.
    2.  *Quality Control (QC)*: Memeriksa integritas data meteorologis.
*   **Dasar Penentuan Validitas**:
    *   **Scientific Limits**: Variabel cuaca harus berada dalam batas fisika (Suhu: -50°C s.d +60°C).
    *   **Statistical Significance**: Hasil analisis dampak hanya dianggap valid jika P-value < 0.05 (signifikan).
*   **Kriteria Validitas**:
    *   Data Hilang (Missing Values) < 5% dari total dataset.
    *   Error/Outlier Fisik = 0 (Data outlier wajib dibersihkan/diimputasi).
    *   Konsistensi Temporal terjamin (tidak ada lonjakan/spike > 5°C/jam tanpa peringatan).

### 5.3. Kalibrasi (Calibration)
*   **Metode**: **Mass Balance Calibration** (Konservasi Energi).
*   **Standar**: Hukum Kekekalan Energi. Total energi hasil downscaling (resolusi jam) harus sama persis dengan total energi input (resolusi bulan).
    $$ \sum_{t=1}^{n} E_{hourly}(t) = E_{monthly} $$
*   **Kriteria Hasil Kalibrasi**:
    *   **Zero Error Policy**: Selisih (residu) antara total simulasi dan tagihan asli wajib **0.00%**.
    *   Jika terdeteksi selisih > 1e-6 kWh (floating point tolerance), sistem akan membatalkan proses dan melaporkan kegagalan kalibrasi.

---

## 6. Lisensi & Kontribusi

**Lisensi**:  
**Kontribusi**: Pull request sangat diterima. Pastikan menjalankan `pytest` sebelum submit.

---
*Dikembangkan sebagai pendukung program RIIM-10 BRIN 2026-2028*
