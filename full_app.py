import os
from flask import Flask, Blueprint, render_template_string, request, redirect, url_for, flash
from pymongo import MongoClient
from bson import ObjectId
import json

# 🔗 1. KONEKSI DATABASE
MONGO_URI = os.getenv("MONGO_URI", "mongodb://127.0.0.1:27017/")
client = MongoClient(MONGO_URI)
db = client["toko_online"]

# 📦 2. KONFIGURASI KOLEKSI (Tambah koleksi baru di sini saja!)
COLLECTIONS = {
    "produk": {
        "label": "Produk",
        "fields": [
            {"name": "id_produk", "label": "ID Produk", "type": "number", "required": True},
            {"name": "nama_produk", "label": "Nama Produk", "type": "text", "required": True},
            {"name": "harga", "label": "Harga", "type": "number", "required": True, "format": "currency"},
            {"name": "stok", "label": "Stok", "type": "number", "required": True}
        ]
    },
    "pelanggan": {
        "label": "Pelanggan",
        "fields": [
            {"name": "id_pelanggan", "label": "ID Pelanggan", "type": "text", "required": True},
            {"name": "nama", "label": "Nama Lengkap", "type": "text", "required": True},
            {"name": "email", "label": "Email", "type": "email", "required": True},
            {"name": "telepon", "label": "No. Telepon", "type": "tel", "required": False}
        ]
    },
    "transaksi": {
        "label": "Transaksi",
        "fields": [
            {"name": "no_invoice", "label": "No. Invoice", "type": "text", "required": True},
            {"name": "id_pelanggan", "label": "ID Pelanggan", "type": "text", "required": True},
            {"name": "total", "label": "Total Belanja", "type": "number", "required": True, "format": "currency"},
            {"name": "status", "label": "Status", "type": "select", "options": ["Pending", "Lunas", "Dikirim", "Selesai"], "required": True}
        ]
    }
}

# 🎨 3. FILTER & RESPONSIVE CSS
def format_idr(value):
    try: return f"{int(value):,.0f}".replace(",", ".")
    except: return str(value)

CSS_STYLE = """
:root { --primary: #2563eb; --danger: #dc2626; --success: #16a34a; --bg: #f8fafc; --card: #ffffff; --text: #1e293b; }
* { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family: system-ui, -apple-system, sans-serif; background: var(--bg); color: var(--text); line-height: 1.5; padding: 1rem; }
.container { max-width: 1100px; margin: 0 auto; }
nav { background: var(--card); padding: 1rem; border-radius: 10px; box-shadow: 0 2px 8px rgba(0,0,0,0.05); margin-bottom: 1.5rem; display: flex; flex-wrap: wrap; gap: 0.5rem; }
nav a { padding: 0.5rem 1rem; text-decoration: none; color: #475569; border-radius: 6px; transition: 0.2s; }
nav a.active, nav a:hover { background: var(--primary); color: #fff; }
.card { background: var(--card); padding: 1.5rem; border-radius: 10px; box-shadow: 0 2px 8px rgba(0,0,0,0.05); margin-bottom: 1.5rem; }
.form-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 1rem; margin-top: 1rem; }
.form-group { display: flex; flex-direction: column; gap: 0.3rem; }
label { font-weight: 500; font-size: 0.9rem; }
input, select { padding: 0.6rem; border: 1px solid #cbd5e1; border-radius: 6px; font-size: 0.95rem; }
input:focus, select:focus { outline: none; border-color: var(--primary); box-shadow: 0 0 0 2px rgba(37,99,235,0.2); }
.btn { padding: 0.6rem 1.2rem; border: none; border-radius: 6px; cursor: pointer; font-weight: 500; transition: 0.2s; }
.btn-primary { background: var(--primary); color: #fff; }
.btn-danger { background: var(--danger); color: #fff; }
.btn-secondary { background: #64748b; color: #fff; text-decoration: none; }
.btn:hover { opacity: 0.9; }
.table-wrap { overflow-x: auto; margin-top: 1rem; }
table { width: 100%; border-collapse: collapse; min-width: 600px; }
th, td { padding: 0.8rem; text-align: left; border-bottom: 1px solid #e2e8f0; }
th { background: #f1f5f9; font-weight: 600; }
.actions { display: flex; gap: 0.5rem; }
.alert { padding: 0.75rem 1rem; border-radius: 6px; margin-bottom: 1rem; }
.alert-success { background: #dcfce7; color: var(--success); }
.alert-error { background: #fee2e2; color: var(--danger); }
@media (max-width: 640px) {
    .form-grid { grid-template-columns: 1fr; }
    nav { flex-direction: column; }
    .actions { flex-direction: column; }
}
"""

