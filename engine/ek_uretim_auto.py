#!/usr/bin/env python3
# TAN Medya — Beylikduzu Ekonomik 19:30 Otonom Kadin Dergi Ek Uretim Calistiricisi
# Tekrarsiz guncel market/kozmetik firsatlari -> Gemini secim -> 5 Ultra HD pembe traverten gorsel -> Blog + Instagram
import argparse
import json
import os
import re
import shutil
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
ENGINE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ENGINE_DIR)

import ek_uretim_render
import meta_publish
import report_builder
import site_builder

PUBLIC_DIR = os.path.join(PUBLIC := os.path.join(ROOT, 'public'))
MEDIA_DIR = os.path.join(PUBLIC_DIR, 'media')
DATA_FILE = os.path.join(PUBLIC_DIR, 'data', 'posts.json')
HIST_FILE = os.path.join(PUBLIC_DIR, 'data', 'ek_uretim_gecmis.json')
PENDING_FILE = os.path.join(ROOT, 'pending_publish.json')
BG_DIR = os.path.join(ROOT, 'assets', 'ek_uretim')

FEEDS = [
    ('kozmetik', 'https://news.google.com/rss/search?q=(Gratis+OR+Watsons+OR+Rossmann)+indirim+katalog+when:3d&hl=tr&gl=TR&ceid=TR:tr'),
    ('market_bakim', 'https://news.google.com/rss/search?q=(B%C4%B0M+OR+A101+OR+%C5%9EOK+OR+Migros)+(%C5%9Fampuan+OR+krem+OR+kozmetik+OR+bak%C4%B1m)+fiyat+when:3d&hl=tr&gl=TR&ceid=TR:tr'),
]

TR_MONTHS = ['', 'OCAK', 'ŞUBAT', 'MART', 'NİSAN', 'MAYIS', 'HAZİRAN', 'TEMMUZ', 'AĞUSTOS', 'EYLÜL', 'EKİM', 'KASIM', 'ARALIK']


def fetch_beauty_candidates():
    items = []
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
    for src, url in FEEDS:
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=15) as resp:
                root = ET.fromstring(resp.read())
            for it in root.findall('.//item')[:6]:
                title = (it.findtext('title') or '').strip()
                desc = re.sub(r'<[^>]+>', '', it.findtext('description') or '').strip()[:300]
                if title:
                    items.append({'source': src, 'title': title, 'summary': desc})
        except Exception as exc:
            print(f'EK_RSS_WARN | {src} | {exc}')
    return items[:12]


def load_used_history():
    if not os.path.isfile(HIST_FILE):
        return [], []
    hist = json.load(open(HIST_FILE, encoding='utf-8'))
    used_products = []
    used_covers = []
    for entry in hist[:30]:
        used_products.extend(entry.get('products', []))
        if entry.get('cover_bg'):
            used_covers.append(entry['cover_bg'])
    return used_products, used_covers


def pick_unique_backgrounds(used_covers):
    # Kesin kural: Bir onceki yayindaki kapak fotografi asla tekrar kullanilmaz
    all_bgs = sorted(
        os.path.join(BG_DIR, fn)
        for fn in os.listdir(BG_DIR)
        if fn.lower().endswith(('.jpg', '.jpeg', '.png'))
    )
    last_cover = used_covers[0] if used_covers else ''
    candidates = [p for p in all_bgs if os.path.basename(p) != last_cover]
    if not candidates:
        candidates = all_bgs
    bg_cover = candidates[0]
    others = [p for p in all_bgs if p != bg_cover]
    bg_u1 = others[0] if len(others) >= 1 else bg_cover
    bg_u2 = others[1] if len(others) >= 2 else bg_u1
    return bg_cover, bg_u1, bg_u2


