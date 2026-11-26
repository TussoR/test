# Roblox Satış Botu

İki parçadan oluşuyor:

1. **Video botu:** Outfit veya item ID'lerinden TikTok formatında (1080x1920) tanıtım videosu üretir ve TikTok'a yükler.
2. **CAC makrosu:** Catalog Avatar Creator'da akıştaki outfit'i açar, şapkayı senin şapkanla değiştirir ve tekrar paylaşır. Bunu döngüde yapar.

## Kurulum (Windows)

1. [python.org](https://www.python.org/downloads/) adresinden Python 3.12'yi kur. Kurarken **"Add python.exe to PATH"** kutusunu işaretle.
2. Bu klasörde `Kurulum.bat` dosyasına çift tıkla.
3. Oluşan `config.yaml` dosyasını Not Defteri ile aç ve ID'lerini yaz.
4. Test için `Video-Demo.bat` çalıştır. `output` klasöründe örnek bir video çıkmalı (internet gerekmez).

## Video botu

| Dosya | Ne yapar |
|---|---|
| `Video-Uret.bat` | `config.yaml` içindeki `videolar` listesindeki videoları üretir |
| `Video-Oto.bat` | Mağazandaki itemleri tarar, henüz videosu olmayan her item için video üretir |
| `TikTok-Giris.bat` | TikTok hesabını bağlar (bir kere yapılır) |
| `TikTok-Yukle.bat` | Yüklenmemiş videoları TikTok'a gönderir |
| `Bot-Surekli.bat` | Sürekli çalışır: belirlediğin aralıkla (varsayılan 6 saat) yeni video üretir ve yükler |

- Videolar ve açıklamaları (`.txt`) `output` klasörüne kaydedilir.
- `music` klasörüne mp3 koyarsan her videoya rastgele biri eklenir. Bu klasör boşsa video sessiz çıkar. TikTok'ta trend sesi uygulamadan eklemek erişimi daha çok artırır.
- `outfit_id` yerine `user_id` verirsen avatar görseli daha net olur. Roblox outfit görsellerini en fazla 420px veriyor, avatarı ise 720px.
- `highlight` kısmına kendi item'larının ID'lerini yaz. O item'lar sarı çerçeve ve "YENİ" rozetiyle öne çıkar.

### TikTok bağlantısı

1. [developers.tiktok.com](https://developers.tiktok.com) adresinde uygulama oluştur. **Login Kit** ve **Content Posting API** ürünlerini ekle.
2. Redirect URI tanımla. Client key, client secret ve redirect URI'yi `config.yaml` içindeki `tiktok` kısmına yaz.
3. `TikTok-Giris.bat` çalıştır. Tarayıcıda izin ver, yönlendirildiğin sayfanın linkini kopyalayıp pencereye yapıştır.
4. `mode: inbox` (önerilen): Videolar telefonundaki TikTok'a **taslak** olarak düşer. Ses ekleyip paylaşırsın. TikTok onayı gerekmez.
5. `mode: direct`: Videoları direkt paylaşır. Ancak TikTok uygulamanı denetleyip onaylayana kadar videolar sadece "yalnızca ben" olarak görünür.

## CAC makrosu

Bu makro ekrana tıklayan bir otomasyon. Oyuna kod enjekte etmez. Roblox penceresinin boyutunu ve konumunu kayıt sırasındakiyle aynı tut. En kolayı tam ekran kullanmak.

1. `config.yaml` içinde `cac` kısmına şapka ID'ni yaz.
2. Roblox'u aç, CAC'ye gir.
3. `CAC-Kaydet.bat` çalıştır. Bir outfit'i paylaşırken yaptığın her adımda fareyi butonun üstüne getirip ilgili tuşa bas:
   - **F9:** Akıştaki outfit'e tıkla. Akıştaki farklı outfit'lerin üstünde birkaç kez basarsan bot her turda sıradakini seçer.
   - **F6:** Buraya tıkla (deneme, şapkayı silme, arama kutusu, giy, paylaş butonları vb.)
   - **F7:** Şapka ID'sini yaz ve Enter'a bas. Önce F6 ile arama kutusuna tıklama eklemiş olmalısın.
   - **F8:** Outfit ismini yaz ve Enter'a bas.
   - **F5:** Aşağı kaydır.
   - **F10:** 2 saniye bekle.
   - **F4:** Son adımı sil.
   - **F11:** Kaydet ve çık.
4. `CAC-Baslat.bat` çalıştır. 5 saniye içinde Roblox'a geç.
5. **F12** ile ya da fareyi ekranın sol üst köşesine götürerek durdurursun.

Bekleme süreleri ve paylaşım sayısı `config.yaml` içinde ayarlanır. Kaydedilen adımlar `cacbot/adimlar.json` dosyasında tutulur. Bir koordinatı elle de düzeltebilirsin.
