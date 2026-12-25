from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from db import get_db_connection

teknik_bp = Blueprint('teknik', __name__, url_prefix='/teknik')


@teknik_bp.route('/')
def teknik_panel():
    if session.get('rol') != 'teknik':
        flash('Bu sayfaya erişmek için Teknik Eleman yetkisi gereklidir.', 'danger')
        return redirect(url_for('auth.login'))

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM salonlar ORDER BY id ASC")
    salonlar = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template('teknik.html', ad_soyad=session.get('ad_soyad'), salonlar=salonlar)


@teknik_bp.route('/guncelle/<int:salon_id>', methods=['POST'])
def teknik_guncelle(salon_id):
    if session.get('rol') != 'teknik':
        return redirect(url_for('auth.login'))

    durum = request.form.get('durum', 'Aktif')
    teknik_not = request.form.get('teknik_not', '').strip()

    if durum not in ('Aktif', 'Bakımda'):
        durum = 'Aktif'

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE salonlar SET durum = %s, teknik_not = %s WHERE id = %s",
        (durum, teknik_not, salon_id)
    )
    conn.commit()
    cursor.close()
    conn.close()

    flash('Salon teknik durumu güncellendi.', 'success')
    return redirect(url_for('teknik.teknik_panel'))