# 🧩 4. GENERIC CRUD BLUEPRINT FACTORY
def create_crud_blueprint(coll_key, config):
    bp = Blueprint(coll_key, __name__, url_prefix=f'/{coll_key}')
    coll = db[coll_key]
    fields = config["fields"]

    @bp.route("/", methods=["GET", "POST"])
    def index():
        if request.method == "POST":
            doc = {}
            for f in fields:
                val = request.form.get(f["name"], "").strip()
                if f.get("type") in ("number", "tel"):
                    doc[f["name"]] = int(val) if val else 0
                else:
                    doc[f["name"]] = val

            try:
                coll.insert_one(doc)
                flash("✅ Data berhasil disimpan!", "success")
            except Exception as e:
                flash(f"❌ Gagal menyimpan: {e}", "error")
            return redirect(url_for(f'{coll_key}.index'))

        docs = list(coll.find().sort("_id", -1))
        for d in docs: d["_id_str"] = str(d["_id"])
        return render_template_string(TEMPLATE, config=config, docs=docs, edit_mode=False)

    @bp.route("/edit/<id>", methods=["GET", "POST"])
    def edit(id):
        doc = coll.find_one({"_id": ObjectId(id)})
        if not doc:
            flash("❌ Data tidak ditemukan!", "error")
            return redirect(url_for(f'{coll_key}.index'))

        if request.method == "POST":
            update_data = {}
            for f in fields:
                if f["name"] != "_id":  # Jangan update _id
                    val = request.form.get(f["name"], "").strip()
                    update_data[f["name"]] = int(val) if f.get("type") == "number" and val else val

            try:
                coll.update_one({"_id": ObjectId(id)}, {"$set": update_data})
                flash("✅ Data berhasil diupdate!", "success")
            except Exception as e:
                flash(f"❌ Gagal update: {e}", "error")
            return redirect(url_for(f'{coll_key}.index'))

        docs = list(coll.find().sort("_id", -1))
        for d in docs: d["_id_str"] = str(d["_id"])
        return render_template_string(TEMPLATE, config=config, docs=docs, edit_mode=True, edit_doc=doc)

    @bp.route("/delete/<id>", methods=["POST"])
    def delete(id):
        try:
            res = coll.delete_one({"_id": ObjectId(id)})
            flash("✅ Data berhasil dihapus!" if res.deleted_count else "❌ Data tidak ditemukan!", 
                  "success" if res.deleted_count else "error")
        except Exception as e:
            flash(f"❌ Gagal menghapus: {e}", "error")
        return redirect(url_for(f'{coll_key}.index'))

    return bp

