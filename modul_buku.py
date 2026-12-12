from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from database import get_db_connection

buku_bp = Blueprint('buku', __name__)

KATEGORI_LIST = [
    'Pemrograman',
    'Algoritma & Struktur Data',
    'Basis Data & Jaringan',
    'Sistem Terdistribusi & IoT',
    'Umum',
    'Lainnya'
]

# ============================================================
# ALGORITMA MODUL BUKU: LINEAR SEARCH & INSERTION SORT
# ============================================================

def cari_dan_filter_buku(daftar_buku, kata_kunci="", kategori=""):
    """Algoritma Linear Search O(n) untuk mencari judul/penulis & memfilter kategori."""
    hasil = []
    kunci_lower = kata_kunci.lower()

    for buku in daftar_buku:
        cocok_kunci = (
            not kunci_lower
            or kunci_lower in buku['judul'].lower()
            or kunci_lower in buku['penulis'].lower()
        )
        cocok_kategori = (not kategori) or (buku['kategori'] == kategori)

        if cocok_kunci and cocok_kategori:
            hasil.append(dict(buku))

    return hasil


def urutkan_buku_insertion_sort(daftar_buku, kunci='judul'):
    """Algoritma Insertion Sort O(n^2) untuk mengurutkan katalog buku secara alfabetis."""
    data = list(daftar_buku)
    for i in range(1, len(data)):
        item_saat_ini = data[i]
        j = i - 1
        while j >= 0 and str(data[j][kunci]).lower() > str(item_saat_ini[kunci]).lower():
            data[j + 1] = data[j]
            j -= 1
        data[j + 1] = item_saat_ini
    return data


# ============================================================
# ROUTES MODUL DATA BUKU
# ============================================================

@buku_bp.route('/', endpoint='beranda')
def beranda():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    if session.get('peran') == 'admin':
        return redirect(url_for('admin_dashboard'))

    kata_kunci = request.args.get('cari', '').strip()
    kategori_filter = request.args.get('kategori', '').strip()

    conn = get_db_connection()
    semua_buku = conn.execute("SELECT * FROM buku").fetchall()

    pinjaman_aktif = conn.execute("""
        SELECT buku_id, tanggal_tenggat FROM peminjaman
        WHERE mahasiswa_id = ? AND status = 'Dipinjam'
    """, (session['user_id'],)).fetchall()
    conn.close()

    buku_dipinjam_map = {row['buku_id']: row['tanggal_tenggat'] for row in pinjaman_aktif}

    buku_terfilter = cari_dan_filter_buku(semua_buku, kata_kunci, kategori_filter)
    daftar_buku = urutkan_buku_insertion_sort(buku_terfilter, kunci='judul')

    return render_template(
        'index.html',
        daftar_buku=daftar_buku,
        kata_kunci=kata_kunci,
        kategori_filter=kategori_filter,
        daftar_kategori=KATEGORI_LIST,
        buku_dipinjam_map=buku_dipinjam_map
    )


@buku_bp.route('/admin', endpoint='admin_dashboard')
def admin_dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    if session.get('peran') != 'admin':
        flash("Akses ditolak! Halaman ini khusus Admin Perpustakaan.", "danger")
        return redirect(url_for('beranda'))

    kata_kunci = request.args.get('cari', '').strip()
    filter_kategori = request.args.get('kategori', '').strip()

    conn = get_db_connection()
    semua_buku = conn.execute("SELECT * FROM buku").fetchall()
    conn.close()

    buku_terfilter = cari_dan_filter_buku(semua_buku, kata_kunci, filter_kategori)
    daftar_buku = urutkan_buku_insertion_sort(buku_terfilter, kunci='judul')

    return render_template(
        'admin_dashboard.html',
        daftar_buku=daftar_buku,
        kata_kunci=kata_kunci,
        filter_kategori=filter_kategori,
        kategori_list=KATEGORI_LIST
    )


@buku_bp.route('/tambah', methods=['GET', 'POST'], endpoint='tambah_buku')
def tambah_buku():
    if session.get('peran') != 'admin':
        flash("Akses ditolak! Hanya Admin Perpustakaan yang dapat menambah buku.", "danger")
        return redirect(url_for('beranda'))

    if request.method == 'POST':
        judul = request.form.get('judul', '').strip()
        penulis = request.form.get('penulis', '').strip()
        kategori = request.form.get('kategori', 'Umum').strip()
        stok_raw = request.form.get('stok', '0').strip()

        if not judul or not penulis:
            flash("Judul dan penulis wajib diisi!", "danger")
            return render_template('tambah_buku.html', kategori_list=KATEGORI_LIST)

        try:
            stok = int(stok_raw)
            if stok <= 0:
                raise ValueError
        except ValueError:
            flash("Jumlah stok harus berupa angka lebih dari 0!", "danger")
            return render_template('tambah_buku.html', kategori_list=KATEGORI_LIST)

        conn = get_db_connection()
        duplikat = conn.execute(
            "SELECT id FROM buku WHERE LOWER(judul) = LOWER(?)", (judul,)
        ).fetchone()

        if duplikat:
            conn.close()
            flash(f"Gagal! Buku dengan judul '{judul}' sudah terdaftar di katalog.", "warning")
            return render_template('tambah_buku.html', kategori_list=KATEGORI_LIST)

        conn.execute("""
            INSERT INTO buku (judul, penulis, kategori, stok_total, stok_tersedia)
            VALUES (?, ?, ?, ?, ?)
        """, (judul, penulis, kategori, stok, stok))
        conn.commit()
        conn.close()

        flash(f"Buku '{judul}' ({kategori}) berhasil ditambahkan ke katalog!", "success")
        return redirect(url_for('admin_dashboard'))

    return render_template('tambah_buku.html', kategori_list=KATEGORI_LIST)


