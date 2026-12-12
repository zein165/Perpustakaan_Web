from datetime import datetime, timedelta
from flask import Blueprint, render_template, redirect, url_for, session, flash
from database import get_db_connection

sirkulasi_bp = Blueprint('sirkulasi', __name__)

DURASI_PINJAM_HARI = 7
MAKS_PINJAM_AKTIF = 3
DENDA_PER_HARI = 2000


# ============================================================
# ALGORITMA MODUL SIRKULASI: TENGGAT & PERHITUNGAN DENDA
# ============================================================

def hitung_tanggal_tenggat(tanggal_pinjam_str, durasi_hari=DURASI_PINJAM_HARI):
    """Menghitung tanggal tenggat pengembalian buku."""
    tgl_pinjam = datetime.strptime(tanggal_pinjam_str, "%Y-%m-%d")
    tgl_tenggat = tgl_pinjam + timedelta(days=durasi_hari)
    return tgl_tenggat.strftime("%Y-%m-%d")


def hitung_denda_keterlambatan(tanggal_tenggat_str, tanggal_kembali_str):
    """Algoritma perhitungan selisih hari keterlambatan dan total denda."""
    tgl_tenggat = datetime.strptime(tanggal_tenggat_str, "%Y-%m-%d")
    tgl_kembali = datetime.strptime(tanggal_kembali_str, "%Y-%m-%d")
    hari_terlambat = (tgl_kembali - tgl_tenggat).days

    if hari_terlambat > 0:
        return hari_terlambat * DENDA_PER_HARI
    return 0


# ============================================================
# ROUTES MODUL DATA SIRKULASI / PEMINJAMAN
# ============================================================

@sirkulasi_bp.route('/pinjam/<int:buku_id>', methods=['POST'], endpoint='pinjam_buku')
def pinjam_buku(buku_id):
    if 'user_id' not in session or session.get('peran') != 'mahasiswa':
        flash("Hanya mahasiswa yang dapat meminjam buku!", "warning")
        return redirect(url_for('login'))

    mahasiswa_id = session['user_id']
    conn = get_db_connection()

    buku = conn.execute("SELECT * FROM buku WHERE id = ?", (buku_id,)).fetchone()
    if not buku or buku['stok_tersedia'] <= 0:
        conn.close()
        flash("Maaf, stok buku habis atau buku tidak ditemukan.", "danger")
        return redirect(url_for('beranda'))

    sudah_pinjam = conn.execute("""
        SELECT id FROM peminjaman
        WHERE mahasiswa_id = ? AND buku_id = ? AND status = 'Dipinjam'
    """, (mahasiswa_id, buku_id)).fetchone()

    if sudah_pinjam:
        conn.close()
        flash(f"Anda masih meminjam buku '{buku['judul']}'. Kembalikan terlebih dahulu.", "warning")
        return redirect(url_for('beranda'))

    jumlah_aktif = conn.execute("""
        SELECT COUNT(*) FROM peminjaman
        WHERE mahasiswa_id = ? AND status = 'Dipinjam'
    """, (mahasiswa_id,)).fetchone()[0]

    if jumlah_aktif >= MAKS_PINJAM_AKTIF:
        conn.close()
        flash(f"Batas maksimal peminjaman tercapai ({MAKS_PINJAM_AKTIF} buku aktif).", "warning")
        return redirect(url_for('beranda'))

    tgl_pinjam = datetime.now().strftime("%Y-%m-%d")
    tgl_tenggat = hitung_tanggal_tenggat(tgl_pinjam)

    conn.execute("""
        INSERT INTO peminjaman (mahasiswa_id, buku_id, tanggal_pinjam, tanggal_tenggat, status, denda)
        VALUES (?, ?, ?, ?, 'Dipinjam', 0)
    """, (mahasiswa_id, buku_id, tgl_pinjam, tgl_tenggat))

    conn.execute("""
        UPDATE buku
        SET stok_tersedia = stok_tersedia - 1
        WHERE id = ?
    """, (buku_id,))

    conn.commit()
    conn.close()
    flash(f"Buku '{buku['judul']}' berhasil dipinjam! Tenggat kembali: {tgl_tenggat}.", "success")
    return redirect(url_for('beranda'))


@sirkulasi_bp.route('/kembalikan/<int:buku_id>', methods=['POST'], endpoint='kembalikan_buku')
def kembalikan_buku(buku_id):
    if 'user_id' not in session or session.get('peran') != 'mahasiswa':
        flash("Hanya mahasiswa yang dapat mengembalikan buku!", "warning")
        return redirect(url_for('login'))

    mahasiswa_id = session['user_id']
    conn = get_db_connection()

    transaksi = conn.execute("""
        SELECT p.*, b.judul
        FROM peminjaman p
        JOIN buku b ON p.buku_id = b.id
        WHERE p.mahasiswa_id = ? AND p.buku_id = ? AND p.status = 'Dipinjam'
    """, (mahasiswa_id, buku_id)).fetchone()

    if not transaksi:
        conn.close()
        flash("Anda tidak memiliki transaksi peminjaman aktif untuk buku ini!", "warning")
        return redirect(url_for('beranda'))

    tgl_kembali = datetime.now().strftime("%Y-%m-%d")
    denda = hitung_denda_keterlambatan(transaksi['tanggal_tenggat'], tgl_kembali)

    conn.execute("""
        UPDATE peminjaman
        SET tanggal_kembali = ?, status = 'Dikembalikan', denda = ?
        WHERE id = ?
    """, (tgl_kembali, denda, transaksi['id']))

    conn.execute("""
        UPDATE buku
        SET stok_tersedia = stok_tersedia + 1
        WHERE id = ?
    """, (buku_id,))

    conn.commit()
    conn.close()

    if denda > 0:
        flash(f"Buku '{transaksi['judul']}' dikembalikan terlambat. Denda: Rp {denda:,}.", "warning")
    else:
        flash(f"Buku '{transaksi['judul']}' berhasil dikembalikan tepat waktu!", "info")

    return redirect(url_for('beranda'))


@sirkulasi_bp.route('/riwayat', endpoint='riwayat_peminjaman')
def riwayat_peminjaman():
    if 'user_id' not in session or session.get('peran') != 'admin':
        return redirect(url_for('login'))

    conn = get_db_connection()
    daftar_transaksi = conn.execute("""
        SELECT p.*, m.nim, m.username, b.judul
        FROM peminjaman p
        JOIN mahasiswa m ON p.mahasiswa_id = m.id
        JOIN buku b ON p.buku_id = b.id
        ORDER BY p.id DESC
    """).fetchall()
    conn.close()

    return render_template('riwayat_peminjaman.html', daftar_transaksi=daftar_transaksi)