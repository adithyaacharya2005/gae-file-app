"""
Cloud File Storage & Sharing App
Simulates Google App Engine (GAE) + Google Cloud Storage (GCS)
Runs fully on localhost for development/assignment purposes.
"""

from flask import Flask, request, jsonify, render_template, send_from_directory, abort, redirect, url_for
import os
import uuid
import json
import hashlib
import mimetypes
from datetime import datetime
from werkzeug.utils import secure_filename

# ─── App Configuration (mimics app.yaml / GAE env) ───────────────────────────
app = Flask(__name__)
app.config['SECRET_KEY'] = 'gae-local-dev-secret'
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50 MB (like GCS free tier)

# ─── Simulated Cloud Storage Bucket (local folder = GCS bucket) ──────────────
BUCKET_NAME = "my-cloud-storage-bucket"          # Simulated GCS bucket name
BUCKET_PATH = os.path.join(os.path.dirname(__file__), "uploads")  # Local = GCS
METADATA_FILE = os.path.join(BUCKET_PATH, "__metadata.json")      # Simulated Datastore

os.makedirs(BUCKET_PATH, exist_ok=True)

# ─── Simulated Cloud Datastore (JSON file = Firestore/Datastore) ──────────────
def load_metadata():
    """Load file metadata from simulated Datastore."""
    if os.path.exists(METADATA_FILE):
        with open(METADATA_FILE, "r") as f:
            return json.load(f)
    return {}

def save_metadata(data):
    """Persist metadata to simulated Datastore."""
    with open(METADATA_FILE, "w") as f:
        json.dump(data, f, indent=2)

def get_file_hash(filepath):
    """Generate MD5 hash (like GCS object ETag)."""
    h = hashlib.md5()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()

# ─── GAE Routes ───────────────────────────────────────────────────────────────

@app.route("/")
def index():
    """Serve the main app (GAE serves static + dynamic pages)."""
    return render_template("index.html", bucket_name=BUCKET_NAME)


@app.route("/api/files", methods=["GET"])
def list_files():
    """
    List all objects in the GCS bucket.
    Equivalent to: storage.Client().bucket(BUCKET_NAME).list_blobs()
    """
    metadata = load_metadata()
    files = []
    for file_id, info in metadata.items():
        files.append({
            "id": file_id,
            "name": info["name"],
            "size": info["size"],
            "size_human": format_size(info["size"]),
            "type": info["content_type"],
            "uploaded_at": info["uploaded_at"],
            "share_link": info.get("share_link", None),
            "bucket": BUCKET_NAME,
            "gcs_path": f"gs://{BUCKET_NAME}/{info['stored_name']}",
        })
    files.sort(key=lambda x: x["uploaded_at"], reverse=True)
    return jsonify({"files": files, "bucket": BUCKET_NAME, "count": len(files)})


@app.route("/api/upload", methods=["POST"])
def upload_file():
    """
    Upload a file to simulated GCS bucket.
    Equivalent to: bucket.blob(filename).upload_from_file(file_obj)
    """
    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "No file selected"}), 400

    original_name = secure_filename(file.filename)
    file_id = str(uuid.uuid4())  # Unique GCS object ID
    ext = os.path.splitext(original_name)[1]
    stored_name = f"{file_id}{ext}"  # GCS object key

    save_path = os.path.join(BUCKET_PATH, stored_name)
    file.save(save_path)

    size = os.path.getsize(save_path)
    content_type = mimetypes.guess_type(original_name)[0] or "application/octet-stream"
    etag = get_file_hash(save_path)

    metadata = load_metadata()
    metadata[file_id] = {
        "name": original_name,
        "stored_name": stored_name,
        "size": size,
        "content_type": content_type,
        "uploaded_at": datetime.utcnow().isoformat() + "Z",
        "etag": etag,       # Like GCS ETag
        "share_link": None,
    }
    save_metadata(metadata)

    return jsonify({
        "success": True,
        "file_id": file_id,
        "name": original_name,
        "gcs_path": f"gs://{BUCKET_NAME}/{stored_name}",
        "size": format_size(size),
        "etag": etag,
    }), 201


