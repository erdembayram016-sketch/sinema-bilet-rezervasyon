import os
from flask import Flask, redirect, url_for, session, flash
from config import SECRET_KEY, UPLOAD_FOLDER, MAX_CONTENT_LENGTH
from db import init_db
from routes.auth import auth_bp
from routes.admin import admin_bp
from routes.musteri import musteri_bp
from routes.teknik import teknik_bp

app = Flask(__name__)
app.secret_key = SECRET_KEY
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app.register_blueprint(auth_bp)
app.register_blueprint(admin_bp)
app.register_blueprint(musteri_bp)
app.register_blueprint(teknik_bp)


@app.route('/')
def index():
    if 'user_id' in session:
        rol = session.get('rol')
        if rol == 'admin':
            return redirect(url_for('admin.admin_panel'))
        elif rol == 'teknik':
            return redirect(url_for('teknik.teknik_panel'))
        else:
            return redirect(url_for('musteri.musteri_panel'))
    return redirect(url_for('auth.login'))


@app.errorhandler(413)
def dosya_cok_buyuk(error):
    flash('Yüklenen görsel dosyası 5 MB sınırını aşmamalıdır.', 'danger')
    return redirect(url_for('admin.admin_panel'))


if __name__ == '__main__':
    init_db()
    app.run(debug=True)
