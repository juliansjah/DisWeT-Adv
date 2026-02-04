# DisWeT — Disaggregated Weather-based Energy Tool

**DisWeT** (Disaggregated Weather-based Energy Tool) adalah perangkat lunak analisis energi tingkat lanjut yang dirancang untuk keperluan **riset ilmiah, audit energi, dan evaluasi kebijakan**.

Tool ini menjembatani kesenjangan antara data tagihan energi bulanan (low resolution) dan data cuaca jam-an (high resolution) menggunakan algoritma statistik robust.

---

## ✨ Fitur Unggulan & Kelebihan

### 1. 🔬 Scientific-Grade Quality Control (QC)
Tidak sekadar memproses data, DisWeT melakukan audit kualitas data yang ketat:
*   **Completeness Check**: Mendeteksi persentase data hilang.
*   **Physical Validity**: Memastikan variabel cuaca berada dalam rentang fisika yang wajar (misal: suhu bumi -50°C s.d +60°C).
*   **Temporal Consistency**: Mendeteksi lonjakan tidak wajar (spikes) pada data time-series.
*   **Traceability**: Mencatat setiap tindakan manipulasi data (seperti interpolasi) dalam log sistem untuk transparansi metodologi.

### 2. ⚖️ Mass Balance Calibration
Menjamin akurasi tinggi dengan prinsip konservasi energi:
*   Total energi hasil downscaling (jam-an) dijamin **sama persis** dengan total tagihan bulanan.
*   Error agregasi terverifikasi **0.00%**.

### 3. 🎲 Uncertainty Quantification (Monte Carlo)
Bukan hanya memberikan satu angka estimasi, DisWeT menghitung ketidakpastian dengan mengintegrasikan berbagai sumber variabilitas:
*   **Monte Carlo Simulation**: Membangkitkan ribuan skenario (**10,000 iterasi**) untuk menghasilkan rentang kepercayaan (confidence intervals 95%).
*   **Gaussian Noise**: Memodelkan fluktuasi acak beban dasar sesuai Teorema Limit Pusat.
*   **Robustness**: Mampu menangani kasus *Zero-Variance* secara otomatis tanpa crash.

### 4. 📉 Impact Analysis Engine
Dirancang khusus untuk mengukur dampak intervensi (Pre vs Post):
*   Menghitung **Reduction Ratio** (persentase penghematan).
*   Membandingkan baseline sebelum dan sesudah intervensi dengan normalisasi cuaca (2006-2015 vs 2016-2020).
*   **Statistical Significance**: Melakukan uji hipotesis (Mann-Whitney U / t-test) untuk memastikan validitas hasil.

### 5. 📊 Automated Reporting & Sensitivity Analysis
Platform analisis lengkap yang siap untuk publikasi:
*   **All-in-One PDF Report**: Secara otomatis menggabungkan hasil QC, Analisis Dampak, dan Visualisasi menjadi satu laporan profesional.
*   **Sensitivity Analysis & Tornado Chart**: Menguji ketahanan hasil terhadap perubahan parameter (T2M, RH2M).

### 6. ⚡ Real-time Edge Ingestion
Dukungan penuh untuk integrasi perangkat keras IoT dengan validasi ketat:
*   **MQTT Protocol**: Kompatibel dengan paho-mqtt v1 dan v2.
*   **Robust Validation**: Memvalidasi tipe data dan rentang fisik (-50°C s.d +60°C) secara real-time sebelum ingestion.
*   **Automatic Buffering**: Data dari sensor ditangkap dan disimpan secara otomatis ke dalam format CSV buffer.

---

## 1. Instalasi

### 1.1. Prasyarat
*   Python **>= 3.9** (Direkomendasikan Python 3.12)
*   OS: Linux / macOS / Windows
*   Library Dependencies: Lihat `requirements.txt`

### 1.2. Instalasi (Mode Developer)
Disarankan menggunakan mode editable agar setiap perubahan kode langsung terdeteksi.

```bash
# Clone repository
git clone <repository-url>
cd diswet

# Install dependencies
pip install -r requirements.txt
pip install -e .
```

### 1.3. Verifikasi Instalasi (Testing)
Jalankan test suite untuk memastikan seluruh komponen berfungsi dengan baik:

```bash
python3 -m pytest
```
*Pastikan seluruh test passed (saat ini: 62 passed) dan coverage mencukupi (target >79%).*

---

## 2. Penggunaan (Workflow)

Workflow utama DisWeT terdiri dari 3 langkah utama (+1 opsional):

### Langkah 1: Quality Control & Perbaikan Data Cuaca
Sebelum menjalankan simulasi, periksa dan perbaiki kualitas data cuaca Anda.

```bash
# 1. Periksa kualitas data
python3 check_weather.py "Input Data Cuaca 2006_2025.xlsx"

# 2. Perbaiki anomali (jika ada)
python3 fix_weather_data.py "Input Data Cuaca 2006_2025.xlsx" --out "Input Data Cuaca 2006_2025_Fixed.xlsx"
```
*Output: File baru `Input Data Cuaca 2006_2025_Fixed.xlsx` yang bersih dan siap dianalisis.*

### Langkah 2: Menjalankan Analisis
Jalankan engine utama untuk melakukan simulasi Monte Carlo dan analisis dampak.

```bash
python3 run_analysis.py
```
*Script ini akan otomatis menggunakan file `_Fixed.xlsx` jika tersedia.*
*Visualisasi distribusi energi (Pre vs Post) dan Tornado Chart akan dihasilkan di folder `results_analysis`.*

### Langkah 3: Verifikasi Kalibrasi
Pastikan hasil simulasi konsisten dengan data tagihan asli.

```bash
python3 verify_calibration.py
```
*Target error: 0.00%.*

### Langkah 4: Edge Ingestion (Opsional)
Jika Anda memiliki perangkat sensor IoT, gunakan modul Edge Ingestor untuk menangkap data real-time via MQTT.

**Fitur Validasi Baru:**
Modul ini kini dilengkapi validasi ketat untuk memastikan integritas data sebelum disimpan:
*   **Validasi Tipe Data**: Memastikan input numerik (float) untuk T2M, RH2M, dan kWh.
*   **Validasi Range Fisik**:
    *   Suhu (T2M): -50°C s.d +60°C (Warning jika di luar range, tetap dicatat untuk audit).
    *   Kelembaban (RH2M): 0% s.d 100%.
    *   Energi (kWh): Harus bernilai positif (>= 0).

```bash
# Contoh penggunaan library (dalam script Python terpisah)
from diswet.io.edge import EdgeIngestor
from pathlib import Path

output_file = Path("buffer.csv")
ingestor = EdgeIngestor("localhost", 1883, "sensors/weather", output_file)
# ingestor.start() # Memerlukan loop MQTT
```
*Sistem akan otomatis memvalidasi data yang masuk dan memberikan warning jika ditemukan anomali.*
