#!/usr/bin/env python3
"""
Collatz Avcısı
==============

2^71'den başlayarak sayıları sırayla Collatz kuralıyla dener.
1'e ulaşmayan bir sayı (döngü) ya da sıra dışı davranan bir sayı bulursa
e-posta gönderir.

Neden 2^71'den başlıyor?
    2^71'in altındaki her sayı daha önce bilgisayarla denendi (D. Barina, 2025).

Neden her sayıyı sonuna kadar takip etmiyor?
    Sayıları küçükten büyüğe deniyoruz. n'den küçük her sayının 1'e ulaştığı
    zaten biliniyor. Bu yüzden n'nin yolu n'nin altına indiği anda, oradan
    1'e ulaşacağı da kesinleşir. Yolu sonuna kadar takip etmek gerekmez.

Neden bazı sayıları atlıyor?
    Çift sayılar, 4k+1 biçimindekiler ve daha birçok sayı grubunun ilk birkaç
    adımda kendisinden küçük bir sayıya indiği kanıtlanmış durumda (eleme,
    aşağıdaki `eleme_tablosu`). Bu gruplar denenmeden geçiliyor; geriye
    sayıların yaklaşık %3'ü kalıyor.

Ayarlar (ayarlar.json dosyası ya da aynı adlı ortam değişkenleri):
    COLLATZ_ALICI     Bildirimlerin gideceği e-posta adresi
    COLLATZ_SMTP_KULLANICI   Gönderen Gmail adresi
    COLLATZ_SMTP_SIFRE       Gmail "uygulama şifresi" (normal şifre değil)
    COLLATZ_SMTP_SUNUCU      Varsayılan: smtp.gmail.com
    COLLATZ_SMTP_PORT        Varsayılan: 587

Kullanım:
    python3 collatz_avcisi.py                 # aramayı başlat / kaldığı yerden devam et
    python3 collatz_avcisi.py --eposta-testi  # ayarları denemek için test e-postası gönder
    python3 collatz_avcisi.py --oz-test       # programın doğru çalıştığını kontrol et
"""

import argparse
import json
import os
import smtplib
import sys
import time
from email.message import EmailMessage
from pathlib import Path

DOGRULANMIS_SINIR = 2**71        # Bunun altı daha önce denendi (Barina, 2025)
ELEME_BITI = 16                  # mod 2^16 eleme tablosu
BLOK = 1 << ELEME_BITI
ADIM_SINIRI = 100_000            # Bu kadar adımda n'nin altına inmeyen sayı "sıra dışı"
DONGU_ARAMA_SINIRI = 50_000_000  # Sıra dışı sayıda döngü aramak için adım sınırı
KAYIT_ARALIGI = 60               # saniye: ilerleme kaydı ve ekrana yazma

KLASOR = Path(__file__).resolve().parent
DURUM_DOSYASI = KLASOR / "collatz_durum.json"
BULGU_DOSYASI = KLASOR / "collatz_bulgular.txt"
AYAR_DOSYASI = KLASOR / "ayarlar.json"


# --------------------------------------------------------------------------
# Eleme tablosu
# --------------------------------------------------------------------------
def eleme_tablosu(k):
    """mod 2^k'da, ilk k adımda kendisinden küçük bir sayıya inmesi
    KANITLANAMAYAN kalanları döndürür. Yalnızca bunların denenmesi gerekir.

    n = 2^k * a + r için ilk k adımın tek/çift sırası yalnızca r'ye bağlıdır.
    j adım sonra değer (3^t * n + c) / 2^j olur. 3^t < 2^j ise ve n yeterince
    büyükse (n >= 2^71 için fazlasıyla yeterli) bu değer n'den küçüktür.
    """
    kalanlar = []
    for r in range(1 << k):
        x, t, dustu = r, 0, False
        for j in range(1, k + 1):
            if x & 1:
                x = (3 * x + 1) >> 1
                t += 1
            else:
                x >>= 1
            if 3**t < 2**j:
                dustu = True
                break
        if not dustu:
            kalanlar.append(r)
    return kalanlar


# --------------------------------------------------------------------------
# Tek bir sayıyı deneme
# --------------------------------------------------------------------------
def dene(n):
    """n'nin yolu n'nin altına inerse None döndürür (normal durum).
    ADIM_SINIRI içinde inmezse atılan adım sayısını döndürür (sıra dışı)."""
    x = n
    adim = 0
    while x >= n:
        if x & 1:
            x = (3 * x + 1) >> 1
        else:
            x >>= 1
        adim += 1
        if adim > ADIM_SINIRI:
            return adim
    return None


def collatz_sonraki(x):
    return (3 * x + 1) >> 1 if x & 1 else x >> 1


