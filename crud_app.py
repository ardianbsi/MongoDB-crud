import os
from flask import Flask, request, redirect, url_for, render_template_string, flash
from pymongo import MongoClient

app = Flask(__name__)
app.secret_key = os.urandom(24)  # Diperlukan untuk flash messages

# 🔗 Koneksi MongoDB
MONGO_URI = os.getenv("MONGO_URI", "mongodb://127.0.0.1:27017/")
try:
    client = MongoClient(MONGO_URI)
    db = client["toko_online"]
    collection = db["produk"]
    client.admin.command('ping')
except Exception as e:
    print(f"❌ Gagal terhubung ke MongoDB: {e}")
    exit(1)

# 📥 Inisialisasi data contoh jika collection kosong
def init_sample_data():
    if collection.count_documents({}) == 0:
        sample_data = [
            {"id_produk": 1, "nama_produk": "Laptop Asus", "harga": 8000000, "stok": 5},
            {"id_produk": 2, "nama_produk": "Mouse Logitech", "harga": 150000, "stok": 20},
            {"id_produk": 3, "nama_produk": "Keyboard Mechanical", "harga": 500000, "stok": 8},
            {"id_produk": 4, "nama_produk": "Monitor Samsung", "harga": 2000000, "stok": 12}
        ]
        collection.insert_many(sample_data)
        print("✅ Data awal berhasil dimasukkan.")

# 🎨 Filter format angka Indonesia
def format_idr(value):
    return f"{int(value):,.0f}".replace(",", ".")
app.jinja_env.filters['format_number'] = format_idr

