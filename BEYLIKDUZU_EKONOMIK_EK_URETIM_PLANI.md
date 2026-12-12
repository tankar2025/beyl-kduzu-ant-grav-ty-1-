# Beylikdüzü Ekonomik (@beylikduzuekonomik) — 7/24 Otonom Ek Üretim Planı ve Standartları

## 1. Amaç ve Konumlandırma
- Marka: Beylikdüzü Ekonomik (`@beylikduzuekonomik`) — TAN Medya bünyesi.
- Bölge ve Kitle: Beylikdüzü (İstanbul) merkezli yerel ekonomi, aktüel market fiyat araştırmaları ve kadın kitleye yönelik güzellik, kişisel bakım, ev ve yaşam rehberi.
- Bağlam: Mevcut 7/24 otonom sistemin ana bülten akışına ek olarak çalışan "Ek Üretim" paketidir. Ana bülten tamamlandıysa çıkışına, henüz tamamlanmadıysa planın son aşamasına entegre edilir.

## 2. Tekrarsız ve Güncel Ürün Seçim Kuralı
- Her üretim öncesi son 24 saatteki Google Trends ve güncel market/kozmetik katalog verileri (BİM, A101, ŞOK, Gratis, Watsons, Rossmann vb.) taranır.
- Daha önceki paylaşımlarda yer alan ürünler tekrar edilmez (`data/ek_uretim_gecmis.json` ile takip edilir).
- Görsel metinlerinde sistemin iç çalışma mekaniği veya teknik kural notları yazılmaz; yalnızca okura fayda sağlayan indirimli ürün adı, fiyat, indirim/kampanya tarihi, Beylikdüzü market bilgisi ve kadınlara özel pratik kullanım tüyosu yer alır.

## 3. Görsel Estetik ve Ultra HD Renk Kuralları
- Format ve Dil: Tamamen pembe ağırlıklı, sabah gün ışığında traverten mermer, ipek ve saten dokularla kurgulanan aydınlık, ferah ve zarif moda-alışveriş dergisi kompozisyonu. Siyah, antrasit veya karanlık zemin/başlık kesinlikle kullanılmaz.
- Ana Başlık: `Playfair Display` Bold (700), koyu gül pembesi (`#9C3658`) harfler ve etrafında belirgin beyaz dış kontur (white outline).
- Alt Bilgilendirme Metinleri (Tamamlayıcı Zıt Renk Ayrımı):
  - Ürün adları, kampanya tarihi ve Beylikdüzü market bilgisi: Adaçayı-turkuaz (`#1D6F6A`).
  - Fiyat ve indirim oranları/rakamları: Mercan-terakota (`#D1495B`).
  - Kadın kitleye özel kullanım tüyosu: Mürdüm-gül (`#7A2448`).
  - Gövde ve vurgu yazı tipleri: `Plus Jakarta Sans` (400) ve `Cormorant Garamond` (500).

## 4. Sabit Yerleşim ve Marka İmzası
- Sol üst köşe: Küçük, sade Instagram ikonu ve yanında `@beylikduzuekonomik`.
- Sağ üst köşe: Güncel tarih ve kategori başlığı.
- Alt bölüm: Ürün adı, fiyat, kampanya tarihi, Beylikdüzü market bilgisi, kadınlara özel kullanım tüyosu ve en altta `Reklam değildir • Bilgilendirme amaçlıdır` notu.
- Sağ alt köşe: Resmi TAN Medya logosu çok küçük boyutlu, minimal imza olarak, orijinal renk ve oranları bozulmadan yerleştirilir.

## 5. Zorunlu Keşfet, Lokasyon, Katkıda Bulunanlar, AI Etiketi ve Tekil Kapak Kuralları (Kesin Kural)
- **Zorunlu Yer Bildirimi (Lokasyon):** Her Instagram gönderisi ve Reels yayınında native `location_id` ile **Beylikdüzü, İstanbul** (veya tanıtılan Beylikdüzü AVM/mekânı) yer bildirimi otomatik eklenir.
- **Zorunlu Konum & Mekân Hashtagleri:** Her editoryal ürün/mekân paylaşımının Instagram açıklamasında mutlaka `#istanbul`, `#beylikdüzü` ve tanıtılan **mekân / market / AVM / satın alınan yer** hashtagleri (`#watsons`, `#şokmarket`, `#bim`, `#a101`, `#migros`, `#gratis`, `#rossmannturkiye`, `#marmarapark`, `#perlavista`, `#yaşamvadisi`, `#baksm`) yer alır.
- **Katkıda Bulunanlar (`collaborators`) & Köşe Etiketleme (`user_tags`):** Tanıtılan market/AVM/mekân hesapları görselin ortasını kapatmayan güvenli köşe koordinatlarına (`x: 0.12 / 0.86`, `y: 0.86 / 0.14`) `user_tags` ve destekleyen hesaplarda `collaborators` (katkıda bulunan daveti) olarak gönderilir; hesap etiket/iş birliği kısıtlıysa yayın kesilmeden otomatik güvenli geçişle tamamlanır.
- **Aynı Kapak Fotoğrafı Yasağı:** Ardışık veya farklı yayınlarda **asla aynı kapak fotoğrafı tekrar kullanılmaz**. Kullanılan her kapak arka planı `ek_uretim_gecmis.json` içine işlenir ve bir sonraki yayında farklı bir kapak görseli zorunlu tutulur.
- **AI Etiketi Kaydı:** Yapay zekâ destekli her görsel ve video üretiminde `ai_label: true` işareti pakete ve yayın notlarına zorunlu kaydedilir (Meta Graph API native AI anahtarını açtığında otomatik tetiklenecek şekilde yapılandırılır; API desteği açılana kadar Instagram UI düzenleme notu düşülür).

## 6. Çıktı Paketleri
1. `9:16` dikey Instagram Hikaye duyuru görseli (`1080x1920`).
2. `3` slaytlık `4:5` dikey Instagram kaydırmalı dergi serisi (`1080x1350`: Kapak slaytı + 2 ürün/fiyat/kullanım tüyosu slaytı).
3. `1:1` kare Instagram akış kapak görseli (`1080x1080`).
4. Instagram yayın metni (ürün fiyatları, kampanya süresi, Beylikdüzü market bilgisi, kullanım tüyosu, zorunlu `#istanbul #beylikdüzü` + mekân/market hashtagleri, köşe `user_tags` listesi, AI etiketi ve alternatif metin).

## 7. Kayıt ve Teslim Kuralı
- Tüm çıktılar `Z:\Gemini_Gorseller` altında ve proje `onay_bekleyen/` klasöründe tarih damgalı olarak düzenlenir.
- Onay kilidi gereği kullanıcı onayı olmadan canlı yayınlanmaz.
