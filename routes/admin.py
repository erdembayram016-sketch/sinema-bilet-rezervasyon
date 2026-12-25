import os
import uuid
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from config import UPLOAD_FOLDER, ALLOWED_EXTENSIONS
from db import get_db_connection

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')


def dosya_gecerli_mi(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@admin_bp.route('/')
def admin_panel():
    if session.get('rol') != 'admin':
        flash('Bu sayfaya erişmek için Admin yetkisi gereklidir.', 'danger')
        return redirect(url_for('auth.login'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM salonlar ORDER BY id DESC")
    salonlar = cursor.fetchall()

    cursor.execute("SELECT * FROM filmler ORDER BY id DESC")
    filmler = cursor.fetchall()

    cursor.execute("""
        SELECT s.id, f.ad AS film_adi, sa.salon_adi, sa.durum AS salon_durum, s.tarih, s.saat, s.fiyat
        FROM seanslar s
        JOIN filmler f ON s.film_id = f.id
        JOIN salonlar sa ON s.salon_id = sa.id
        ORDER BY s.tarih ASC, s.saat ASC
    """)
    seanslar = cursor.fetchall()

    cursor.execute("""
        SELECT id, ad, soyad, kullanici_adi
        FROM kullanicilar
        WHERE rol = 'teknik'
        ORDER BY id DESC
    """)
    teknisyenler = cursor.fetchall()

    cursor.execute("""
        SELECT k.ad, k.soyad, f.ad AS film_adi, sa.salon_adi, s.tarih, s.saat,
               GROUP_CONCAT(r.koltuk_no ORDER BY r.koltuk_no ASC SEPARATOR ',') AS koltuklar,
               COUNT(r.id) AS bilet_adedi,
               SUM(s.fiyat) AS toplam_tutar,
               MAX(r.rezervasyon_zamani) AS son_islem
        FROM rezervasyonlar r
        JOIN kullanicilar k ON r.kullanici_id = k.id
        JOIN seanslar s ON r.seans_id = s.id
        JOIN filmler f ON s.film_id = f.id
        JOIN salonlar sa ON s.salon_id = sa.id
        GROUP BY k.id, s.id, k.ad, k.soyad, f.ad, sa.salon_adi, s.tarih, s.saat
        ORDER BY son_islem DESC
    """)
    rezervasyonlar = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        'admin.html',
        ad_soyad=session.get('ad_soyad'),
        salonlar=salonlar,
        filmler=filmler,
        seanslar=seanslar,
        teknisyenler=teknisyenler,
        rezervasyonlar=rezervasyonlar
    )


@admin_bp.route('/salon_ekle', methods=['POST'])
def salon_ekle():
    if session.get('rol') != 'admin':
        return redirect(url_for('auth.login'))

    salon_adi = request.form.get('salon_adi', '').strip()
    kapasite = int(request.form.get('kapasite', 24) or 24)

    if salon_adi and kapasite > 0:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("INSERT INTO salonlar (salon_adi, kapasite) VALUES (%s, %s)", (salon_adi, kapasite))
        conn.commit()
        cursor.close()
        conn.close()
        flash('Yeni salon başarıyla eklendi.', 'success')

    return redirect(url_for('admin.admin_panel'))


@admin_bp.route('/salon_sil/<int:salon_id>', methods=['POST'])
def salon_sil(salon_id):
    if session.get('rol') != 'admin':
        return redirect(url_for('auth.login'))

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM salonlar WHERE id = %s", (salon_id,))
    conn.commit()
    cursor.close()
    conn.close()
    flash('Salon sistemden silindi.', 'info')
    return redirect(url_for('admin.admin_panel'))


@admin_bp.route('/film_ekle', methods=['POST'])
def film_ekle():
    if session.get('rol') != 'admin':
        return redirect(url_for('auth.login'))

    ad = request.form.get('ad', '').strip()
    tur = request.form.get('tur', '').strip()
    sure_dk = int(request.form.get('sure_dk', 120) or 0)

    if not (ad and tur and sure_dk > 0):
        flash('Lütfen film bilgilerini eksiksiz ve geçerli girin.', 'danger')
        return redirect(url_for('admin.admin_panel'))

    afis_dosya = request.files.get('afis')
    kayitli_afis = None

    if afis_dosya and afis_dosya.filename:
        if dosya_gecerli_mi(afis_dosya.filename):
            os.makedirs(UPLOAD_FOLDER, exist_ok=True)
            uzanti = afis_dosya.filename.rsplit('.', 1)[1].lower()
            kayitli_afis = f"{uuid.uuid4().hex}.{uzanti}"
            afis_dosya.save(os.path.join(UPLOAD_FOLDER, kayitli_afis))
        else:
            flash('Sadece PNG, JPG, JPEG, WEBP veya GIF formatında görsel yükleyebilirsiniz.', 'danger')
            return redirect(url_for('admin.admin_panel'))

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO filmler (ad, tur, sure_dk, afis) VALUES (%s, %s, %s, %s)",
        (ad, tur, sure_dk, kayitli_afis)
    )
    conn.commit()
    cursor.close()
    conn.close()

    if kayitli_afis:
        flash('Yeni film görseliyle birlikte vizyon listesine eklendi.', 'success')
    else:
        flash('Yeni film vizyon listesine eklendi.', 'success')

    return redirect(url_for('admin.admin_panel'))


@admin_bp.route('/film_sil/<int:film_id>', methods=['POST'])
def film_sil(film_id):
    if session.get('rol') != 'admin':
        return redirect(url_for('auth.login'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT afis FROM filmler WHERE id = %s", (film_id,))
    film = cursor.fetchone()

    cursor.execute("DELETE FROM filmler WHERE id = %s", (film_id,))
    conn.commit()
    cursor.close()
    conn.close()

    # Filme ait görsel dosyası varsa uploads klasöründen de temizle
    if film and film.get('afis'):
        dosya_yolu = os.path.join(UPLOAD_FOLDER, os.path.basename(film['afis']))
        if os.path.exists(dosya_yolu):
            os.remove(dosya_yolu)

    flash('Film sistemden kaldırıldı.', 'info')
    return redirect(url_for('admin.admin_panel'))


@admin_bp.route('/seans_ekle', methods=['POST'])
def seans_ekle():
    if session.get('rol') != 'admin':
        return redirect(url_for('auth.login'))

    film_id = request.form.get('film_id')
    salon_id = request.form.get('salon_id')
    tarih = request.form.get('tarih')
    saat = request.form.get('saat')
    fiyat = request.form.get('fiyat', 150.00)

    if film_id and salon_id and tarih and saat:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO seanslar (film_id, salon_id, tarih, saat, fiyat) VALUES (%s, %s, %s, %s, %s)",
            (int(film_id), int(salon_id), tarih, saat, float(fiyat))
        )
        conn.commit()
        cursor.close()
        conn.close()
        flash('Yeni seans başarıyla oluşturuldu.', 'success')

    return redirect(url_for('admin.admin_panel'))


@admin_bp.route('/seans_sil/<int:seans_id>', methods=['POST'])
def seans_sil(seans_id):
    if session.get('rol') != 'admin':
        return redirect(url_for('auth.login'))

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM seanslar WHERE id = %s", (seans_id,))
    conn.commit()
    cursor.close()
    conn.close()
    flash('Seans iptal edildi ve silindi.', 'info')
    return redirect(url_for('admin.admin_panel'))


@admin_bp.route('/teknisyen_ekle', methods=['POST'])
def teknisyen_ekle():
    if session.get('rol') != 'admin':
        return redirect(url_for('auth.login'))

    ad = request.form.get('ad', '').strip()
    soyad = request.form.get('soyad', '').strip()
    kullanici_adi = request.form.get('kullanici_adi', '').strip()
    sifre = request.form.get('sifre', '').strip()

    if not (ad and soyad and kullanici_adi and sifre):
        flash('Lütfen teknisyen bilgilerinin tamamını doldurun.', 'danger')
        return redirect(url_for('admin.admin_panel'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT id FROM kullanicilar WHERE kullanici_adi = %s", (kullanici_adi,))
    mevcut = cursor.fetchone()

    if mevcut:
        cursor.close()
        conn.close()
        flash('Bu kullanıcı adı zaten kayıtlı, farklı bir kullanıcı adı belirleyin.', 'danger')
        return redirect(url_for('admin.admin_panel'))

    cursor.execute(
        "INSERT INTO kullanicilar (ad, soyad, kullanici_adi, sifre, rol) VALUES (%s, %s, %s, %s, 'teknik')",
        (ad, soyad, kullanici_adi, sifre)
    )
    conn.commit()
    cursor.close()
    conn.close()

    flash('Yeni teknisyen hesabı başarıyla oluşturuldu.', 'success')
    return redirect(url_for('admin.admin_panel'))


@admin_bp.route('/teknisyen_sil/<int:kullanici_id>', methods=['POST'])
def teknisyen_sil(kullanici_id):
    if session.get('rol') != 'admin':
        return redirect(url_for('auth.login'))

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM kullanicilar WHERE id = %s AND rol = 'teknik'", (kullanici_id,))
    conn.commit()
    cursor.close()
    conn.close()

    flash('Teknisyen hesabı sistemden silindi.', 'info')
    return redirect(url_for('admin.admin_panel'))
