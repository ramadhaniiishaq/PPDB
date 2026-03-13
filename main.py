from importlib.resources import path
from flask import Flask ,render_template,request,redirect,url_for,session
from flask_mysqldb import MySQL,MySQLdb
import bcrypt
from secrets import token_hex
from werkzeug.utils import secure_filename
from uuid import uuid4
import os
import datetime

app=Flask(__name__)
app.secret_key=token_hex(16)
app.config['MYSQL_CURSORCLASS']='DictCursor'
app.config['MYSQL_HOST']='localhost'
app.config['MYSQL_USER']='root'
app.config['MYSQL_PASSWORD']=''
app.config['MYSQL_DB']='db_penerimaan siswa'
app.config['UPLOAD_FOLDER']='static/uploads'

mysql=MySQL(app)

def allowed_file(filename):
    if '.' not in filename:
        return False
    eksternal_berkas = filename.split('.')[-1].lower()
    return eksternal_berkas in ['png','jpg','jpeg','gif']

tanggal=datetime.datetime.now().strftime("%Y-%m-%d")
    
@app.route('/')
def index():
    return redirect(url_for('login_admin'))

@app.route('/pengumuman')
def pengumuman():
    if 'user_id' not in session or session.get('user_status') != 'siswa':
        return redirect(url_for('login_admin'))
    cur=mysql.connection.cursor()
    cur.execute("SELECT * FROM pendaftaran WHERE status AND id_user = %s", (session.get('user_id'),))
    siswa=cur.fetchone()
    cur.close()
    return render_template('pendaftaran/pengumuman.html', siswa=siswa)


@app.route('/siswa')
def siswa():
    cur=mysql.connection.cursor()
    cur.execute("SELECT * FROM kelas")
    kelas=cur.fetchall()
    cur.execute("SELECT * FROM pendaftaran WHERE id_user = %s", (session.get('user_id'),))
    siswa=cur.fetchone()
    cur.close()

    return render_template('pendaftaran/pendaftaran.html', kelas=kelas ,siswa=siswa)

@app.route('/status')
def status():
    if 'user_id' not in session:
        return redirect(url_for('siswa_login'))

    user_id = session['user_id']
    cursor = mysql.connection.cursor()
    cursor.execute("SELECT user.email, pendaftaran.* , kelas.nama_kelas FROM pendaftaran JOIN user ON pendaftaran.id_user = user.id_user JOIN kelas ON pendaftaran.id_kelas = kelas.id_kelas WHERE pendaftaran.id_user = %s", (user_id,))
    user = cursor.fetchone()
    cursor.close()

    return render_template('pendaftaran/status.html', user=user)

@app.route('/daftar', methods=['POST','GET'])
def daftar():
    if 'user_id' not in session:
        return redirect(url_for('siswa_login'))  # Redirect ke halaman login jika belum login
    
    if request.method == 'POST':
        nama=request.form['nama']   
        nisn=request.form['nisn']
        tempat_lahir=request.form['tempat_lahir']
        tanggal_lahir=request.form['tanggal_lahir']
        jenis_kelamin=request.form['jk']
        alamat=request.form['alamat']
        no_hp=request.form['no_hp']
        sekolah_asal=request.form['sekolah_asal']
        jurusan=request.form['jurusan']
        foto=request.files['foto']
        id_user=session.get('user_id')
        filename = None
        
  

        if foto and allowed_file(foto.filename):
            filename = f"{uuid4().hex}_{secure_filename(foto.filename)}"
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            foto.save(filepath)
            
        cur = mysql.connection.cursor()

        # cek apakah user sudah pernah mendaftar
        cur.execute("SELECT * FROM pendaftaran WHERE id_user=%s",(id_user,))
        cek = cur.fetchone()

        if cek:
            cur.close()
            return "Anda sudah mengisi formulir pendaftaran"

        # jika belum ada baru insert
        cur.execute("""
        INSERT INTO pendaftaran
        (id_user,id_kelas,nama,nisn,tempat_lahir,tanggal_lahir,sekolah_asal,tanggal,kelamin,alamat,foto,no_hp)
        VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """,(id_user,jurusan,nama,nisn,tempat_lahir,tanggal_lahir,sekolah_asal,tanggal,jenis_kelamin,alamat,filename,no_hp))

        mysql.connection.commit()
        cur.close()

        return redirect(url_for('status'))

