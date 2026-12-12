from penyimpanan import muat_semua_data, simpan_semua_data, buat_id_baru

KATEGORI_LIST = [
    'Pemrograman',
    'Algoritma & Struktur Data',
    'Basis Data & Jaringan',
    'Sistem Terdistribusi & IoT',
    'Umum',
    'Lainnya'
]


def ambil_semua_buku(kata_kunci="", kategori=""):
    """Mencari buku (Linear Search O(n)) dan mengurutkan judul A-Z (Insertion Sort O(n^2))."""
    data = muat_semua_data()
    semua_buku = data['buku']
    kunci = kata_kunci.lower()
    hasil = []

    # 1. Algoritma Linear Search & Filter Kategori
    for buku in semua_buku:
        cocok_kunci = (not kunci) or (kunci in buku['judul'].lower()) or (kunci in buku['penulis'].lower())
        cocok_kategori = (not kategori) or (buku['kategori'] == kategori)
        if cocok_kunci and cocok_kategori:
            hasil.append(buku)

    # 2. Algoritma Insertion Sort (mengurutkan judul secara alfabetis)
    for i in range(1, len(hasil)):
        item_sisip = hasil[i]
        j = i - 1
        while j >= 0 and hasil[j]['judul'].lower() > item_sisip['judul'].lower():
            hasil[j + 1] = hasil[j]
            j -= 1
        hasil[j + 1] = item_sisip

    return hasil


def cari_buku_by_id(buku_id):
    data = muat_semua_data()
    for buku in data['buku']:
        if buku['id'] == buku_id:
            return buku
    return None


def proses_tambah_buku(judul, penulis, kategori, stok_raw):
    if not judul or not penulis:
        return False, "Judul dan penulis wajib diisi!"

    try:
        stok = int(stok_raw)
        if stok <= 0:
            raise ValueError
    except ValueError:
        return False, "Jumlah stok harus berupa angka lebih dari 0!"

    data = muat_semua_data()
    for buku in data['buku']:
        if buku['judul'].lower() == judul.lower():
            return False, f"Gagal! Buku '{judul}' sudah terdaftar di katalog."

    buku_baru = {
        "id": buat_id_baru(data['buku']),
        "judul": judul,
        "penulis": penulis,
        "kategori": kategori or 'Umum',
        "stok_total": stok,
        "stok_tersedia": stok
    }
    
    data['buku'].append(buku_baru)
    simpan_semua_data(data)
    return True, f"Buku '{judul}' ({kategori}) berhasil ditambahkan!"


def proses_edit_buku(buku_id, judul, penulis, kategori, stok_raw):
    if not judul or not penulis:
        return False, "Judul dan penulis tidak boleh kosong!"

    try:
        stok_baru = int(stok_raw)
        if stok_baru <= 0:
            raise ValueError
    except ValueError:
        return False, "Stok total harus berupa angka lebih dari 0!"

    data = muat_semua_data()
    for buku in data['buku']:
        if buku['judul'].lower() == judul.lower() and buku['id'] != buku_id:
            return False, f"Gagal update! Judul '{judul}' sudah dipakai buku lain."

    for buku in data['buku']:
        if buku['id'] == buku_id:
            sedang_dipinjam = buku['stok_total'] - buku['stok_tersedia']
            if stok_baru < sedang_dipinjam:
                return False, "Gagal update! Stok total baru lebih kecil dari jumlah buku yang sedang dipinjam."

            buku['judul'] = judul
            buku['penulis'] = penulis
            buku['kategori'] = kategori
            buku['stok_total'] = stok_baru
            buku['stok_tersedia'] = stok_baru - sedang_dipinjam
            simpan_semua_data(data)
            return True, f"Data buku '{judul}' berhasil diperbarui!"

    return False, "Buku tidak ditemukan."


def proses_hapus_buku(buku_id):
    data = muat_semua_data()
    for i, buku in enumerate(data['buku']):
        if buku['id'] == buku_id:
            sedang_dipinjam = buku['stok_total'] - buku['stok_tersedia']
            if sedang_dipinjam > 0:
                return False, f"Buku '{buku['judul']}' tidak bisa dihapus karena masih dipinjam!"

            for trx in data['peminjaman']:
                if trx['buku_id'] == buku_id:
                    return False, f"Buku '{buku['judul']}' tidak bisa dihapus karena memiliki riwayat peminjaman."

            judul_hapus = buku['judul']
            data['buku'].pop(i)
            simpan_semua_data(data)
            return True, f"Buku '{judul_hapus}' berhasil dihapus!"

    return False, "Buku tidak ditemukan."