def dongu_ara(n, sinir=DONGU_ARAMA_SINIRI, sonraki=collatz_sonraki):
    """Brent algoritmasıyla n'den başlayan yolda döngü arar.
    Dönüş: ('bir', adim) 1'e ulaştıysa,
           ('dongu', uzunluk, en_kucuk) 1'i içermeyen döngü bulduysa,
           ('bilinmiyor', adim) sınır aşıldıysa."""
    guc = uzunluk = 1
    kaplumbaga = n
    tavsan = sonraki(n)
    adim = 1
    while kaplumbaga != tavsan:
        if tavsan == 1:
            return ("bir", adim)
        if guc == uzunluk:
            kaplumbaga = tavsan
            guc *= 2
            uzunluk = 0
        tavsan = sonraki(tavsan)
        uzunluk += 1
        adim += 1
        if adim > sinir:
            return ("bilinmiyor", adim)
    if tavsan in (1, 2):
        return ("bir", adim)
    # Döngüdeki en küçük sayıyı bul
    en_kucuk, x = tavsan, sonraki(tavsan)
    while x != tavsan:
        en_kucuk = min(en_kucuk, x)
        x = sonraki(x)
    return ("dongu", uzunluk, en_kucuk)


# --------------------------------------------------------------------------
# E-posta
# --------------------------------------------------------------------------
def ayar(ad, varsayilan=None):
    """Önce ortam değişkenine, sonra ayarlar.json dosyasına bakar."""
    if os.environ.get(ad):
        return os.environ[ad]
    if AYAR_DOSYASI.exists():
        return json.loads(AYAR_DOSYASI.read_text(encoding="utf-8")).get(ad, varsayilan)
    return varsayilan


def eposta_gonder(konu, metin):
    alici = ayar("COLLATZ_ALICI")
    kullanici = ayar("COLLATZ_SMTP_KULLANICI")
    sifre = ayar("COLLATZ_SMTP_SIFRE")
    sunucu = ayar("COLLATZ_SMTP_SUNUCU", "smtp.gmail.com")
    port = int(ayar("COLLATZ_SMTP_PORT", "587"))
    if not (alici and kullanici and sifre):
        print("!! E-posta ayarları eksik (ayarlar.json), e-posta gönderilemedi. "
              "Bulgular yine de collatz_bulgular.txt dosyasına yazılır.", file=sys.stderr)
        return False
    mesaj = EmailMessage()
    mesaj["Subject"] = konu
    mesaj["From"] = kullanici
    mesaj["To"] = alici
    mesaj.set_content(metin)
    for deneme in range(5):
        try:
            with smtplib.SMTP(sunucu, port, timeout=30) as s:
                s.starttls()
                s.login(kullanici, sifre)
                s.send_message(mesaj)
            print(f"E-posta gönderildi: {konu}")
            return True
        except Exception as hata:  # ağ kesintisi vb.
            print(f"!! E-posta gönderilemedi ({hata}), tekrar denenecek...",
                  file=sys.stderr)
            time.sleep(30 * (deneme + 1))
    return False


def bulgu_bildir(konu, metin):
    with open(BULGU_DOSYASI, "a", encoding="utf-8") as f:
        f.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {konu}\n{metin}\n\n")
    print("\n" + "=" * 60 + f"\n{konu}\n{metin}\n" + "=" * 60 + "\n")
    eposta_gonder(konu, metin)


def sira_disi_incele(n, adim):
    sonuc = dongu_ara(n)
    if sonuc[0] == "dongu":
        bulgu_bildir(
            "COLLATZ: 1'e ULAŞMAYAN SAYI BULUNDU (DÖNGÜ)!",
            f"Başlangıç sayısı: {n}\n"
            f"Döngü uzunluğu: {sonuc[1]}\n"
            f"Döngüdeki en küçük sayı: {sonuc[2]}\n\n"
            "Bu sayı 1'e ulaşmadan kendi içinde dönüyor. Doğruysa Collatz "
            "sanısı YANLIŞ demektir. Bir matematikçiye ve bağımsız bir "
            "programa doğrulat.")
    elif sonuc[0] == "bilinmiyor":
        bulgu_bildir(
            "COLLATZ: Sıra dışı sayı bulundu (inceleme gerekli)",
            f"Sayı: {n}\n"
            f"{sonuc[1]:,} adım boyunca ne 1'e ulaştı ne de bir döngüye girdi.\n\n"
            "Bu bir kanıt DEĞİL: sayı sadece çok uzun sürüyor olabilir. "
            "Ama şimdiye kadar bilinen her sayıdan çok daha uzun sürdüğü "
            "için incelemeye değer.")
    else:
        bulgu_bildir(
            "COLLATZ: Rekor uzunlukta sayı (1'e ulaştı)",
            f"Sayı: {n}\n"
            f"Kendisinden küçük bir sayıya inmesi {adim:,} adımdan uzun sürdü, "
            f"ama sonunda 1'e ulaştı (toplam {sonuc[1]:,} adım).\n"
            "Collatz'a aykırı değil, sadece ilginç bir rekor adayı.")


# --------------------------------------------------------------------------
# Durum kaydı
# --------------------------------------------------------------------------
def durum_oku():
    if DURUM_DOSYASI.exists():
        d = json.loads(DURUM_DOSYASI.read_text())
        return int(d["sonraki_blok"]), int(d.get("denenen", 0))
    return DOGRULANMIS_SINIR, 0