@buku_bp.route('/edit/<int:buku_id>', methods=['GET', 'POST'], endpoint='edit_buku')
def edit_buku(buku_id):
    if session.get('peran') != 'admin':
        flash("Akses ditolak! Hanya Admin Perpustakaan yang dapat mengedit buku.", "danger")
        return redirect(url_for('beranda'))

    conn = get_db_connection()
    buku = conn.execute("SELECT * FROM buku WHERE id = ?", (buku_id,)).fetchone()

    if buku is None:
        conn.close()
        return redirect(url_for('admin_dashboard'))

    if request.method == 'POST':
        judul = request.form.get('judul', '').strip()
        penulis = request.form.get('penulis', '').strip()
        kategori = request.form.get('kategori', 'Umum').strip()
        stok_raw = request.form.get('stok', '0').strip()

        if not judul or not penulis:
            conn.close()
            flash("Judul dan penulis tidak boleh kosong!", "danger")
            return render_template('edit_buku.html', buku=buku, kategori_list=KATEGORI_LIST)

        try:
            stok_baru = int(stok_raw)
            if stok_baru <= 0:
                raise ValueError
        except ValueError:
            conn.close()
            flash("Stok total harus berupa angka lebih dari 0!", "danger")
            return render_template('edit_buku.html', buku=buku, kategori_list=KATEGORI_LIST)

        duplikat = conn.execute(
            "SELECT id FROM buku WHERE LOWER(judul) = LOWER(?) AND id != ?",
            (judul, buku_id)
        ).fetchone()

        if duplikat:
            conn.close()
            flash(f"Gagal update! Judul '{judul}' sudah dipakai oleh buku lain.", "warning")
            return render_template('edit_buku.html', buku=buku, kategori_list=KATEGORI_LIST)

        jumlah_dipinjam = buku['stok_total'] - buku['stok_tersedia']
        if stok_baru >= jumlah_dipinjam:
            stok_tersedia_baru = stok_baru - jumlah_dipinjam
            conn.execute("""
                UPDATE buku
                SET judul = ?, penulis = ?, kategori = ?, stok_total = ?, stok_tersedia = ?
                WHERE id = ?
            """, (judul, penulis, kategori, stok_baru, stok_tersedia_baru, buku_id))
            conn.commit()
            flash(f"Data buku '{judul}' berhasil diperbarui!", "success")
        else:
            flash("Gagal update! Stok total baru tidak boleh lebih kecil dari jumlah buku yang sedang dipinjam.", "danger")

        conn.close()
        return redirect(url_for('admin_dashboard'))

    conn.close()
    return render_template('edit_buku.html', buku=buku, kategori_list=KATEGORI_LIST)


@buku_bp.route('/hapus/<int:buku_id>', methods=['POST'], endpoint='hapus_buku')
def hapus_buku(buku_id):
    if session.get('peran') != 'admin':
        flash("Akses ditolak! Hanya Admin Perpustakaan yang dapat menghapus buku.", "danger")
        return redirect(url_for('beranda'))

    conn = get_db_connection()
    buku = conn.execute("SELECT * FROM buku WHERE id = ?", (buku_id,)).fetchone()
    if buku:
        jumlah_dipinjam = buku['stok_total'] - buku['stok_tersedia']
        if jumlah_dipinjam > 0:
            flash(f"Buku '{buku['judul']}' tidak bisa dihapus karena masih ada {jumlah_dipinjam} buku yang dipinjam!", "danger")
        else:
            # Cek riwayat transaksi lama agar tidak melanggar Foreign Key
            riwayat = conn.execute("SELECT 1 FROM peminjaman WHERE buku_id = ?", (buku_id,)).fetchone()
            if riwayat:
                flash(f"Buku '{buku['judul']}' memiliki riwayat peminjaman di arsip sehingga tidak dapat dihapus.", "warning")
            else:
                conn.execute("DELETE FROM buku WHERE id = ?", (buku_id,))
                conn.commit()
                flash(f"Buku '{buku['judul']}' berhasil dihapus!", "info")

    conn.close()
    return redirect(url_for('admin_dashboard'))