@app.route('/login_admin', methods=['GET', 'POST'])
def login_admin():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password'].encode('utf-8')
        status = 'admin'
        cursor = mysql.connection.cursor()
        cursor.execute("SELECT * FROM user WHERE email = %s AND status = %s", (email, status))
        user = cursor.fetchone()
        cursor.close()

        if user and bcrypt.checkpw(password, user['password'].encode('utf-8')):
            session['user_id'] = user['id_user']
            session['user_email'] = user['email']
            session['user_status'] = user['status']
            return redirect(url_for('admin'))
        else:
            return "Login gagal, pastikan email dan password benar."
    return render_template('login/admin.html')

@app.route('/siswa_login', methods=['GET', 'POST'])
def siswa_login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password'].encode('utf-8')
        status = 'siswa'
        cursor = mysql.connection.cursor()
        cursor.execute("SELECT * FROM user WHERE email = %s AND status = %s", (email, status))
        user = cursor.fetchone()
        cursor.close()

        if user and bcrypt.checkpw(password, user['password'].encode('utf-8')):
            session['user_id'] = user['id_user']
            session['user_email'] = user['email']
            session['user_status'] = user['status']
            return redirect(url_for('siswa'))
        else:
            return "Login gagal, pastikan email dan password benar."
    return render_template('login/siswa.html')

@app.route('/register_admin')
def register_admin():
    nama = 'ishaq'
    password = '456'
    email = 'haq@gmail.com'
    status = 'admin'
    
    hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
    
    cursor = mysql.connection.cursor()
    cursor.execute(
        "INSERT IGNORE INTO user (nama,password,email,status) VALUES (%s,%s,%s,%s)",
        (nama, hashed.decode('utf-8'), email, status)
    )
    mysql.connection.commit()
    cursor.close()
    
    return "Seeder berhasil dijalankan"
@app.route('/register_siswa', methods=['GET', 'POST'])
def register_siswa():
    if request.method == 'POST':
        nama = request.form['nama']
        email = request.form['email']
        password = request.form['password']
        status = 'siswa'
        
        hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
        
        cursor = mysql.connection.cursor()
        cursor.execute(
            "INSERT IGNORE INTO user (nama,password,email,status) VALUES (%s,%s,%s,%s)",
            (nama, hashed.decode('utf-8'), email, status)  # <-- Perbaiki urutan parameter
        )
        mysql.connection.commit()
        cursor.close()
        
        return redirect(url_for('siswa_login'))
    
    return render_template('regis.html')  # Tampilkan form register untuk GET request

@app.route('/close')
def close():
    session.clear()
    return redirect(url_for('login_admin'))

@app.route('/profil_siswa')
def profil_siswa():
    if 'user_id' not in session:
        return redirect(url_for('siswa_login'))

    user_id = session['user_id']
    cursor = mysql.connection.cursor()
    cursor.execute("SELECT user.email, pendaftaran.* , kelas.nama_kelas FROM pendaftaran JOIN user ON pendaftaran.id_user = user.id_user JOIN kelas ON pendaftaran.id_kelas = kelas.id_kelas WHERE pendaftaran.id_user = %s", (user_id,))
    user = cursor.fetchone()
    cursor.close()

    return render_template('pendaftaran/profil_siswa.html', user=user)
@app.route('/lulus')
def lulus():
    if 'user_id' not in session:
        return redirect(url_for('siswa_login'))
    user_id = session['user_id']
    cursor = mysql.connection.cursor()
    cursor.execute("SELECT kelulusan.nilai,kelulusan.tanggal_lulus , pendaftaran.nama , pendaftaran.nisn, pendaftaran.sekolah_asal , pendaftaran.status FROM kelulusan JOIN pendaftaran ON kelulusan.id_pendaftaran = pendaftaran.id_pendaftaran WHERE pendaftaran.id_user = %s", (user_id,))
    siswa = cursor.fetchone()
    cursor.execute("SELECT kelas.nama_kelas FROM pendaftaran JOIN kelas ON pendaftaran.id_kelas = kelas.id_kelas WHERE pendaftaran.id_user = %s", (user_id,))
    kelas = cursor.fetchone()
    cursor.close()

    return render_template('pendaftaran/lulus.html', siswa=siswa, kelas=kelas)
