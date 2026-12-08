# Collatz Avcısı

Collatz sanısına aykırı bir sayı arayan ve bulursa e-posta gönderen program.

**Kural:** Sayı çiftse ikiye böl, tekse 3 ile çarpıp 1 ekle.
**Soru:** Her sayı sonunda 1'e ulaşır mı? (1937'den beri çözülemedi.)

## Ne yapıyor?

- **2⁷¹'den başlıyor.** Bunun altındaki her sayı zaten denendi (D. Barina, 2025).
- Sayıları sırayla deniyor. Bir sayının yolu kendisinin altına indiğinde, o sayının
  1'e ulaşacağı kesinleşiyor (altındaki her sayı zaten denendi), sonraki sayıya geçiyor.
- Kanıtlanmış bir eleme sayesinde sayıların yalnızca %3'ünü denemesi yetiyor.
- Bir sayı 100.000 adımda kendisinin altına inmezse **sıra dışı** sayıyor, döngü arıyor
  ve sonucu e-posta ile bildiriyor:
  - **Döngü bulundu:** Collatz'a aykırı bir sayı. Gerçekse tarihî bir bulgu.
  - **Bitmeyen yol:** Kanıt değil, ama incelemeye değer.
  - **Sonunda 1'e ulaştı:** Aykırı değil, sadece rekor adayı.
- Her dakika ilerlemesini `collatz_durum.json` dosyasına kaydediyor. Kapatıp açınca
  kaldığı yerden devam ediyor.

## Kurulum

1. [Python 3](https://www.python.org/downloads/) kurulu olsun (ek paket gerekmez).
2. Bu klasördeki `collatz_avcisi.py` dosyasını indir.
3. Gmail için **uygulama şifresi** oluştur (normal şifren çalışmaz):
   - Google hesabında 2 adımlı doğrulamayı aç.
   - <https://myaccount.google.com/apppasswords> adresinden yeni bir uygulama şifresi oluştur.
4. `ayarlar.ornek.json` dosyasını `ayarlar.json` adıyla kopyala ve doldur:
   ```json
   {
     "COLLATZ_ALICI": "bildirimin gideceği adres",
     "COLLATZ_SMTP_KULLANICI": "gönderen gmail adresi",
     "COLLATZ_SMTP_SIFRE": "16 haneli uygulama şifresi"
   }
   ```
   `ayarlar.json` dosyasını kimseyle paylaşma ve GitHub'a yükleme (`.gitignore` bunu engelliyor).

## Çalıştırma

```bash
python3 collatz_avcisi.py --oz-test        # program doğru çalışıyor mu?
python3 collatz_avcisi.py --eposta-testi   # e-posta ayarları doğru mu?
python3 collatz_avcisi.py                  # aramayı başlat (Ctrl+C ile durdur)
```

Windows'ta `python3` yerine `python` yaz.

## Gerçekçi beklenti

Bu program bir bilgisayarda saniyede ~6 milyon sayı deniyor. Bu hızla 2⁷¹'den sonraki
aralığın çok küçük bir kısmını tarayabilir. Uzmanların çoğu Collatz'ın doğru olduğunu
düşünüyor; doğruysa bu program hiçbir zaman aykırı bir sayı bulamaz. Yanlışsa da ilk
aykırı sayı muhtemelen çok çok daha büyüktür. Yani bu bir piyango bileti gibi:
kazanma ihtimali çok düşük, ama sıfır değil. Program Collatz'ı **kanıtlayamaz**,
yalnızca aykırı bir sayı bulursa onu **çürütebilir**.
