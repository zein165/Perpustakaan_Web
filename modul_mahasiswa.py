from penyimpanan import muat_semua_data, simpan_semua_data, buat_id_baru

def proses_register(nim, username, password):
    if not nim or not username or not password:
        return False, "Data tidak boleh kosong!"
    
    if not nim.isalnum() or len(nim) < 5 or len(nim) > 15:
        return False, "NIM harus alfanumerik (5-15 karakter)!"
    
    if len(password) < 4:
        return False, "Password minimal terdiri dari 4 karakter!"

    data = muat_semua_data()

    for mhs in data['mahasiswa']:
        if mhs['nim'] == nim:
            return False, "NIM sudah terdaftar!"
        
        if mhs['username'] == username:
            return False, "Username sudah digunakan, pilih username lain!"

    mhs_baru = {
        "id": buat_id_baru(data['mahasiswa']),
        "nim": nim,
        "username": username,
        "password": password,
        "peran": "mahasiswa"
    }

    data['mahasiswa'].append(mhs_baru)
    simpan_semua_data(data)

    return True, "Registrasi berhasil! Silakan login menggunakan akun mahasiswa Anda."


def proses_login(username, password):
    if not username or not password:
        return None, "Username dan password wajib diisi!"

    data = muat_semua_data()
    for anggota in data['mahasiswa']:
        if anggota['username'] == username and anggota['password'] == password:
            return anggota, "Login berhasil!"

    return None, "Login gagal! Username atau password salah."


def ambil_semua_mahasiswa():

    data = muat_semua_data()
    hasil = []

    for mhs in data['mahasiswa']:
        aktif = 0
        for trx in data['peminjaman']:
            if trx['mahasiswa_id'] == mhs['id'] and trx['status'] == 'Dipinjam':
                aktif += 1
        baris = dict(mhs)
        baris['total_dipinjam'] = aktif
        hasil.append(baris)

    return hasil