# 🖥️ Template HTML
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="id">
<head>
    <meta charset="UTF-8">
    <title>Toko Online - Full CRUD</title>
    <style>
        body { font-family: system-ui, sans-serif; max-width: 900px; margin: 2rem auto; padding: 0 1rem; }
        h2, h3 { margin-bottom: 0.5rem; }
        form { background: #f8f9fa; padding: 1rem; border-radius: 8px; margin-bottom: 1.5rem; display: flex; flex-wrap: wrap; gap: 0.5rem; align-items: flex-end; }
        input { padding: 0.5rem; border: 1px solid #ccc; border-radius: 4px; }
        input[type="text"] { width: 250px; }
        input[type="number"] { width: 130px; }
        .btn { padding: 0.5rem 0.9rem; border: none; border-radius: 4px; color: #fff; cursor: pointer; font-size: 0.9rem; }
        .btn-add { background: #0d6efd; }
        .btn-edit { background: #ffc107; color: #000; }
        .btn-delete { background: #dc3545; }
        .btn-cancel { background: #6c757d; text-decoration: none; }
        table { width: 100%; border-collapse: collapse; margin-top: 1rem; }
        th, td { padding: 0.7rem; border-bottom: 1px solid #dee2e6; text-align: left; }
        th { background: #e9ecef; }
        .alert { padding: 0.75rem; border-radius: 4px; margin-bottom: 1rem; }
        .alert-success { background: #d1e7dd; color: #0f5132; }
        .alert-error { background: #f8d7da; color: #842029; }
        .actions { display: flex; gap: 0.3rem; }
    </style>
</head>
<body>
    <h2>📦 Manajemen Produk Toko Online</h2>
    
    {% with messages = get_flashed_messages(with_categories=true) %}
        {% if messages %}
            {% for category, message in messages %}
                <div class="alert alert-{{ category }}">{{ message }}</div>
            {% endfor %}
        {% endif %}
    {% endwith %}

    {% if edit_mode %}
    <form method="POST" action="/edit/{{ edit_product.id_produk }}">
        <h3>✏️ Edit Produk</h3>
        <input type="hidden" name="id_produk" value="{{ edit_product.id_produk }}">
        <input type="text" name="nama_produk" value="{{ edit_product.nama_produk }}" required>
        <input type="number" name="harga" value="{{ edit_product.harga }}" required min="0">
        <input type="number" name="stok" value="{{ edit_product.stok }}" required min="0">
        <button type="submit" class="btn btn-add">💾 Update</button>
        <a href="/" class="btn btn-cancel">❌ Batal</a>
    </form>
    {% else %}
    <form method="POST" action="/">
        <h3>➕ Tambah Produk</h3>
        <input type="number" name="id_produk" placeholder="ID Produk" required min="1">
        <input type="text" name="nama_produk" placeholder="Nama Produk" required>
        <input type="number" name="harga" placeholder="Harga" required min="0">
        <input type="number" name="stok" placeholder="Stok" required min="0">
        <button type="submit" class="btn btn-add">💾 Simpan</button>
    </form>
    {% endif %}

    <table>
        <thead>
            <tr><th>ID</th><th>Nama Produk</th><th>Harga</th><th>Stok</th><th>Aksi</th></tr>
        </thead>
        <tbody>
            {% for p in produk_list %}
            <tr>
                <td>{{ p.id_produk }}</td>
                <td>{{ p.nama_produk }}</td>
                <td>Rp {{ p.harga | format_number }}</td>
                <td>{{ p.stok }}</td>
                <td class="actions">
                    <a href="/edit/{{ p.id_produk }}" class="btn btn-edit">✏️ Edit</a>
                    <form method="POST" action="/delete/{{ p.id_produk }}" style="display:inline;" onsubmit="return confirm('⚠️ Yakin ingin menghapus produk ini?');">
                        <button type="submit" class="btn btn-delete">🗑️ Hapus</button>
                    </form>
                </td>
            </tr>
            {% endfor %}
        </tbody>
    </table>
</body>
</html>
"""

# 🔹 CREATE & READ
@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        try:
            id_produk = int(request.form.get("id_produk"))
            nama = request.form.get("nama_produk", "").strip()
            harga = int(request.form.get("harga"))
            stok = int(request.form.get("stok"))

            if collection.find_one({"id_produk": id_produk}):
                flash("❌ ID Produk sudah ada di database!", "error")
            else:
                collection.insert_one({
                    "id_produk": id_produk, "nama_produk": nama, "harga": harga, "stok": stok
                })
                flash("✅ Produk berhasil ditambahkan!", "success")
        except ValueError:
            flash("⚠️ Format input salah. Pastikan ID, Harga, dan Stok berupa angka.", "error")
        except Exception as e:
            flash(f"⚠️ Gagal menyimpan: {e}", "error")
        return redirect(url_for("index"))

    produk_list = list(collection.find().sort("id_produk", 1))
    return render_template_string(HTML_TEMPLATE, produk_list=produk_list, edit_mode=False)

# 🔹 UPDATE
@app.route("/edit/<int:id>", methods=["GET", "POST"])
def edit(id):
    produk = collection.find_one({"id_produk": id})
    if not produk:
        flash("❌ Produk tidak ditemukan!", "error")
        return redirect(url_for("index"))

    if request.method == "POST":
        try:
            nama = request.form.get("nama_produk", "").strip()
            harga = int(request.form.get("harga"))
            stok = int(request.form.get("stok"))

            collection.update_one(
                {"id_produk": id},
                {"$set": {"nama_produk": nama, "harga": harga, "stok": stok}}
            )
            flash("✅ Produk berhasil diupdate!", "success")
        except ValueError:
            flash("⚠️ Harga dan Stok harus berupa angka.", "error")
        except Exception as e:
            flash(f"⚠️ Gagal update: {e}", "error")
        return redirect(url_for("index"))

    produk_list = list(collection.find().sort("id_produk", 1))
    return render_template_string(HTML_TEMPLATE, produk_list=produk_list, edit_mode=True, edit_product=produk)

# 🔹 DELETE
@app.route("/delete/<int:id>", methods=["POST"])
def delete(id):
    try:
        result = collection.delete_one({"id_produk": id})
        if result.deleted_count > 0:
            flash("✅ Produk berhasil dihapus!", "success")
        else:
            flash("❌ Produk tidak ditemukan!", "error")
    except Exception as e:
        flash(f"⚠️ Gagal menghapus: {e}", "error")
    return redirect(url_for("index"))

if __name__ == "__main__":
    init_sample_data()
    print("🚀 Server berjalan di http://localhost:5000")
    app.run(debug=True)