# 🖥️ 5. DYNAMIC RESPONSIVE TEMPLATE
TEMPLATE = f"""
<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Toko Online - {config["label"]}</title>
<style>{CSS_STYLE}</style>
</head>
<body>
<div class="container">
    <nav>
        <a href="/produk" class="{'active' if request.path.startswith('/produk') else ''}">📦 Produk</a>
        <a href="/pelanggan" class="{'active' if request.path.startswith('/pelanggan') else ''}">👥 Pelanggan</a>
        <a href="/transaksi" class="{'active' if request.path.startswith('/transaksi') else ''}">💳 Transaksi</a>
    </nav>

    <h2 style="margin-bottom:1rem;">📋 Manajemen {config["label"]}</h2>
    
    {% with messages = get_flashed_messages(with_categories=true) %}
        {% for category, msg in messages %}
            <div class="alert alert-{category}">{{ msg }}</div>
        {% endfor %}
    {% endwith %}

    <div class="card">
        <form method="POST" action="{{ url_for(f'{config.label|lower}.edit', id=edit_doc._id_str) if edit_mode else url_for(f'{config.label|lower}.index') }}">
            {% if edit_mode %}<h3 style="margin-bottom:0.5rem;">✏️ Edit Data</h3>{% else %}<h3 style="margin-bottom:0.5rem;">➕ Tambah Data</h3>{% endif %}
            <div class="form-grid">
                {% for f in config.fields %}
                <div class="form-group">
                    <label>{{ f.label }}</label>
                    {% if f.type == 'select' %}
                        <select name="{{ f.name }}" {% if f.required %}required{% endif %}>
                            {% for opt in f.options %}
                                <option value="{{ opt }}" {% if edit_mode and edit_doc.get(f.name) == opt %}selected{% endif %}>{{ opt }}</option>
                            {% endfor %}
                        </select>
                    {% else %}
                        <input type="{{ f.type }}" name="{{ f.name }}" value="{{ edit_doc.get(f.name, '') if edit_mode else '' }}" {% if f.required %}required{% endif %}>
                    {% endif %}
                </div>
                {% endfor %}
                <div style="display:flex; gap:0.5rem; align-items:end;">
                    <button type="submit" class="btn btn-primary">💾 {{ 'Update' if edit_mode else 'Simpan' }}</button>
                    {% if edit_mode %}<a href="{{ url_for(f'{config.label|lower}.index') }}" class="btn btn-secondary">❌ Batal</a>{% endif %}
                </div>
            </div>
        </form>
    </div>

    <div class="table-wrap">
        <table>
            <thead>
                <tr>
                    {% for f in config.fields %}<th>{{ f.label }}</th>{% endfor %}
                    <th>Aksi</th>
                </tr>
            </thead>
            <tbody>
                {% for d in docs %}
                <tr>
                    {% for f in config.fields %}
                    <td>
                        {% if f.format == 'currency' %}Rp {{ d.get(f.name, 0) | format_idr }}
                        {% elif f.type == 'select' %}<span class="status-badge">{{ d.get(f.name, '-') }}</span>
                        {% else %}{{ d.get(f.name, '-') }}
                        {% endif %}
                    </td>
                    {% endfor %}
                    <td class="actions">
                        <a href="{{ url_for(f'{config.label|lower}.edit', id=d._id_str) }}" class="btn btn-primary" style="padding:0.4rem 0.8rem;">✏️</a>
                        <form method="POST" action="{{ url_for(f'{config.label|lower}.delete', id=d._id_str) }}" style="display:inline;" onsubmit="return confirm('⚠️ Hapus data ini?');">
                            <button type="submit" class="btn btn-danger" style="padding:0.4rem 0.8rem;">🗑️</button>
                        </form>
                    </td>
                </tr>
                {% endfor %}
                {% if not docs %}
                <tr><td colspan="{{ config.fields|length + 1 }}" style="text-align:center; padding:2rem; color:#64748b;">Belum ada data.</td></tr>
                {% endif %}
            </tbody>
        </table>
    </div>
</div>
</body>
</html>
"""

# 🚀 6. SETUP APP & REGISTER SEMUA CRUD
app = Flask(__name__)
app.secret_key = os.urandom(24)
app.jinja_env.filters['format_idr'] = format_idr

for key, conf in COLLECTIONS.items():
    app.register_blueprint(create_crud_blueprint(key, conf))

@app.route("/")
def home():
    return redirect(url_for("produk.index"))

if __name__ == "__main__":
    print("🚀 Aplikasi berjalan di http://localhost:5000")
    print("📦 Koleksi tersedia:", ", ".join(COLLECTIONS.keys()))
    app.run(debug=True)