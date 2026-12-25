from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from db import get_db_connection

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        ad = request.form.get('ad', '').strip()
        soyad = request.form.get('soyad', '').strip()
        kullanici_adi = request.form.get('kullanici_adi', '').strip()
        sifre = request.form.get('sifre', '').strip()

        if not (ad and soyad and kullanici_adi and sifre):
            flash('Lütfen tüm alanları doldurun.', 'danger')
            return redirect(url_for('auth.register'))

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT id FROM kullanicilar WHERE kullanici_adi = %s", (kullanici_adi,))
        mevcut = cursor.fetchone()

        if mevcut:
            cursor.close()
            conn.close()
            flash('Bu kullanıcı adı zaten alınmış, lütfen başka bir ad deneyin.', 'danger')
            return redirect(url_for('auth.register'))

        # Kayıt ekranından gelen herkes sadece 'musteri' rolüyle kaydedilir
        cursor.execute(
            "INSERT INTO kullanicilar (ad, soyad, kullanici_adi, sifre, rol) VALUES (%s, %s, %s, %s, 'musteri')",
            (ad, soyad, kullanici_adi, sifre)
        )
        conn.commit()
        cursor.close()
        conn.close()

        flash('Müşteri kaydınız başarıyla oluşturuldu! Şimdi giriş yapabilirsiniz.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('register.html')


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        kullanici_adi = request.form.get('kullanici_adi', '').strip()
        sifre = request.form.get('sifre', '').strip()

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM kullanicilar WHERE kullanici_adi = %s", (kullanici_adi,))
        user = cursor.fetchone()
        cursor.close()
        conn.close()

        # Büyük/küçük harfe duyarlı şifre kontrolü
        if user and user['sifre'] == sifre:
            session['user_id'] = user['id']
            session['ad_soyad'] = f"{user['ad']} {user['soyad']}"
            session['rol'] = user['rol']

            if user['rol'] == 'admin':
                return redirect(url_for('admin.admin_panel'))
            elif user['rol'] == 'teknik':
                return redirect(url_for('teknik.teknik_panel'))
            else:
                return redirect(url_for('musteri.musteri_panel'))
        else:
            flash('Kullanıcı adı veya şifre hatalı!', 'danger')
            return redirect(url_for('auth.login'))

    return render_template('login.html')


@auth_bp.route('/logout')
def logout():
    session.clear()
    flash('Oturumunuz güvenli bir şekilde kapatıldı.', 'info')
    return redirect(url_for('auth.login'))
