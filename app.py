import os
from flask import Flask, request, redirect, url_for, render_template_string
from pymongo import MongoClient

app = Flask(__name__)

# 🔗 Koneksi MongoDB ke database 'toko_online'
MONGO_URI = os.getenv("MONGO_URI", "mongodb://127.0.0.1:27017/")
try:
    client = MongoClient(MONGO_URI)
    db = client["toko_online"]
    collection = db["produk"]
    client.admin.command('ping')  # Test koneksi
except Exception as e:
    print(f"❌ Gagal terhubung ke MongoDB: {e}")
    exit(1)

# 📥 Inisialisasi data contoh jika collection masih kosong
def init_sample_data():
    if collection.count_documents({}) == 0:
        sample_data = [
            {"id_produk": 1, "nama_produk": "Laptop Asus", "harga": 8000000, "stok": 5},
            {"id_produk": 2, "nama_produk": "Mouse Logitech", "harga": 150000, "stok": 20},
            {"id_produk": 3, "nama_produk": "Keyboard Mechanical", "harga": 500000, "stok": 8},
            {"id_produk": 4, "nama_produk": "Monitor Samsung", "harga": 2000000, "stok": 12}
        ]
        collection.insert_many(sample_data)
        print("✅ Data awal produk berhasil dimasukkan.")

# 🎨 Filter Jinja2 untuk format angka Indonesia (Ribuan pakai titik)
def format_idr(value):
    return f"{int(value):,.0f}".replace(",", ".")
app.jinja_env.filters['format_number'] = format_idr

# 🖥️ Template HTML
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="id">
<head>
    <meta charset="UTF-8">
    <title>Toko Online - MongoDB</title>
    <style>
        body { font-family: system-ui, sans-serif; max-width: 850px; margin: 2rem auto; padding: 0 1rem; }
        h2 { margin-bottom: 0.5rem; }
        form { background: #f8f9fa; padding: 1rem; border-radius: 8px; margin-bottom: 1.5rem; display: flex; flex-wrap: wrap; gap: 0.5rem; align-items: flex-end; }
        input { padding: 0.5rem; border: 1px solid #ccc; border-radius: 4px; }
        input[type="number"] { width: 120px; }
        input[type="text"] { width: 250px; }
        button { padding: 0.5rem 1rem; background: #0d6efd; color: #fff; border: none; border-radius: 4px; cursor: pointer; }
        button:hover { background: #0b5ed7; }
        table { width: 100%; border-collapse: collapse; margin-top: 1rem; }
        th, td { padding: 0.7rem; border-bottom: 1px solid #dee2e6; text-align: left; }
        th { background: #e9ecef; }
        .alert { padding: 0.75rem; border-radius: 4px; margin-bottom: 1rem; }
        .error { background: #f8d7da; color: #842029; }
        .success { background: #d1e7dd; color: #0f5132; }
    </style>
</head>
<body>
    <h2>📦 Manajemen Produk Toko Online</h2>
    {% if error %}<div class="alert error">{{ error }}</div>{% endif %}
    {% if success %}<div class="alert success">{{ success }}</div>{% endif %}

    <form method="POST" action="/">
        <input type="number" name="id_produk" placeholder="ID Produk" required min="1">
        <input type="text" name="nama_produk" placeholder="Nama Produk" required>
        <input type="number" name="harga" placeholder="Harga" required min="0">
        <input type="number" name="stok" placeholder="Stok" required min="0">
        <button type="submit">Tambah Produk</button>
    </form>

    <table>
        <thead>
            <tr><th>ID Produk</th><th>Nama Produk</th><th>Harga (Rp)</th><th>Stok</th></tr>
        </thead>
        <tbody>
            {% for p in produk_list %}
            <tr>
                <td>{{ p.id_produk }}</td>
                <td>{{ p.nama_produk }}</td>
                <td>Rp {{ p.harga | format_number }}</td>
                <td>{{ p.stok }}</td>
            </tr>
            {% else %}
            <tr><td colspan="4" style="text-align:center;">Belum ada data produk.</td></tr>
            {% endfor %}
        </tbody>
    </table>
</body>
</html>
"""

@app.route("/", methods=["GET", "POST"])
def index():
    error = None
    success = None

    # 🔹 HANDLE POST (SIMPAN DATA)
    if request.method == "POST":
        try:
            id_produk = int(request.form.get("id_produk"))
            nama_produk = request.form.get("nama_produk", "").strip()
            harga = int(request.form.get("harga"))
            stok = int(request.form.get("stok"))

            if not nama_produk or harga < 0 or stok < 0:
                error = "Data tidak valid. Nama wajib diisi, harga & stok tidak boleh negatif."
            elif collection.find_one({"id_produk": id_produk}):
                error = f"❌ ID Produk {id_produk} sudah ada di database!"
            else:
                collection.insert_one({
                    "id_produk": id_produk,
                    "nama_produk": nama_produk,
                    "harga": harga,
                    "stok": stok
                })
                success = f"✅ Produk '{nama_produk}' berhasil ditambahkan."
        except ValueError:
            error = "⚠️ Format input salah. Pastikan ID, Harga, dan Stok berupa angka bulat."
        except Exception as e:
            error = f"⚠️ Gagal menyimpan data: {e}"

    # 🔹 HANDLE GET (TAMPILKAN DATA)
    try:
        produk_list = list(collection.find().sort("id_produk", 1))
    except Exception as e:
        error = f"⚠️ Gagal mengambil data: {e}"
        produk_list = []

    return render_template_string(HTML_TEMPLATE, produk_list=produk_list, error=error, success=success)

if __name__ == "__main__":
    init_sample_data()  # Masukkan data awal jika collection kosong
    print("🚀 Server berjalan di http://localhost:5000")
    app.run(debug=True)