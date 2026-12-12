import sqlite3
from werkzeug.security import generate_password_hash

DB_NAME = 'perpustakaan.db'


def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def inisialisasi_database():
    """Inisialisasi seluruh tabel (Buku, Mahasiswa, Peminjaman) dan data awal secara aman."""
    conn = get_db_connection()
    cursor = conn.cursor()

    # 1. Tabel Buku (Modul 1)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS buku (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            judul TEXT NOT NULL,
            penulis TEXT NOT NULL,
            kategori TEXT DEFAULT 'Umum',
            stok_total INTEGER NOT NULL,
            stok_tersedia INTEGER NOT NULL
        )
    """)

    # 2. Tabel Mahasiswa (Modul 2)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS mahasiswa (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nim VARCHAR(15) UNIQUE NOT NULL,
            username VARCHAR(50) UNIQUE NOT NULL,
            password TEXT NOT NULL,
            peran VARCHAR(20) DEFAULT 'mahasiswa'
        )
    """)

    # 3. Tabel Peminjaman / Sirkulasi (Modul 3)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS peminjaman (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            mahasiswa_id INTEGER NOT NULL,
            buku_id INTEGER NOT NULL,
            tanggal_pinjam DATE NOT NULL,
            tanggal_tenggat DATE NOT NULL,
            tanggal_kembali DATE,
            status VARCHAR(20) DEFAULT 'Dipinjam',
            denda INTEGER DEFAULT 0,
            FOREIGN KEY (mahasiswa_id) REFERENCES mahasiswa(id),
            FOREIGN KEY (buku_id) REFERENCES buku(id)
        )
    """)

    # Migrasi aman jika database lama belum punya kolom tertentu
    cursor.execute("PRAGMA table_info(buku)")
    kolom_buku = [row[1] for row in cursor.fetchall()]
    if 'kategori' not in kolom_buku:
        cursor.execute("ALTER TABLE buku ADD COLUMN kategori TEXT DEFAULT 'Umum'")

    cursor.execute("PRAGMA table_info(mahasiswa)")
    kolom_mhs = [row[1] for row in cursor.fetchall()]
    if 'username' not in kolom_mhs:
        cursor.execute("ALTER TABLE mahasiswa ADD COLUMN username VARCHAR(50)")
    if 'password' not in kolom_mhs:
        cursor.execute("ALTER TABLE mahasiswa ADD COLUMN password TEXT")
    if 'peran' not in kolom_mhs:
        cursor.execute("ALTER TABLE mahasiswa ADD COLUMN peran VARCHAR(20) DEFAULT 'mahasiswa'")

    # Seed 5 Buku Sampel jika kosong
    cursor.execute('SELECT COUNT(*) FROM buku')
    if cursor.fetchone()[0] == 0:
        buku_sampel = [
            ('Pemrograman Python Dasar', 'Guido van Rossum', 'Pemrograman', 5, 5),
            ('Sistem Terdistribusi & Middleware', 'Andrew S. Tanenbaum', 'Sistem Terdistribusi & IoT', 3, 3),
            ('Algoritma dan Struktur Data', 'Donald Knuth', 'Algoritma & Struktur Data', 4, 4),
            ('Internet of Things (IoT) dengan ESP32', 'Ahmad Rizal', 'Sistem Terdistribusi & IoT', 2, 2),
            ('Pengantar Basis Data & SQL', 'Eko Kurniawan', 'Basis Data & Jaringan', 6, 6)
        ]
        cursor.executemany("""
            INSERT INTO buku (judul, penulis, kategori, stok_total, stok_tersedia)
            VALUES (?, ?, ?, ?, ?)
        """, buku_sampel)

    # Seed Akun Admin jika belum ada
    cursor.execute("SELECT COUNT(*) FROM mahasiswa WHERE username = 'admin'")
    if cursor.fetchone()[0] == 0:
        cursor.execute("""
            INSERT INTO mahasiswa (nim, username, password, peran)
            VALUES (?, ?, ?, ?)
        """, ('ADM001', 'admin', generate_password_hash('admin123'), 'admin'))

    conn.commit()
    conn.close()