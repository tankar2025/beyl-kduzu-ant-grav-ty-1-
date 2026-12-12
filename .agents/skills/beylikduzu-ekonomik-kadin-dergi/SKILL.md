---
name: beylikduzu-ekonomik-kadin-dergi
description: "@beylikduzuekonomik için tekrarsız güncel market fırsatlarıyla 9:16 Hikaye, 3 slaytlık 4:5 dergi serisi, 1:1 kare kapak ve yayın metni üreten otonom ek üretim yeteneği."
---

# Beylikdüzü Ekonomik Kadın Dergi Ek Üretim Yeteneği

## Çalışma Adımları
1. `BEYLIKDUZU_EKONOMIK_EK_URETIM_PLANI.md` dosyasındaki tüm kuralları ve renk/tipografi eşleştirmelerini oku.
2. Önceki üretim kayıtlarını (`public/data/ek_uretim_gecmis.json`) kontrol ederek son 24 saatte öne çıkan, daha önce kullanılmamış ürünleri seç.
3. Her görselde sol üstte Instagram ikonu + `@beylikduzuekonomik`, sağ üstte tarih/kategori, ana başlıkta beyaz konturlu koyu gül pembesi (`#9C3658`) `Playfair Display`, alt metinlerde ise ürün/market/tarih (`#1D6F6A`), fiyat/indirim (`#D1495B`) ve kadınlara özel kullanım tüyosu (`#7A2448`) ayrımını uygula; sağ altta minimal TAN Medya imzasını ve altta `Reklam değildir • Bilgilendirme amaçlıdır` ifadesini koru.
4. `9:16` Hikaye, `3` slaytlık `4:5` seri, `1:1` kare kapak ve yayın metnini üretip `Z:\Gemini_Gorseller` altına kaydet.
5. **Zorunlu Keşfet Etiketleme Kuralı:** Instagram açıklamasında mutlaka `#istanbul`, `#beylikdüzü` ve tanıtılan market/mekân/AVM/satın alınan yer hashtagleri ile `@` marka/mekân etiketlerini ekle; yayın sırasında (`meta_publish.py`) tanıtılan mekân/marka hesaplarını görselin orta alanını kapatmayan **köşe koordinatlarına (`x: 0.12/0.86, y: 0.86`)** `user_tags` olarak işle.
6. Mevcut otonom planın durumunu kontrol et: ana bülten akışı tamamlandıysa sonuna bağla, tamamlanmadıysa planın son aşamasına ekle.
