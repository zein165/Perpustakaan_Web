import json

FILE_DATA = 'data.json'


def data_default():

    return {
        "buku": [
            {"id": 1, "judul": "Pemrograman Python Dasar", "penulis": "Guido van Rossum", "kategori": "Pemrograman", "stok_total": 5, "stok_tersedia": 5},
            {"id": 2, "judul": "Sistem Terdistribusi & Middleware", "penulis": "Andrew S. Tanenbaum", "kategori": "Sistem Terdistribusi & IoT", "stok_total": 3, "stok_tersedia": 3},
            {"id": 3, "judul": "Algoritma dan Struktur Data", "penulis": "Donald Knuth", "kategori": "Algoritma & Struktur Data", "stok_total": 4, "stok_tersedia": 4},
            {"id": 4, "judul": "Internet of Things (IoT) dengan ESP32", "penulis": "Ahmad Rizal", "kategori": "Sistem Terdistribusi & IoT", "stok_total": 2, "stok_tersedia": 2},
            {"id": 5, "judul": "Pengantar Basis Data & SQL", "penulis": "Eko Kurniawan", "kategori": "Basis Data & Jaringan", "stok_total": 6, "stok_tersedia": 6}
        ],
        
        "mahasiswa": [
            {"id": 1, "nim": "ADM001", "username": "admin", "password": "admin123", "peran": "admin"}
        ],

        "peminjaman": []
    }


def muat_semua_data():
    """Membaca seluruh data dari data.json; membuat file baru jika belum ada/rusak."""
    try:
        with open(FILE_DATA, 'r', encoding='utf-8') as f:
            data = json.load(f)

            for key in ("buku", "mahasiswa", "peminjaman"):
                if key not in data:
                    data[key] = []
            return data

    except (FileNotFoundError, json.JSONDecodeError):
        awal = data_default()
        simpan_semua_data(awal)
        return awal


def simpan_semua_data(data):
    """Menyimpan seluruh dictionary data ke file data.json."""
    with open(FILE_DATA, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)


def buat_id_baru(daftar_item):
    """Menghasilkan ID unik berikutnya (max ID + 1)."""
    if not daftar_item:
        return 1
    return max(item['id'] for item in daftar_item) + 1