@app.route('/admin', methods=['GET', 'POST'])
def admin():
    if 'user_id' not in session or session.get('user_status') != 'admin':
        return redirect(url_for('login_admin'))
    cur=mysql.connection.cursor()
    cur.execute("SELECT COUNT(*) AS total_pendaftar FROM pendaftaran")
    total_pendaftar = cur.fetchone()['total_pendaftar']
    
    cur.execute("SELECT COUNT(*) AS TAHUN FROM pendaftaran WHERE YEAR(tanggal) = 2026")
    total_tahun = cur.fetchone()['TAHUN']
    
    cur.execute("SELECT COUNT(*) AS kelas FROM kelas")
    total_kelas = cur.fetchone()['kelas']
    
    return render_template('admin/admin.html', total_pendaftar=total_pendaftar, total_tahun=total_tahun, total_kelas=total_kelas)


@app.route('/data_pendaftaran')
def data_pendaftaran():
    if 'user_id' not in session or session.get('user_status') != 'admin':
        return redirect(url_for('login_admin'))
    cur=mysql.connection.cursor()
    cur.execute("SELECT pendaftaran.*, kelas.nama_kelas FROM pendaftaran JOIN kelas ON pendaftaran.id_kelas = kelas.id_kelas")
    siswa=cur.fetchall()
    cur.close()
    return render_template('admin/pendaftaran.html', siswa=siswa)

@app.route('/diterima/<int:id>', methods=['POST','GET'])
def diterima(id):
    if 'user_id' not in session or session.get('user_status') != 'admin':
        return redirect(url_for('login_admin'))
    cur = mysql.connection.cursor()
    cur.execute("UPDATE pendaftaran SET status = 'selesai' WHERE id_pendaftaran = %s", (id,))
    mysql.connection.commit()
    cur.close()
    return redirect(url_for('data_pendaftaran'))

@app.route('/lulusan/<int:id>', methods=['POST','GET'])
def lulusan(id):
    if 'user_id' not in session or session.get('user_status') != 'admin':
        return redirect(url_for('login_admin'))
    
    if request.method == 'POST':
        nilai = request.form['nilai']
        tanggal_lulus = datetime.datetime.now().strftime("%Y-%m-%d")
        cur = mysql.connection.cursor()
        cur.execute("INSERT INTO kelulusan (id_pendaftaran, nilai, tanggal_lulus) VALUES (%s, %s, %s)", 
                (id, nilai, tanggal_lulus))
        cur.execute("UPDATE pendaftaran SET status = 'lulus' WHERE id_pendaftaran = %s", (id,))
        mysql.connection.commit()
        cur.close()
        
        return redirect(url_for('data_pendaftaran'))

@app.route('/tolak_pendaftaran/<int:id>', methods=['POST'])
def tolak_pendaftaran(id):
    if 'user_id' not in session or session.get('user_status') != 'admin':
        return redirect(url_for('login_admin'))
    
    cur = mysql.connection.cursor()
    cur.execute("UPDATE pendaftaran SET status = 'tolak' WHERE id_pendaftaran = %s", (id,))
    mysql.connection.commit()
    cur.close()
    
    return redirect(url_for('data_pendaftaran'))

@app.route('/data_kelas')
def data_kelas():
    if 'user_id' not in session or session.get('user_status') != 'admin':
        return redirect(url_for('login_admin'))
    cur=mysql.connection.cursor()
    cur.execute("SELECT * FROM kelas")
    kelas=cur.fetchall()
    
    
    cur.close()
    
    return render_template('admin/data_kelas.html', kelas=kelas )
@app.route('/tambah_kelas', methods=['POST','GET'])
def tambah_kelas():
    if 'user_id' not in session or session.get('user_status') != 'admin':
        return redirect(url_for('login_admin'))
    if request.method=='POST':
        kelas=request.form['kelas']
    
        cur=mysql.connection.cursor()
        cur.execute("INSERT IGNORE INTO kelas (nama_kelas) VALUES(%s)",(kelas,))
        mysql.connection.commit()
        cur.close()
        return redirect(url_for('data_kelas'))
@app.route('/edit_kelas/<int:id>', methods=['POST','GET'])
def edit_kelas(id):
    if 'user_id' not in session or session.get('user_status') != 'admin':
        return redirect(url_for('login_admin'))
    if request.method == 'POST':
        kelas=request.form['kelas1']
        cur=mysql.connection.cursor()
        cur.execute("UPDATE kelas SET nama_kelas=%s WHERE id_kelas = %s", (kelas,id))
        mysql.connection.commit()
        cur.close()
        return redirect(url_for('data_kelas'))

    
    
if __name__=='__main__':
    app.run(debug=True)