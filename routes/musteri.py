from flask import Blueprint, render_template, request, redirect, url_for, session, flash
import mysql.connector
from db import get_db_connection

musteri_bp = Blueprint('musteri', __name__, url_prefix='/musteri')


@musteri_bp.route('/')
def musteri_panel():
    if session.get('rol') != 'musteri':
        flash('Bu sayfaya erişmek için Müşteri hesabıyla giriş yapmalısınız.', 'danger')
        return redirect(url_for('auth.login'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT s.id, f.ad AS film_adi, f.tur, f.sure_dk, f.afis, sa.salon_adi, sa.kapasite,
               sa.durum AS salon_durum, s.tarih, s.saat, s.fiyat,
               (sa.kapasite - (SELECT COUNT(*) FROM rezervasyonlar r WHERE r.seans_id = s.id)) AS bos_koltuk
        FROM seanslar s
        JOIN filmler f ON s.film_id = f.id
        JOIN salonlar sa ON s.salon_id = sa.id
        ORDER BY s.tarih ASC, s.saat ASC
    """)
    seanslar = cursor.fetchall()

    cursor.execute("""
        SELECT r.id, f.ad AS film_adi, sa.salon_adi, s.tarih, s.saat, s.fiyat, r.koltuk_no
        FROM rezervasyonlar r
        JOIN seanslar s ON r.seans_id = s.id
        JOIN filmler f ON s.film_id = f.id
        JOIN salonlar sa ON s.salon_id = sa.id
        WHERE r.kullanici_id = %s
        ORDER BY r.rezervasyon_zamani DESC
    """, (session['user_id'],))
    biletlerim = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        'musteri.html',
        ad_soyad=session.get('ad_soyad'),
        seanslar=seanslar,
        biletlerim=biletlerim
    )


@musteri_bp.route('/koltuk_sec/<int:seans_id>')
def koltuk_sec(seans_id):
    if session.get('rol') != 'musteri':
        return redirect(url_for('auth.login'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT s.id, f.ad AS film_adi, f.tur, f.sure_dk, f.afis, sa.salon_adi, sa.kapasite,
               sa.durum AS salon_durum, s.tarih, s.saat, s.fiyat
        FROM seanslar s
        JOIN filmler f ON s.film_id = f.id
        JOIN salonlar sa ON s.salon_id = sa.id
        WHERE s.id = %s
    """, (seans_id,))
    seans = cursor.fetchone()

    if not seans or seans['salon_durum'] == 'Bakımda':
        cursor.close()
        conn.close()
        flash('Bu seans bulunamadı veya salon şu anda bakımda.', 'danger')
        return redirect(url_for('musteri.musteri_panel'))

    cursor.execute("SELECT koltuk_no FROM rezervasyonlar WHERE seans_id = %s", (seans_id,))
    dolu_koltuklar = [row['koltuk_no'] for row in cursor.fetchall()]

    cursor.close()
    conn.close()

    harfler = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    koltuk_listesi = []
    for i in range(seans['kapasite']):
        sira = harfler[i // 6]
        numara = (i % 6) + 1
        koltuk_listesi.append(f"{sira}{numara}")

    return render_template(
        'koltuk_sec.html',
        ad_soyad=session.get('ad_soyad'),
        seans=seans,
        koltuk_listesi=koltuk_listesi,
        dolu_koltuklar=dolu_koltuklar
    )


@musteri_bp.route('/rezerve_et/<int:seans_id>', methods=['POST'])
def rezerve_et(seans_id):
    if session.get('rol') != 'musteri':
        return redirect(url_for('auth.login'))

    secilen_koltuklar = request.form.getlist('koltuklar')
    if not secilen_koltuklar:
        flash('Lütfen en az bir koltuk seçiniz!', 'danger')
        return redirect(url_for('musteri.koltuk_sec', seans_id=seans_id))

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        for koltuk in secilen_koltuklar:
            cursor.execute(
                "INSERT INTO rezervasyonlar (seans_id, kullanici_id, koltuk_no) VALUES (%s, %s, %s)",
                (seans_id, session['user_id'], koltuk)
            )
        conn.commit()
        flash(f"Biletiniz oluşturuldu! Seçilen koltuklar: {', '.join(secilen_koltuklar)}", 'success')
    except mysql.connector.IntegrityError:
        conn.rollback()
        flash('Seçtiğiniz koltuklardan biri az önce başka bir kullanıcı tarafından alındı, lütfen tekrar deneyin.', 'danger')
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for('musteri.musteri_panel'))


@musteri_bp.route('/bilet_iptal/<int:rezervasyon_id>', methods=['POST'])
def bilet_iptal(rezervasyon_id):
    if session.get('rol') != 'musteri':
        return redirect(url_for('auth.login'))

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM rezervasyonlar WHERE id = %s AND kullanici_id = %s",
        (rezervasyon_id, session['user_id'])
    )
    conn.commit()
    cursor.close()
    conn.close()

    flash('Bilet rezervasyonunuz iptal edildi.', 'info')
    return redirect(url_for('musteri.musteri_panel'))