def durum_yaz(sonraki_blok, denenen):
    gecici = DURUM_DOSYASI.with_suffix(".tmp")
    gecici.write_text(json.dumps({
        "sonraki_blok": str(sonraki_blok),
        "denenen": denenen,
        "guncelleme": time.strftime("%Y-%m-%d %H:%M:%S"),
    }, indent=2))
    gecici.replace(DURUM_DOSYASI)


# --------------------------------------------------------------------------
# Ana döngü
# --------------------------------------------------------------------------
def ara():
    kalanlar = eleme_tablosu(ELEME_BITI)
    taban, denenen = durum_oku()
    assert taban % BLOK == 0 and taban >= DOGRULANMIS_SINIR

    print(f"Collatz Avcısı başladı.")
    print(f"Eleme: her {BLOK:,} sayıdan yalnızca {len(kalanlar):,} tanesi denenecek "
          f"(%{100 * len(kalanlar) / BLOK:.1f}).")
    print(f"Başlangıç: 2^71 + {taban - DOGRULANMIS_SINIR:,}")
    print("Durdurmak için Ctrl+C. Tekrar çalıştırınca kaldığı yerden devam eder.\n")

    son_kayit = baslangic = time.time()
    oturum_baslangic_taban = taban
    try:
        while True:
            for r in kalanlar:
                n = taban + r
                adim = dene(n)
                if adim is not None:
                    sira_disi_incele(n, adim)
            taban += BLOK
            denenen += BLOK
            simdi = time.time()
            if simdi - son_kayit >= KAYIT_ARALIGI:
                durum_yaz(taban, denenen)
                son_kayit = simdi
                hiz = (taban - oturum_baslangic_taban) / (simdi - baslangic)
                print(f"[{time.strftime('%H:%M:%S')}] 2^71 + {taban - DOGRULANMIS_SINIR:,}"
                      f" sayısına kadar denendi | hız: {hiz:,.0f} sayı/sn")
    except KeyboardInterrupt:
        durum_yaz(taban, denenen)
        print(f"\nDurduruldu. Kaldığı yer kaydedildi: 2^71 + {taban - DOGRULANMIS_SINIR:,}")


# --------------------------------------------------------------------------
# Öz test
# --------------------------------------------------------------------------
def oz_test():
    print("1) Eleme tablosu kontrol ediliyor...")
    kalanlar = set(eleme_tablosu(ELEME_BITI))
    # Elenen sınıflardaki büyük sayılar gerçekten kendisinden küçüğe iniyor mu?
    taban = 2**71
    for r in range(0, BLOK, 7):
        if r not in kalanlar:
            n = taban + r
            x = n
            for _ in range(ELEME_BITI):
                x = collatz_sonraki(x)
                if x < n:
                    break
            assert x < n, f"Eleme hatası: {n}"
    print(f"   Tamam ({len(kalanlar)} kalan / {BLOK})")

    print("2) Bilinen sayılar kontrol ediliyor...")
    assert dongu_ara(27)[0] == "bir"
    assert dongu_ara(837799)[0] == "bir"
    # Collatz'ın 3n-1 versiyonunda bilinen döngü var (5 -> 7 -> 10 -> 5):
    # döngü bulucunun çalıştığını bununla deniyoruz.
    sonuc = dongu_ara(5, sonraki=lambda x: (3 * x - 1) >> 1 if x & 1 else x >> 1)
    assert sonuc[0] == "dongu" and sonuc[2] == 5, sonuc
    print("   Tamam (27 ve 837799 1'e ulaşıyor; döngü bulucu 3n-1 kuralındaki "
          "5 -> 7 -> 10 -> 5 döngüsünü yakaladı)")

    print("3) 2^71 civarında kısa bir deneme yapılıyor...")
    t = time.time()
    adet = 0
    for b in range(2**71, 2**71 + 20 * BLOK, BLOK):
        for r in kalanlar:
            assert dene(b + r) is None
        adet += BLOK
    sure = time.time() - t
    print(f"   Tamam ({adet:,} sayı {sure:.1f} sn'de, ~{adet / sure:,.0f} sayı/sn)")
    print("\nTüm testler geçti.")


def main():
    p = argparse.ArgumentParser(description="Collatz Avcısı")
    p.add_argument("--eposta-testi", action="store_true",
                   help="Ayarları denemek için test e-postası gönder")
    p.add_argument("--oz-test", action="store_true",
                   help="Programın doğru çalıştığını kontrol et")
    a = p.parse_args()
    if a.oz_test:
        oz_test()
    elif a.eposta_testi:
        ok = eposta_gonder("Collatz Avcısı: test e-postası",
                           "Ayarlar doğru. Bir bulgu olursa bu adrese e-posta gelecek.")
        sys.exit(0 if ok else 1)
    else:
        ara()


if __name__ == "__main__":
    main()