def generate_spec_with_gemini(candidates, used_products, date_iso, date_tr, api_key):
    prompt = f"""
Sen @beylikduzuekonomik (Beylikdüzü Ekonomik | TAN Medya) Kadın & Yaşam dergi editörüsün.
Tarih: {date_tr}. Aşağıdaki güncel haber adaylarından kadın kitleye hitap eden (güzellik, cilt/saç/kişisel bakım, ev & yaşam) 2 ADET TEKRARSIZ indirimli ürün seç.

KESİN KURALLAR:
1) DAHA ÖNCE KULLANILAN BU ÜRÜNLERİ ASLA TEKRAR SEÇME: {json.dumps(used_products, ensure_ascii=False)}
2) ASLA fiyat, tarih veya mağaza uydurma; yalnızca aşağıdaki adaylarda geçen veya katalogda doğrulanmış gerçek bilgileri kullan. Eğer adayda net fiyat yoksa "Kampanyalı Fiyat" yaz, asla sayı uydurma.
3) ASLA "radar" kelimesi veya teknik sistem notu yazma.
4) Beylikdüzü mağaza/AVM bilgisini (Marmara Park AVM, Perlavista AVM veya Beylikdüzü mahalle şubeleri) net yaz.
5) Her ürün için kadınlara özel kısa, pratik, faydalı bir kullanım tüyosu yaz (max 22 kelime).
6) Instagram açıklamasında (`ig_caption`) mutlaka `#istanbul`, `#beylikdüzü`, `#beylikduzuekonomik` ve tanıtılan mağaza/AVM hashtagleri ile "Reklam değildir • Bilgilendirme amaçlıdır" notu yer alsın.

Yalnızca geçerli tek JSON döndür:
{{
  "slug": "kisa-turkce-slug",
  "category": "GÜZELLİK & BAKIM",
  "cover_headline": "Kısa zarif başlık (max 32 karakter)",
  "cover_tip": "Kadınlara özel kısa kapak davet satırı (max 95 karakter) →",
  "title": "SEO blog başlığı (max 75 karakter)",
  "direct_answer": "45-60 kelimelik net özet paragrafı",
  "products": [
    {{
      "headline": "Kısa zarif ürün başlığı (max 28 karakter)",
      "short_name": "Kısa ürün adı (max 38 karakter)",
      "product_full": "Tam ürün adı ve gramaj",
      "price": "Net fiyat (ör. 139,50 TL)",
      "store": "Mağaza adı (ör. A101 / Gratis / Watsons / ŞOK / BİM)",
      "campaign_dates": "Kampanya tarih aralığı",
      "beylikduzu_branch": "Beylikdüzü şube/AVM bilgisi",
      "tip": "Kadınlara özel pratik kullanım tüyosu (max 145 karakter)"
    }},
    {{
      "headline": "Kısa zarif ürün başlığı 2",
      "short_name": "Kısa ürün adı 2",
      "product_full": "Tam ürün adı 2",
      "price": "Net fiyat 2",
      "store": "Mağaza adı 2",
      "campaign_dates": "Kampanya tarih aralığı 2",
      "beylikduzu_branch": "Beylikdüzü şube/AVM bilgisi 2",
      "tip": "Kadınlara özel pratik kullanım tüyosu 2"
    }}
  ],
  "ig_caption": "Tam Instagram açıklaması + Kaydet/Gönder + A/B yorum sorusu + Reklam değildir • Bilgilendirme amaçlıdır + #istanbul #beylikdüzü + mağaza/AVM hashtagleri",
  "alt_text": "Erişilebilirlik alt metni",
  "faq": [{{"q": "Soru?", "a": "Net cevap."}}]
}}

Adaylar: {json.dumps(candidates, ensure_ascii=False)}
"""
    payload = {
        'contents': [{'parts': [{'text': prompt}]}],
        'generationConfig': {'responseMimeType': 'application/json', 'temperature': 0.3},
    }
    models = ['gemini-2.5-flash', 'gemini-2.5-flash-lite']
    for attempt, model_name in enumerate(models):
        req = urllib.request.Request(
            f'https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}',
            data=json.dumps(payload).encode('utf-8'),
            headers={'Content-Type': 'application/json'},
            method='POST',
        )
        try:
            with urllib.request.urlopen(req, timeout=45) as resp:
                data = json.loads(resp.read().decode('utf-8'))
            return json.loads(data['candidates'][0]['content']['parts'][0]['text'])
        except urllib.error.HTTPError as exc:
            if exc.code in (429, 500, 502, 503, 504) and attempt < len(models) - 1:
                time.sleep(5)
                continue
            raise


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--spec-json', default='', help='Opsiyonel hazir dogrulanmis spec dosyasi')
    parser.add_argument('--auto-publish', action='store_true', help='Onay beklemeden public/ ve pending_publish.json hazirla')
    args = parser.parse_args()

    tr_now = datetime.now(timezone(timedelta(hours=3)))
    date_iso = tr_now.strftime('%Y-%m-%d')
    date_tr = f'{tr_now.day} {TR_MONTHS[tr_now.month]} {tr_now.year}'
    stamp = tr_now.strftime('%Y-%m-%d_%H%M') + '_kadin_dergi'

    if args.spec_json and os.path.isfile(args.spec_json):
        spec = json.load(open(args.spec_json, encoding='utf-8'))
        stamp = spec.get('stamp', stamp)
    else:
        api_key = os.environ.get('GEMINI_API_KEY', '').strip()
        if not api_key:
            sys.exit('EK_URETIM_HATA: GEMINI_API_KEY tanimli degil.')
        candidates = fetch_beauty_candidates()
        used, used_covers = load_used_history()
        pkg = generate_spec_with_gemini(candidates, used, date_iso, date_tr, api_key)
        bg_cover, bg_u1, bg_u2 = pick_unique_backgrounds(used_covers)
        p1, p2 = pkg['products'][0], pkg['products'][1]
        p1['bg'] = bg_u1
        p2['bg'] = bg_u2
        slug = f"{date_iso}-{re.sub(r'[^a-z0-9-]+', '-', pkg['slug'].lower()).strip('-')}"
        ig_caption = meta_publish.ensure_discovery_caption(pkg['ig_caption'], pkg['title'])
        spec = {
            'stamp': stamp,
            'date_iso': date_iso,
            'date_tr': date_tr,
            'category': pkg.get('category', 'GÜZELLİK & BAKIM'),
            'bg_cover': bg_cover,
            'cover_headline': pkg['cover_headline'],
            'cover_tip': pkg['cover_tip'],
            'products': [p1, p2],
            'ig_caption': ig_caption,
            'yayin_paketi_txt': f"[INSTAGRAM EK ÜRETİM — {date_tr}]\nHesap: @beylikduzuekonomik\nAI Etiketi: AÇIK\n\n{ig_caption}\n\nALT METİN: {pkg.get('alt_text', '')}\n",
            'post': {
                'slug': slug,
                'date': date_iso,
                'category': pkg.get('category', 'GÜZELLİK & BAKIM'),
                'title': pkg['title'],
                'direct_answer': pkg['direct_answer'],
                'table': [
                    ['Ürün', 'Mağaza & Beylikdüzü Şubesi', 'Fiyat & Kampanya Süresi'],
                    [p1['product_full'], f"{p1['store']} • {p1['beylikduzu_branch']}", f"{p1['price']} • {p1['campaign_dates']}"],
                    [p2['product_full'], f"{p2['store']} • {p2['beylikduzu_branch']}", f"{p2['price']} • {p2['campaign_dates']}"],
                ],
                'faq': pkg.get('faq', []),
                'media': [
                    f'media/{stamp}_slayt1_kapak_4x5.jpg',
                    f'media/{stamp}_slayt2_urun1_4x5.jpg',
                    f'media/{stamp}_slayt3_urun2_4x5.jpg',
                ],
                'story_media': f'media/{stamp}_hikaye_9x16.jpg',
                'instagram_url': '',
            },
        }

    tmp_spec = os.path.join(ROOT, 'tmp', f'{stamp}_spec.json')
    os.makedirs(os.path.dirname(tmp_spec), exist_ok=True)
    json.dump(spec, open(tmp_spec, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    ek_uretim_render.generate_package(tmp_spec)

    if args.auto_publish:
        draft_dir = os.path.join(ROOT, 'onay_bekleyen', stamp)
        pk = json.load(open(os.path.join(draft_dir, 'paket.json'), encoding='utf-8'))
        os.makedirs(MEDIA_DIR, exist_ok=True)
        for fn in os.listdir(draft_dir):
            if fn.lower().endswith(('.jpg', '.jpeg', '.png')):
                shutil.copy2(os.path.join(draft_dir, fn), os.path.join(MEDIA_DIR, fn))
        posts = json.load(open(DATA_FILE, encoding='utf-8'))
        posts = [p for p in posts if p.get('slug') != pk['post']['slug']]
        posts.insert(0, pk['post'])
        json.dump(posts, open(DATA_FILE, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
        site_builder.build()
        report_builder.write_report()
        pub = dict(pk['publish'])
        pub['approved'] = True
        json.dump(pub, open(PENDING_FILE, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
        print(f'EK_URETIM_AUTO_READY | stamp={stamp}')


if __name__ == '__main__':
    main()
