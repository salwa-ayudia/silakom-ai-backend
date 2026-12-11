# SILAKOM AI Backend

Backend FastAPI untuk menjalankan model rekomendasi perangkat SILAKOM. Model dimuat otomatis saat service dimulai.

## 1. Letakkan model

Salin file hasil training terbaru dari Google Drive/Colab:

`silakom_equipment_recommender_augmented_v1.joblib`

ke folder:

`backend/models/silakom_equipment_recommender_augmented_v1.joblib`

File model tidak disertakan di paket ini karena harus berasal dari hasil training milik pengguna.

Model harus berupa dictionary Python yang memiliki key `pipeline` dan `mlb`, sesuai cell ekspor pada notebook training Augmented v2.

## 2. Jalankan di Windows (PowerShell)

Buka PowerShell pada folder `backend`, lalu jalankan:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

Jika PowerShell memblokir aktivasi, gunakan Command Prompt:

```cmd
py -m venv .venv
.venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

## 3. Periksa backend

Buka:

- `http://127.0.0.1:8000/health` — status model
- `http://127.0.0.1:8000/docs` — dokumentasi dan pengujian API

Health yang diharapkan:

```json
{
  "status": "ok",
  "model_loaded": true,
  "model_file": "silakom_equipment_recommender_augmented_v1.joblib"
}
```

## 4. Uji endpoint

Gunakan `POST /recommend-equipment` dengan JSON:

```json
{
  "lab": "Lab Pemrograman",
  "className": "XI TKJ 1",
  "subject": "Sistem IoT",
  "studentCount": 25,
  "purpose": "Praktik membuat sistem penyiraman tanaman otomatis menggunakan Arduino dan sensor"
}
```

## 5. Integrasi React Native

Saat backend lokal berjalan, alamat API untuk aplikasi:

- Expo Web pada komputer yang sama: `http://127.0.0.1:8000`
- Android Emulator: `http://10.0.2.2:8000`
- HP fisik: `http://IP-LAN-KOMPUTER:8000` (HP dan komputer harus berada di jaringan yang sama)

Setelah deployment, ganti base URL menjadi URL HTTPS backend yang di-host. Pengguna sekolah tidak perlu menjalankan Python/CMD karena backend akan berjalan di server hosting.

## Catatan penting

1. Jangan mengubah RPC `ajukan_peminjaman` untuk integrasi rekomendasi ini.
2. Backend hanya mengembalikan nama perangkat hasil prediksi. Pencocokan inventaris dan pengecekan ketersediaan/kelayakan perangkat tetap dilakukan terpisah.
3. Model dan label berasal dari dataset sintetis; rekomendasi perlu divalidasi guru/laboran sebelum dijadikan acuan operasional.
4. Versi scikit-learn saat memuat model sebaiknya sama dengan versi saat model dilatih. Jika muncul warning/error kompatibilitas, catat versi di Colab dengan `import sklearn; print(sklearn.__version__)`, lalu samakan versi backend.
5. `ALLOWED_ORIGINS=*` hanya untuk pengembangan lokal. Batasi origin dan gunakan HTTPS saat deployment.
6. Jangan commit file `.joblib` atau secret ke repositori publik.
