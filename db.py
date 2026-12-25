import mysql.connector
from config import DB_CONFIG, DEFAULT_ADMIN


def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)


def init_db():
    """Eksik afis sütununu ekler ve admin/admin1234 hesabını hazır tutar."""
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    try:
        # 1. filmler tablosunda afis sütunu yoksa ekle
        cursor.execute("SHOW COLUMNS FROM filmler LIKE 'afis'")
        if not cursor.fetchone():
            cursor.execute("ALTER TABLE filmler ADD COLUMN afis VARCHAR(255) DEFAULT NULL")

        # 2. Sabit admin / admin1234 hesabını oluştur veya güncelle
        cursor.execute(
            "SELECT id FROM kullanicilar WHERE kullanici_adi = %s",
            (DEFAULT_ADMIN['kullanici_adi'],)
        )
        if cursor.fetchone():
            cursor.execute(
                "UPDATE kullanicilar SET sifre = %s, rol = 'admin' WHERE kullanici_adi = %s",
                (DEFAULT_ADMIN['sifre'], DEFAULT_ADMIN['kullanici_adi'])
            )
        else:
            cursor.execute(
                "INSERT INTO kullanicilar (ad, soyad, kullanici_adi, sifre, rol) VALUES (%s, %s, %s, %s, 'admin')",
                (
                    DEFAULT_ADMIN['ad'],
                    DEFAULT_ADMIN['soyad'],
                    DEFAULT_ADMIN['kullanici_adi'],
                    DEFAULT_ADMIN['sifre']
                )
            )
        conn.commit()
    finally:
        cursor.close()
        conn.close()
