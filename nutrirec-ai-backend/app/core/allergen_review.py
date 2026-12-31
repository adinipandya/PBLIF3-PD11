"""Validasi struktural bukti, bukan autentikasi identitas atau keputusan ahli."""

import json
from datetime import date, datetime

PERINGATAN = (
    "Informasi alergen didasarkan pada data bahan yang tersedia. Komposisi dapat "
    "berbeda dan terdapat risiko kontaminasi silang. Sistem tidak menjamin makanan bebas alergen."
)
PERINGATAN_DEMO = (
    "MODE DEMO: tanpa pilihan alergi, menu yang belum diverifikasi "
    "oleh pihak kompeten dapat tampil. " + PERINGATAN
)
BELUM = "Belum diverifikasi"
PESAN_KOSONG = (
    "Tidak ditemukan rekomendasi yang memenuhi preferensi dan batasan alergen Anda "
    "berdasarkan data yang tersedia."
)


# Pasangan Excel saja (ALLERGEN_REVIEW_SHEET.csv). Jangan izinkan deklarasi
# negatif untuk risiko ini sebelum rekonsiliasi disetujui pihak kompeten.
RISIKO_TERBUKA = {
    5: {8}, 7: {2, 4, 8}, 8: {2}, 9: {1}, 10: {2}, 12: {2}, 16: {8}, 20: {2},
}


# Sinyal gluten menahan deklarasi negatif gandum tanpa menyamakan keduanya.
INDIKASI_TAMBAHAN = {1: {7}, 5: {1}, 6: {7}, 12: {7}, 17: {7, 9}}


def _teks_valid(nilai):
    return isinstance(nilai, str) and bool(nilai.strip()) and nilai.strip().casefold() not in {
        "-", "n/a", "admin", "system", "ai", "chatgpt", "github copilot", "copilot"
    }


def kategori_ditinjau(relasi, versi):
    """None: bukti tidak lengkap. Set kosong: hanya keberadaan bahan disetujui."""
    if relasi.status_verifikasi != "Terverifikasi" or not versi:
        return None
    if getattr(relasi, "ruang_lingkup", "ahli") == "pengelola":
        return None
    if len(versi) > 50:
        return None
    waktu = relasi.waktu_verifikasi
    if not isinstance(waktu, datetime) or waktu.tzinfo or waktu > datetime.now():
        return None
    if not _teks_valid(relasi.id_pengelola) or not _teks_valid(relasi.bahan_penyebab):
        return None
    if not _teks_valid(relasi.sumber_bukti) or not _teks_valid(relasi.catatan_verifikasi):
        return None
    try:
        bukti = json.loads(relasi.catatan_verifikasi or "")
    except (ValueError, TypeError):
        return None
    if (not isinstance(bukti, dict) or bukti.get("versi_dataset") != versi
            or bukti.get("ruang_lingkup", bukti.get("review_scope", "ahli")) != "ahli"):
        return None
    if bukti.get("keputusan") != "Disetujui" or bukti.get("konflik_selesai") is not True:
        return None
    try:
        if date.fromisoformat(bukti["akses_tanggal"]) > waktu.date():
            return None
    except (KeyError, ValueError, TypeError):
        return None
    for key in ("sumber_id", "kualifikasi", "bukti_komposisi", "catatan", "bukti_persetujuan"):
        if not _teks_valid(bukti.get(key)):
            return None
    cakupan = bukti.get("bahan_ditinjau")
    if not isinstance(cakupan, list) or any(type(i) is not int or i not in range(1, 12) for i in cakupan):
        return None
    if len(cakupan) != len(set(cakupan)) or relasi.id_alergen not in cakupan:
        return None
    # Bukti keberadaan satu bahan tidak membuktikan ketiadaan bahan lain.
    ids = bukti.get("id_dinyatakan_tidak_ada", [])
    if not isinstance(ids, list) or any(type(i) is not int or i <= 0 for i in ids):
        return None
    if (set(ids) | {relasi.id_alergen}) & RISIKO_TERBUKA.get(relasi.id_makanan, set()):
        return None
    if len(set(ids)) != len(ids) or relasi.id_alergen in ids:
        return None
    if not set(ids) <= set(cakupan) or set(ids) & INDIKASI_TAMBAHAN.get(relasi.id_makanan, set()):
        return None
    if ids and (bukti.get("kontaminasi_silang_ditinjau") is not True
                or bukti.get("status_kontaminasi") != "Risiko terkendali"):
        return None
    return set(ids)
