from flask import Flask, render_template, request, redirect, url_for, session, flash
from penyimpanan import muat_semua_data
import modul_buku
import modul_mahasiswa
import modul_sirkulasi

app = Flask(__name__)
app.secret_key = 'kunci_rahasia_perpustakaan_kampus'

muat_semua_data()


# ================= ROUTE MODUL MAHASISWA =================
@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'user_id' in session:
        return redirect(url_for('admin_dashboard' if session.get('peran') == 'admin' else 'beranda'))

    if request.method == 'POST':
        nim = request.form.get('nim', '').strip()
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        sukses, pesan = modul_mahasiswa.proses_register(nim, username, password)
        flash(pesan, "success" if sukses else "warning")
        if sukses:
            return redirect(url_for('login'))

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('admin_dashboard' if session.get('peran') == 'admin' else 'beranda'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        anggota, pesan = modul_mahasiswa.proses_login(username, password)
        if anggota is None:
            flash(pesan, "danger")
            return render_template('login.html')

        session['user_id'] = anggota['id']
        session['nim'] = anggota['nim']
        session['username'] = anggota['username']
        session['peran'] = anggota['peran']

        flash(f"Selamat datang, {anggota['username']}!", "success")
        return redirect(url_for('admin_dashboard' if anggota['peran'] == 'admin' else 'beranda'))

    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash("Anda telah keluar dari sistem.", "info")
    return redirect(url_for('login'))


@app.route('/mahasiswa')
def daftar_mahasiswa():
    if 'user_id' not in session or session.get('peran') != 'admin':
        return redirect(url_for('login'))

    daftar = modul_mahasiswa.ambil_semua_mahasiswa()
    return render_template('daftar_mahasiswa.html', daftar_mahasiswa=daftar)


# ================= ROUTE MODUL BUKU =================
@app.route('/')
def beranda():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    if session.get('peran') == 'admin':
        return redirect(url_for('admin_dashboard'))

    kata_kunci = request.args.get('cari', '').strip()
    kategori_filter = request.args.get('kategori', '').strip()

    daftar_buku = modul_buku.ambil_semua_buku(kata_kunci, kategori_filter)
    buku_dipinjam_map = modul_sirkulasi.ambil_pinjaman_aktif_mahasiswa(session['user_id'])

    return render_template(
        'index.html',
        daftar_buku=daftar_buku,
        kata_kunci=kata_kunci,
        kategori_filter=kategori_filter,
        daftar_kategori=modul_buku.KATEGORI_LIST,
        buku_dipinjam_map=buku_dipinjam_map
    )


@app.route('/admin')
def admin_dashboard():
    if 'user_id' not in session or session.get('peran') != 'admin':
        return redirect(url_for('login'))

    kata_kunci = request.args.get('cari', '').strip()
    filter_kategori = request.args.get('kategori', '').strip()
    daftar_buku = modul_buku.ambil_semua_buku(kata_kunci, filter_kategori)

    return render_template(
        'admin_dashboard.html',
        daftar_buku=daftar_buku,
        kata_kunci=kata_kunci,
        filter_kategori=filter_kategori,
        kategori_list=modul_buku.KATEGORI_LIST
    )


@app.route('/tambah', methods=['GET', 'POST'])
def tambah_buku():
    if session.get('peran') != 'admin':
        return redirect(url_for('beranda'))

    if request.method == 'POST':
        sukses, pesan = modul_buku.proses_tambah_buku(
            request.form.get('judul', '').strip(),
            request.form.get('penulis', '').strip(),
            request.form.get('kategori', 'Umum').strip(),
            request.form.get('stok', '0').strip()
        )
        flash(pesan, "success" if sukses else "danger")
        if sukses:
            return redirect(url_for('admin_dashboard'))

    return render_template('tambah_buku.html', kategori_list=modul_buku.KATEGORI_LIST)


@app.route('/edit/<int:buku_id>', methods=['GET', 'POST'])
def edit_buku(buku_id):
    if session.get('peran') != 'admin':
        return redirect(url_for('beranda'))

    buku = modul_buku.cari_buku_by_id(buku_id)
    if not buku:
        return redirect(url_for('admin_dashboard'))

    if request.method == 'POST':
        sukses, pesan = modul_buku.proses_edit_buku(
            buku_id,
            request.form.get('judul', '').strip(),
            request.form.get('penulis', '').strip(),
            request.form.get('kategori', 'Umum').strip(),
            request.form.get('stok', '0').strip()
        )
        flash(pesan, "success" if sukses else "danger")
        return redirect(url_for('admin_dashboard'))

    return render_template('edit_buku.html', buku=buku, kategori_list=modul_buku.KATEGORI_LIST)


@app.route('/hapus/<int:buku_id>', methods=['POST'])
def hapus_buku(buku_id):
    if session.get('peran') != 'admin':
        return redirect(url_for('beranda'))

    sukses, pesan = modul_buku.proses_hapus_buku(buku_id)
    flash(pesan, "info" if sukses else "danger")
    return redirect(url_for('admin_dashboard'))


# ================= ROUTE MODUL SIRKULASI =================
@app.route('/pinjam/<int:buku_id>', methods=['POST'])
def pinjam_buku(buku_id):
    if 'user_id' not in session or session.get('peran') != 'mahasiswa':
        return redirect(url_for('login'))

    sukses, pesan = modul_sirkulasi.proses_pinjam_buku(session['user_id'], buku_id)
    flash(pesan, "success" if sukses else "warning")
    return redirect(url_for('beranda'))


@app.route('/kembalikan/<int:buku_id>', methods=['POST'])
def kembalikan_buku(buku_id):
    if 'user_id' not in session or session.get('peran') != 'mahasiswa':
        return redirect(url_for('login'))

    sukses, pesan = modul_sirkulasi.proses_kembalikan_buku(session['user_id'], buku_id)
    flash(pesan, "info" if sukses else "warning")
    return redirect(url_for('beranda'))


@app.route('/riwayat')
def riwayat_peminjaman():
    if 'user_id' not in session or session.get('peran') != 'admin':
        return redirect(url_for('login'))

    daftar_transaksi = modul_sirkulasi.ambil_semua_riwayat()
    return render_template('riwayat_peminjaman.html', daftar_transaksi=daftar_transaksi)


if __name__ == '__main__':
    app.run(debug=True)