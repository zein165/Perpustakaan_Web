from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from database import get_db_connection

mahasiswa_bp = Blueprint('mahasiswa', __name__)


# ============================================================
# ALGORITMA MODUL MAHASISWA: VALIDASI INPUT & KEAMANAN AKUN
# ============================================================

def validasi_registrasi(nim, username, password):
    """Algoritma percabangan berantai untuk memvalidasi kelengkapan dan format data mahasiswa."""
    if not nim or not username or not password:
        return False, "Data tidak boleh kosong!"
    if not nim.isalnum() or len(nim) < 5 or len(nim) > 15:
        return False, "NIM harus alfanumerik (5-15 karakter)!"
    if len(username) < 3:
        return False, "Username minimal terdiri dari 3 karakter!"
    if len(password) < 6:
        return False, "Password minimal terdiri dari 6 karakter!"
    return True, "Valid"


# ============================================================
# ROUTES MODUL DATA MAHASISWA
# ============================================================

@mahasiswa_bp.route('/register', methods=['GET', 'POST'], endpoint='register')
def register():
    if 'user_id' in session:
        if session.get('peran') == 'admin':
            return redirect(url_for('admin_dashboard'))
        return redirect(url_for('beranda'))

    if request.method == 'POST':
        nim = request.form.get('nim', '').strip()
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        is_valid, pesan = validasi_registrasi(nim, username, password)
        if not is_valid:
            flash(pesan, "danger")
            return render_template('register.html')

        conn = get_db_connection()

        if conn.execute("SELECT id FROM mahasiswa WHERE nim = ?", (nim,)).fetchone():
            conn.close()
            flash("NIM sudah terdaftar!", "warning")
            return render_template('register.html')

        if conn.execute("SELECT id FROM mahasiswa WHERE username = ?", (username,)).fetchone():
            conn.close()
            flash("Username sudah digunakan, pilih username lain!", "warning")
            return render_template('register.html')

        conn.execute("""
            INSERT INTO mahasiswa (nim, username, password, peran)
            VALUES (?, ?, ?, ?)
        """, (nim, username, generate_password_hash(password), 'mahasiswa'))
        conn.commit()
        conn.close()

        flash("Registrasi berhasil! Silakan login menggunakan akun mahasiswa Anda.", "success")
        return redirect(url_for('login'))

    return render_template('register.html')


@mahasiswa_bp.route('/login', methods=['GET', 'POST'], endpoint='login')
def login():
    if 'user_id' in session:
        if session.get('peran') == 'admin':
            return redirect(url_for('admin_dashboard'))
        return redirect(url_for('beranda'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        if not username or not password:
            flash("Username dan password wajib diisi!", "danger")
            return render_template('login.html')

        conn = get_db_connection()
        anggota = conn.execute("SELECT * FROM mahasiswa WHERE username = ?", (username,)).fetchone()
        conn.close()

        if anggota is None or not check_password_hash(anggota['password'], password):
            flash("Login gagal! Username atau password salah.", "danger")
            return render_template('login.html')

        session['user_id'] = anggota['id']
        session['nim'] = anggota['nim']
        session['username'] = anggota['username']
        session['peran'] = anggota['peran']

        if anggota['peran'] == 'admin':
            flash(f"Login Admin berhasil! Selamat datang, {anggota['username']}.", "success")
            return redirect(url_for('admin_dashboard'))
        else:
            flash(f"Selamat datang, {anggota['username']}! Silakan pilih buku untuk dipinjam.", "success")
            return redirect(url_for('beranda'))

    return render_template('login.html')


@mahasiswa_bp.route('/logout', endpoint='logout')
def logout():
    session.clear()
    flash("Anda telah keluar dari sistem.", "info")
    return redirect(url_for('login'))


@mahasiswa_bp.route('/mahasiswa', endpoint='daftar_mahasiswa')
def daftar_mahasiswa():
    if 'user_id' not in session or session.get('peran') != 'admin':
        return redirect(url_for('login'))

    conn = get_db_connection()
    semua_mahasiswa = conn.execute("""
        SELECT m.*,
               COUNT(CASE WHEN p.status = 'Dipinjam' THEN 1 END) AS total_dipinjam
        FROM mahasiswa m
        LEFT JOIN peminjaman p ON m.id = p.mahasiswa_id
        GROUP BY m.id
        ORDER BY m.id ASC
    """).fetchall()
    conn.close()
    return render_template('daftar_mahasiswa.html', daftar_mahasiswa=semua_mahasiswa)