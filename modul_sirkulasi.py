from datetime import datetime, timedelta
from penyimpanan import muat_semua_data, simpan_semua_data, buat_id_baru

DURASI_PINJAM_HARI = 7
MAKS_PINJAM_AKTIF = 3
DENDA_PER_HARI = 2000

DURASI_MAKS = 30
DENDA_MAKS = 60000


def hitung_denda(tanggal_tenggat_str, tanggal_kembali_str):
    tgl_tenggat = datetime.strptime(tanggal_tenggat_str, "%Y-%m-%d")
    tgl_kembali = datetime.strptime(tanggal_kembali_str, "%Y-%m-%d")
    hari_terlambat = (tgl_kembali - tgl_tenggat).days

    denda = 0
    if hari_terlambat > 0:
        denda = hari_terlambat * DENDA_PER_HARI

        if hari_terlambat > 30 or denda > DENDA_MAKS:
            denda = DENDA_MAKS

    return denda


# Ambil Data Peminjaman Aktif Mahasiswa
def ambil_pinjaman_aktif_mahasiswa(mahasiswa_id):
    data = muat_semua_data()
    hasil = {}
    
    for items in data['peminjaman']:
        if items['mahasiswa_id'] == mahasiswa_id and items['status'] == 'Dipinjam':
            hasil[items['buku_id']] = items['tanggal_tenggat']
            
    return hasil


# Peminjaman Buku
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
    for items in data['peminjaman']:

        if items['mahasiswa_id'] == mahasiswa_id and items['status'] == 'Dipinjam':
            aktif_count += 1

            if items['buku_id'] == buku_id:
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

# Pengembalian Buku
def proses_kembalikan_buku(mahasiswa_id, buku_id):
    data = muat_semua_data()

    transaksi_target = None
    for items in data['peminjaman']:

        if items['mahasiswa_id'] == mahasiswa_id and items['buku_id'] == buku_id and items['status'] == 'Dipinjam':
            transaksi_target = items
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


# Ambil Semua Data Riwayat
def ambil_semua_riwayat():
    data = muat_semua_data()
    
    map_mhs = {m['id']: m for m in data['mahasiswa']}
    map_buku = {b['id']: b for b in data['buku']}

    hasil = []
    for items in reversed(data['peminjaman']):

        mhs = map_mhs.get(items['mahasiswa_id'], {"nim": "-", "username": "Terhapus"})
        buku = map_buku.get(items['buku_id'], {"judul": "Buku Terhapus"})
        baris = dict(items)
        baris['nim'] = mhs['nim']
        baris['username'] = mhs['username']
        baris['judul'] = buku['judul']
        hasil.append(baris)

    return hasil