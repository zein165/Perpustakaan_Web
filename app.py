from flask import Flask
from database import inisialisasi_database
from modul_buku import buku_bp
from modul_mahasiswa import mahasiswa_bp
from modul_sirkulasi import sirkulasi_bp

app = Flask(__name__)
app.secret_key = 'kunci_rahasia_perpustakaan_kampus'

# Inisialisasi schema database terpusat
inisialisasi_database()

# Registrasi 3 Modul Utama (1 Modul = 1 Anggota Kelompok)
app.register_blueprint(buku_bp)       # Modul 1: Data Buku
app.register_blueprint(mahasiswa_bp)  # Modul 2: Data Mahasiswa
app.register_blueprint(sirkulasi_bp)  # Modul 3: Data Sirkulasi / Peminjaman

# Mapping endpoint global agar seluruh template HTML terhubung ke satu entry point
app.add_url_rule('/', endpoint='beranda', view_func=app.view_functions['buku.beranda'])
app.add_url_rule('/admin', endpoint='admin_dashboard', view_func=app.view_functions['buku.admin_dashboard'])
app.add_url_rule('/tambah', endpoint='tambah_buku', view_func=app.view_functions['buku.tambah_buku'], methods=['GET', 'POST'])
app.add_url_rule('/edit/<int:buku_id>', endpoint='edit_buku', view_func=app.view_functions['buku.edit_buku'], methods=['GET', 'POST'])
app.add_url_rule('/hapus/<int:buku_id>', endpoint='hapus_buku', view_func=app.view_functions['buku.hapus_buku'], methods=['POST'])

app.add_url_rule('/register', endpoint='register', view_func=app.view_functions['mahasiswa.register'], methods=['GET', 'POST'])
app.add_url_rule('/login', endpoint='login', view_func=app.view_functions['mahasiswa.login'], methods=['GET', 'POST'])
app.add_url_rule('/logout', endpoint='logout', view_func=app.view_functions['mahasiswa.logout'])
app.add_url_rule('/mahasiswa', endpoint='daftar_mahasiswa', view_func=app.view_functions['mahasiswa.daftar_mahasiswa'])

app.add_url_rule('/pinjam/<int:buku_id>', endpoint='pinjam_buku', view_func=app.view_functions['sirkulasi.pinjam_buku'], methods=['POST'])
app.add_url_rule('/kembalikan/<int:buku_id>', endpoint='kembalikan_buku', view_func=app.view_functions['sirkulasi.kembalikan_buku'], methods=['POST'])
app.add_url_rule('/riwayat', endpoint='riwayat_peminjaman', view_func=app.view_functions['sirkulasi.riwayat_peminjaman'])

if __name__ == '__main__':
    app.run(debug=True)