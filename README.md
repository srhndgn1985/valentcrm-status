# Valent CRM durum sayfası

Valent CRM'in herkese açık hizmet durumu. Yoklama Valent sunucusunun dışından,
GitHub Actions ile 5 dakikada bir yapılır; sunucu tamamen kapalıyken de bu sayfa açılır.

- `kontrol.py`: panel girişi, online randevu ve hasta portalı sayfalarını yoklar, TLS sertifikasının kalan süresini okur. Kimlik bilgisi kullanmaz, yalnız herkese açık adresleri ister.
- `data/`: son durum, son 90 günün çalışma oranı ve kesinti kayıtları (iş akışı yazar).
- `site/index.html`: durum sayfası; veriyi `data/` altından okur.

Sayfa yalnız `site/` değişince yeniden yayımlanır (GitHub Pages saatlik yayın sınırı); veri her yoklamada güncellenir.
