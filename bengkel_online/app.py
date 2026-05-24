from flask import Flask, render_template, request, redirect, url_for, flash
import mysql.connector

app = Flask(__name__)
app.secret_key = 'bengkel_super_rahasia'

def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="",  
        database="toko_online"
    )

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/produk')
def produk():
    keyword = request.args.get('keyword', '')
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    if keyword:
        query = "SELECT * FROM Produk WHERE Nama_produk LIKE %s"
        cursor.execute(query, ('%' + keyword + '%',))
    else:
        query = "SELECT * FROM Produk"
        cursor.execute(query)
        
    daftar_produk = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('produk.html', produk_data=daftar_produk, keyword=keyword)

@app.route('/checkout/<int:id_produk>')
def checkout(id_produk):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM Produk WHERE Id_Produk = %s", (id_produk,))
    produk = cursor.fetchone()
    cursor.close()
    conn.close()
    if not produk or produk['Stok'] <= 0:
        flash("Produk tidak ditemukan atau stok habis!", "danger")
        return redirect(url_for('produk'))
    return render_template('checkout.html', produk=produk)

@app.route('/beli/<int:id_produk>', methods=['POST'])
def beli_produk(id_produk):
    nama_pembeli = request.form.get('nama_pembeli')
    whatsapp = request.form.get('whatsapp')
    alamat = request.form.get('alamat')
    jumlah = int(request.form.get('jumlah', 1))
    metode_bayar = request.form.get('metode_pembayaran')
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT Nama_produk, Harga_produk, Stok FROM Produk WHERE Id_Produk = %s", (id_produk,))
    produk = cursor.fetchone()
    
    if produk:
        if produk['Stok'] >= jumlah:
            cursor.execute("UPDATE Produk SET Stok = Stok - %s WHERE Id_Produk = %s", (jumlah, id_produk))
            
            item_lengkap = f"{produk['Nama_produk']} ({jumlah} pcs) - Alamat: {alamat} (WA: {whatsapp})"
            total_harga = produk['Harga_produk'] * jumlah
            
            query_riwayat = """
                INSERT INTO Riwayat_Transaksi (Tipe_Transaksi, Nama_Pelanggan, Nama_Item, Metode_Pembayaran, Total_Harga)
                VALUES ('Pembelian Produk', %s, %s, %s, %s)
            """
            cursor.execute(query_riwayat, (nama_pembeli, item_lengkap, metode_bayar, total_harga))
            conn.commit()
            
            cursor.close()
            conn.close()
            
            return render_template('sukses_bayar.html', 
                                   nama=nama_pembeli, 
                                   produk_nama=produk['Nama_produk'], 
                                   jumlah=jumlah, 
                                   total=total_harga, 
                                   metode=metode_bayar, 
                                   alamat=alamat)
        else:
            flash(f"Gagal! Sisa stok hanya {produk['Stok']} pcs.", "danger")
    else:
        flash("Produk tidak ditemukan.", "danger")
        
    cursor.close()
    conn.close()
    return redirect(url_for('produk'))

@app.route('/servis')
def servis():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM Servis")
    daftar_servis = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('servis.html', servis_data=daftar_servis)

@app.route('/booking/<int:id_servis>', methods=['POST'])
def booking_servis(id_servis):
    nama_pelanggan = request.form.get('nama_pelanggan')
    whatsapp = request.form.get('whatsapp')
    deskripsi = request.form.get('deskripsi')
    metode_bayar = request.form.get('metode_pembayaran')
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT Jenis_servis, Harga_Servis FROM Servis WHERE Id_Servis = %s", (id_servis,))
    servis = cursor.fetchone()
    
    if servis:
        detail_servis_lengkap = f"{servis['Jenis_servis']} - Keluhan: {deskripsi} (WA: {whatsapp})"
        query_riwayat = """
            INSERT INTO Riwayat_Transaksi (Tipe_Transaksi, Nama_Pelanggan, Nama_Item, Metode_Pembayaran, Total_Harga)
            VALUES ('Booking Servis', %s, %s, %s, %s)
        """
        cursor.execute(query_riwayat, (nama_pelanggan, detail_servis_lengkap, metode_bayar, servis['Harga_Servis']))
        conn.commit()
        flash(f"Booking Berhasil untuk {nama_pelanggan}! Admin akan menghubungi anda lewat WhatsApp.", "success")
    else:
        flash("Jasa servis tidak ditemukan.", "danger")
    cursor.close()
    conn.close()
    return redirect(url_for('servis'))

@app.route('/riwayat')
def riwayat():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM Riwayat_Transaksi WHERE Tipe_Transaksi = 'Pembelian Produk' ORDER BY Id_Transaksi DESC")
    semua_riwayat = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('riwayat.html', riwayat_data=semua_riwayat)

@app.route('/booking-list')
def booking_list():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM Riwayat_Transaksi WHERE Tipe_Transaksi = 'Booking Servis' ORDER BY Id_Transaksi DESC")
    daftar_booking = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('booking_list.html', booking_data=daftar_booking)

@app.route('/admin')
def admin_panel():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM Produk ORDER BY Id_Produk DESC")
    daftar_produk = cursor.fetchall()
    cursor.close()
    conn.close()
    return render_template('admin.html', produk_data=daftar_produk)

@app.route('/admin/tambah', methods=['POST'])
def admin_tambah():
    nama = request.form.get('nama_produk')
    harga = request.form.get('harga_produk')
    stok = request.form.get('stok_produk')
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO Produk (Nama_produk, Harga_produk, Stok) VALUES (%s, %s, %s)", (nama, harga, stok))
    conn.commit()
    cursor.close()
    conn.close()
    flash("Produk baru berhasil ditambahkan ke database!", "success")
    return redirect(url_for('admin_panel'))

@app.route('/admin/hapus/<int:id_produk>', methods=['POST'])
def admin_hapus(id_produk):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM Produk WHERE Id_Produk = %s", (id_produk,))
    conn.commit()
    cursor.close()
    conn.close()
    flash("Produk berhasil dihapus dari database!", "danger")
    return redirect(url_for('admin_panel'))

@app.route('/admin/stok_tambah/<int:id_produk>', methods=['POST'])
def stok_tambah(id_produk):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE Produk SET Stok = Stok + 1 WHERE Id_Produk = %s", (id_produk,))
    conn.commit()
    cursor.close()
    conn.close()
    flash("Stok produk berhasil ditambah 1!", "info")
    return redirect(url_for('admin_panel'))

@app.route('/admin/stok_kurang/<int:id_produk>', methods=['POST'])
def stok_kurang(id_produk):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT Stok FROM Produk WHERE Id_Produk = %s", (id_produk,))
    produk = cursor.fetchone()
    
    if produk and produk['Stok'] > 0:
        cursor.execute("UPDATE Produk SET Stok = Stok - 1 WHERE Id_Produk = %s", (id_produk,))
        conn.commit()
        flash("Stok produk berhasil dikurangi 1!", "warning")
    else:
        flash("Gagal mengurangi! Stok sudah mencapai angka 0.", "danger")
        
    cursor.close()
    conn.close()
    return redirect(url_for('admin_panel'))

if __name__ == '__main__':
    app.run(debug=True)