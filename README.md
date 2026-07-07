# ☁️ CloudStore — GAE File Storage & Sharing App

A **Cloud Computing assignment** project that simulates **Google App Engine (GAE)** + **Google Cloud Storage (GCS)** running fully on **localhost**.

## 📁 Project Structure

```
gae-file-app/
├── app.py              ← Flask app (simulates GAE backend)
├── app.yaml            ← GAE deployment config (for reference)
├── requirements.txt    ← Python dependencies
├── templates/
│   └── index.html      ← Frontend UI
└── uploads/            ← Simulated GCS Bucket (auto-created)
    └── __metadata.json ← Simulated Cloud Datastore
```

## 🔧 How to Run (Localhost)

### Step 1 — Install Python dependencies
```bash
pip install -r requirements.txt
```

### Step 2 — Start the server
```bash
python app.py
```

### Step 3 — Open in browser
```
http://localhost:8080
```

---

## 🗺️ Architecture (What Maps to What)

| Local Component | Real Google Cloud Equivalent |
|----------------|------------------------------|
| `app.py` (Flask) | Google App Engine (Python Runtime) |
| `app.yaml` | GAE app.yaml config |
| `uploads/` folder | Google Cloud Storage Bucket |
| `__metadata.json` | Cloud Datastore / Firestore |
| Share token (SHA256) | GCS Signed URL (RSA-signed) |
| `uuid4()` file IDs | GCS Object Keys |
| `werkzeug.utils.secure_filename` | GCS blob validation |

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 📤 Upload | Upload any file (up to 50 MB). Stored with UUID key like GCS |
| ⬇️ Download | Download files from the simulated bucket |
| 🔗 Share | Generate a public signed URL (simulates GCS Signed URL) |
| 🗑️ Delete | Delete objects from the bucket |
| 🪣 Bucket Info | View simulated GCS bucket metadata |
| 📊 File Metadata | Size, MIME type, ETag (MD5 hash), upload timestamp |

---

## 🚀 To Deploy on Real GAE (after assignment)

1. Install Google Cloud SDK
2. Replace local file storage with:
   ```python
   from google.cloud import storage
   client = storage.Client()
   bucket = client.bucket("your-bucket-name")
   blob = bucket.blob(filename)
   blob.upload_from_file(file_obj)
   ```
3. Replace `__metadata.json` with Firestore
4. Run: `gcloud app deploy`

---

## 📌 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Main UI |
| GET | `/api/files` | List all files in bucket |
| POST | `/api/upload` | Upload file to bucket |
| GET | `/api/download/<id>` | Download file |
| POST | `/api/share/<id>` | Generate signed share URL |
| GET | `/share/<id>/<token>` | Access shared file |
| DELETE | `/api/delete/<id>` | Delete file from bucket |
| GET | `/api/bucket-info` | Get bucket metadata |