@app.route("/api/download/<file_id>", methods=["GET"])
def download_file(file_id):
    """
    Download a file from simulated GCS.
    Equivalent to: bucket.blob(stored_name).download_to_filename(dest)
    """
    metadata = load_metadata()
    if file_id not in metadata:
        abort(404)
    info = metadata[file_id]
    return send_from_directory(
        BUCKET_PATH,
        info["stored_name"],
        as_attachment=True,
        download_name=info["name"]
    )


@app.route("/api/share/<file_id>", methods=["POST"])
def generate_share_link(file_id):
    """
    Generate a public signed URL (simulated GCS Signed URL).
    Equivalent to: blob.generate_signed_url(expiration=timedelta(hours=1))
    """
    metadata = load_metadata()
    if file_id not in metadata:
        return jsonify({"error": "File not found"}), 404

    # Simulated signed token (GCS uses RSA-signed URLs)
    token = hashlib.sha256(f"{file_id}-{app.config['SECRET_KEY']}".encode()).hexdigest()[:16]
    share_link = f"/share/{file_id}/{token}"

    metadata[file_id]["share_link"] = share_link
    metadata[file_id]["share_token"] = token
    save_metadata(metadata)

    return jsonify({
        "share_url": request.host_url.rstrip("/") + share_link,
        "file_name": metadata[file_id]["name"],
    })


@app.route("/share/<file_id>/<token>")
def shared_file(file_id, token):
    """
    Serve a publicly shared file via signed URL.
    Simulates GCS public object access.
    """
    metadata = load_metadata()
    if file_id not in metadata:
        abort(404)
    info = metadata[file_id]
    expected_token = hashlib.sha256(f"{file_id}-{app.config['SECRET_KEY']}".encode()).hexdigest()[:16]
    if token != expected_token:
        abort(403)
    return send_from_directory(
        BUCKET_PATH,
        info["stored_name"],
        as_attachment=True,
        download_name=info["name"]
    )


@app.route("/api/delete/<file_id>", methods=["DELETE"])
def delete_file(file_id):
    """
    Delete an object from simulated GCS bucket.
    Equivalent to: bucket.blob(stored_name).delete()
    """
    metadata = load_metadata()
    if file_id not in metadata:
        return jsonify({"error": "File not found"}), 404

    info = metadata[file_id]
    stored_path = os.path.join(BUCKET_PATH, info["stored_name"])
    if os.path.exists(stored_path):
        os.remove(stored_path)

    del metadata[file_id]
    save_metadata(metadata)

    return jsonify({"success": True, "deleted": info["name"]})


@app.route("/api/bucket-info")
def bucket_info():
    """
    Return simulated GCS bucket metadata.
    Equivalent to: storage.Client().get_bucket(BUCKET_NAME)
    """
    metadata = load_metadata()
    total_size = sum(info["size"] for info in metadata.values())
    return jsonify({
        "bucket_name": BUCKET_NAME,
        "location": "asia-south1",    # Mumbai region (like real GCS)
        "storage_class": "STANDARD",
        "project": "my-gae-project-local",
        "total_files": len(metadata),
        "total_size": format_size(total_size),
        "versioning": False,
        "status": "ACTIVE",
    })


# ─── Helper ───────────────────────────────────────────────────────────────────

def format_size(size_bytes):
    for unit in ["B", "KB", "MB", "GB"]:
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} TB"


# ─── GAE-style entry point ────────────────────────────────────────────────────
if __name__ == "__main__":
    print(f"""
╔══════════════════════════════════════════════════════╗
║   GAE File Storage App  —  Local Development Server  ║
║   Simulating: Google App Engine + Cloud Storage      ║
║   Bucket: gs://{BUCKET_NAME:<36}║
║   Open: http://localhost:5000                        ║
╚══════════════════════════════════════════════════════╝
    """)
    app.run(host="0.0.0.0", port=5000, debug=True)
