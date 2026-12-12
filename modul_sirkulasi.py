from datetime import datetime, timedelta
from penyimpanan import muat_semua_data, simpan_semua_data, buat_id_baru

# Konstanta aturan sirkulasi (mudah dimodifikasi saat demo live)
DURASI_PINJAM_HARI = 7
MAKS_PINJAM_AKTIF = 3
DENDA_PER_HARI = 2000


def hitung_denda(tanggal_tenggat_str, tanggal_kembali_str):
    """Menghitung selisih hari keterlambatan dan total denda."""
    tgl_tenggat = datetime.strptime(tanggal_tenggat_str, "%Y-%m-%d")
    tgl_kembali = datetime.strptime(tanggal_kembali_str, "%Y-%m-%d")
    hari_terlambat = (tgl_kembali - tgl_tenggat).days
    return hari_terlambat * DENDA_PER_HARI if hari_terlambat > 0 else 0


def ambil_pinjaman_aktif_mahasiswa(mahasiswa_id):
    """Mengembalikan dict {buku_id: tanggal_tenggat} untuk buku yang sedang dipinjam."""
    data = muat_semua_data()
    hasil = {}
    for trx in data['peminjaman']:
        if trx['mahasiswa_id'] == mahasiswa_id and trx['status'] == 'Dipinjam':
            hasil[trx['buku_id']] = trx['tanggal_tenggat']
    return hasil


def proses_pinjam_buku(mahasiswa_id, buku_id):
    data = muat_semua_data()

    buku_target = None
    for buku in data['buku']:
        if buku['id'] == buku_id:
            buku_target = buku
            break

    if not buku_target or buku_target['stok_tersedia'] <= 0:
        return False, "Maaf, stok buku habis atau tidak ditemukan."

    aktif_count = 0
    for trx in data['peminjaman']:
        if trx['mahasiswa_id'] == mahasiswa_id and trx['status'] == 'Dipinjam':
            aktif_count += 1
            if trx['buku_id'] == buku_id:
                return False, f"Anda masih meminjam buku '{buku_target['judul']}'. Kembalikan dulu."

    if aktif_count >= MAKS_PINJAM_AKTIF:
        return False, f"Batas maksimal peminjaman tercapai ({MAKS_PINJAM_AKTIF} buku aktif)."

    tgl_pinjam = datetime.now()
    tgl_tenggat = tgl_pinjam + timedelta(days=DURASI_PINJAM_HARI)

    transaksi_baru = {
        "id": buat_id_baru(data['peminjaman']),
        "mahasiswa_id": mahasiswa_id,
        "buku_id": buku_id,
        "tanggal_pinjam": tgl_pinjam.strftime("%Y-%m-%d"),
        "tanggal_tenggat": tgl_tenggat.strftime("%Y-%m-%d"),
        "tanggal_kembali": None,
        "status": "Dipinjam",
        "denda": 0
    }

    buku_target['stok_tersedia'] -= 1
    data['peminjaman'].append(transaksi_baru)
    simpan_semua_data(data)

    return True, f"Buku '{buku_target['judul']}' berhasil dipinjam! Tenggat kembali: {transaksi_baru['tanggal_tenggat']}."


def proses_kembalikan_buku(mahasiswa_id, buku_id):
    data = muat_semua_data()

    transaksi_target = None
    for trx in data['peminjaman']:
        if trx['mahasiswa_id'] == mahasiswa_id and trx['buku_id'] == buku_id and trx['status'] == 'Dipinjam':
            transaksi_target = trx
            break

    if not transaksi_target:
        return False, "Anda tidak memiliki transaksi peminjaman aktif untuk buku ini!"

    tgl_kembali_str = datetime.now().strftime("%Y-%m-%d")
    denda = hitung_denda(transaksi_target['tanggal_tenggat'], tgl_kembali_str)

    transaksi_target['tanggal_kembali'] = tgl_kembali_str
    transaksi_target['status'] = 'Dikembalikan'
    transaksi_target['denda'] = denda

    judul_buku = "Buku"
    for buku in data['buku']:
        if buku['id'] == buku_id:
            buku['stok_tersedia'] += 1
            judul_buku = buku['judul']
            break

    simpan_semua_data(data)

    if denda > 0:
        return True, f"Buku '{judul_buku}' dikembalikan terlambat. Denda: Rp {denda:,}."
    return True, f"Buku '{judul_buku}' berhasil dikembalikan tepat waktu!"


def ambil_semua_riwayat():
    """Menggabungkan data peminjaman dengan nama mahasiswa dan judul buku."""
    data = muat_semua_data()
    map_mhs = {m['id']: m for m in data['mahasiswa']}
    map_buku = {b['id']: b for b in data['buku']}

    hasil = []
    for trx in reversed(data['peminjaman']):
        mhs = map_mhs.get(trx['mahasiswa_id'], {"nim": "-", "username": "Terhapus"})
        buku = map_buku.get(trx['buku_id'], {"judul": "Buku Terhapus"})
        baris = dict(trx)
        baris['nim'] = mhs['nim']
        baris['username'] = mhs['username']
        baris['judul'] = buku['judul']
        hasil.append(baris)

    return hasil