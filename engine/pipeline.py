#!/usr/bin/env python3
# TAN Medya — Beylikduzu Ekonomik 7/24 Otomatik Uretim Motoru v3
# Dogrulanmis Yerel/Market RSS -> Konu-Gorsel Eslesmeli Gemini COPE -> Pro Sinematik Reels / Bulten + Story + GEO Blog
import argparse
import base64
import glob
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
ENGINE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ENGINE_DIR)

import report_builder
import site_builder
import tan_kart_render

PUBLIC_DIR = os.path.join(ROOT, 'public')
MEDIA_DIR = os.path.join(PUBLIC_DIR, 'media')
DATA_FILE = os.path.join(PUBLIC_DIR, 'data', 'posts.json')
BASE_PHOTOS_DIR = os.path.join(ROOT, 'assets', 'base_photos')
LOCAL_CLIPS_DIR = r'Z:\TANMedya\projeler\beylikduzu-ekonomik\cikti\klipler'
META_CLIPS_DIR = r'Z:\TANMedya\HuggingFace\beylikduzu-ekonomik\meta-klipler'
PENDING_FILE = os.path.join(ROOT, 'pending_publish.json')

# Oncelik sirasi: Once Beylikduzu yerel haberleri + belediye + market kataloglari!
RSS_FEEDS = [
    ('beylikduzu_belediye', 'https://news.google.com/rss/search?q="Beylikd%C3%BCz%C3%BC+Belediyesi"+OR+"Ya%C5%9Fam+Vadisi"+OR+"BAKSM"+when:7d&hl=tr&gl=TR&ceid=TR:tr', 5),
    ('market', 'https://news.google.com/rss/search?q=(B%C4%B0M+OR+A101+OR+%C5%9EOK+OR+Migros)+akt%C3%BCel+indirim+when:3d&hl=tr&gl=TR&ceid=TR:tr', 5),
    ('beylikduzu_yerel', 'https://news.google.com/rss/search?q=Beylikd%C3%BCz%C3%BC+etkinlik+OR+kurs+OR+festival+OR+fuar+OR+destek+when:7d&hl=tr&gl=TR&ceid=TR:tr', 4),
]

BLOCKED_TOPICS = ['cinayet', 'bıçak', 'silahlı', 'kavga', 'şiddet', 'darbet', 'tutuklan', 'gözaltı', 'esenyurt', 'avcılar', 'büyükçekmece']

# Anlamsal Gorsel Katalogu: Her klip/fotograf yalnizca tam uyumlu konuda kullanilir
VISUAL_CATALOG = {
    'market_gida': {
        'desc': 'Aydinlik market rafi, zeytinyagi ve temel gida urunleri (BIM/A101/SOK/Migros gida indirimleri)',
        'clip': os.path.join(LOCAL_CLIPS_DIR, '2026-12-09_s1.mp4'),
        'photo': os.path.join(BASE_PHOTOS_DIR, '2026-12-09_s1.jpg'),
    },
    'ev_mutfak': {
        'desc': 'Aydinlik mutfak, zuccaciye, tabak, kase ve ev duzenleme raflari (aktuel ev/mutfak urunleri)',
        'clip': os.path.join(LOCAL_CLIPS_DIR, '2026-12-09_s2.mp4'),
        'photo': os.path.join(LOCAL_CLIPS_DIR, '2026-12-09_s2.jpg'),
    },
    'kahve_mutfak': {
        'desc': 'Gunesli mermer mutfak tezgahinda kahve ve su isitici (ev ekonomisi, kahve/mutfak firsatlari)',
        'clip': os.path.join(LOCAL_CLIPS_DIR, '2026-12-09_s3.mp4'),
        'photo': os.path.join(LOCAL_CLIPS_DIR, '2026-12-09_s3.jpg'),
    },
    'yasam_vadisi': {
        'desc': 'Beylikduzu Yasam Vadisi gunesli ahsap kopru ve golet (festival, park, hafta sonu yasam)',
        'clip': os.path.join(LOCAL_CLIPS_DIR, '2026-12-09_s4.mp4'),
        'photo': os.path.join(LOCAL_CLIPS_DIR, '2026-12-09_s4.jpg'),
    },
    'aile_park': {
        'desc': 'Gunesli parkta kizlari ve kopekleriyle yuruyen mutlu Turk ailesi (aile etkinlikleri, hafta sonu)',
        'clip': os.path.join(LOCAL_CLIPS_DIR, '2026-12-09_v2_s1.mp4'),
        'photo': os.path.join(BASE_PHOTOS_DIR, '2026-12-09_v2_s1.jpg'),
    },
    'belediye_merkez': {
        'desc': 'Modern ahsap-cam belediye/mahalle hizmet binasi ve yesil alan (belediye projeleri, merkezler)',
        'clip': os.path.join(LOCAL_CLIPS_DIR, '2026-12-09_v2_s2.mp4'),
        'photo': os.path.join(LOCAL_CLIPS_DIR, '2026-12-09_v2_s2.jpg'),
    },
    'sergi_sanat': {
        'desc': 'Aydinlik sanat galerisi ve sergi salonu (kitap fuari, sergi, kultur sanat)',
        'clip': os.path.join(LOCAL_CLIPS_DIR, '2026-12-09_v2_s3.mp4'),
        'photo': os.path.join(LOCAL_CLIPS_DIR, '2026-12-09_v2_s3.jpg'),
    },
    'aile_sohbet': {
        'desc': 'Aydinlik salonda cay icerek sohbet eden mutlu Turk cifti (ev butcesi, aile huzuru)',
        'clip': os.path.join(LOCAL_CLIPS_DIR, '2026-12-09_v2_s4.mp4'),
        'photo': os.path.join(LOCAL_CLIPS_DIR, '2026-12-09_v2_s4.jpg'),
    },
    'aile_ev': {
        'desc': 'Gunesli evde koltukta gulumsen mutlu Turk ailesi ve cocuklari (aile, tasarruf, kapanis)',
        'clip': os.path.join(LOCAL_CLIPS_DIR, '2026-12-09_v3_s1.mp4'),
        'photo': os.path.join(LOCAL_CLIPS_DIR, '2026-12-09_v3_s1.jpg'),
    },
    'kultur_merkezi': {
        'desc': 'BAKSM tarzinda aydinlik buyuk kultur ve konser merkezi fuayesi (konser, tiyatro, fuar)',
        'clip': os.path.join(LOCAL_CLIPS_DIR, '2026-12-09_v3_s2.mp4'),
        'photo': os.path.join(BASE_PHOTOS_DIR, '2026-12-09_v3_s2.jpg'),
    },
    'spor_turnuva': {
        'desc': 'Aydinlik kapali spor salonunda masa tenisi oynayan gencler (spor kurslari, turnuva)',
        'clip': os.path.join(LOCAL_CLIPS_DIR, '2026-12-09_v3_s3.mp4'),
        'photo': os.path.join(BASE_PHOTOS_DIR, '2026-12-09_v3_s3.jpg'),
    },
    'ev_kis': {
        'desc': 'Sicak kis odasi, koltuk, cay ve isitici (kis hazirligi, dogalgaz/enerji tasarrufu)',
        'clip': os.path.join(LOCAL_CLIPS_DIR, '2026-12-09_v3_s4.mp4'),
        'photo': os.path.join(LOCAL_CLIPS_DIR, '2026-12-09_v3_s4.jpg'),
    },
    'altyapi': {
        'desc': 'Beylikduzu caddesinde elektrik/altyapi bakimi yapan teknik ekip',
        'clip': '',
        'photo': os.path.join(BASE_PHOTOS_DIR, 'bulten_altyapi.jpg'),
    },
    'guvenlik_destek': {
        'desc': 'Evde annesine telefondan yardim eden genc (aile destegi, sosyal yardim, guvenlik)',
        'clip': '',
        'photo': os.path.join(BASE_PHOTOS_DIR, 'bulten_guvenlik.jpg'),
    },
    'atolye_egitim': {
        'desc': 'Aydinlik atolyede calisan ogrenciler ve aileler (Kent Enstitusu kurs ve atolyeleri)',
        'clip': '',
        'photo': os.path.join(BASE_PHOTOS_DIR, 'bulten_kultur.jpg'),
    },
    'metrobus_trafik': {
        'desc': 'Yagmurlu havada E-5 Beylikduzu metrobus ve ulasim akisi',
        'clip': os.path.join(META_CLIPS_DIR, 'meta_beylikduzu_2026-12-02_3.mp4'),
        'photo': os.path.join(BASE_PHOTOS_DIR, 'bulten_altyapi.jpg'),
    },
}


def sanitize_brand_terms(value):
    if isinstance(value, str):
        value = re.sub(r'(?i)\b(ucuzluk|fiyat)\s+radar[ıi]\b', 'Market Araştırmaları', value)
        value = re.sub(r'(?i)\bradar[ıi]?\b', 'araştırması', value)
        return value
    if isinstance(value, list):
        return [sanitize_brand_terms(v) for v in value]
    if isinstance(value, dict):
        return {k: sanitize_brand_terms(v) for k, v in value.items()}
    return value


def fetch_candidates(existing_titles):
    candidates = []
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
    for source_name, url, quota in RSS_FEEDS:
        taken = 0
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=15) as resp:
                root = ET.fromstring(resp.read())
            for item in root.findall('.//item'):
                if taken >= quota:
                    break
                title = (item.findtext('title') or '').strip()
                link = (item.findtext('link') or '').strip()
                raw_desc = item.findtext('description') or ''
                summary = re.sub(r'<[^>]+>', '', raw_desc).strip()[:320]
                lower = f'{title} {summary}'.lower()
                if not title or title in existing_titles:
                    continue
                if any(b in lower for b in BLOCKED_TOPICS):
                    continue
                candidates.append({'source': source_name, 'title': title, 'link': link, 'summary': summary})
                taken += 1
        except Exception as exc:
            print(f'RSS_WARN | {source_name} | {exc}')
    return candidates[:14]


MOTION_CLIPS_DIR = os.path.join(ROOT, 'assets', 'motion_clips')
DRAFT_ROOT = os.path.join(ROOT, 'onay_bekleyen')


def resolve_visual_clip(tag, tmp_dir, idx, explicit=''):
    # KURAL: Fotograflardan slayt/Ken Burns video YAPILMAZ. Yalnizca gercek hareketli (Meta AI / Veo / Flow) klip kabul edilir.
    if explicit:
        if not os.path.isfile(explicit):
            raise RuntimeError(f'KLIP_YOK | {explicit}')
        return explicit
    pool = sorted(glob.glob(os.path.join(MOTION_CLIPS_DIR, tag, '*.mp4')))
    if not pool:
        raise RuntimeError(
            f'GERCEK_HAREKETLI_KLIP_YOK | etiket={tag} | assets/motion_clips/{tag}/ bos. '
            'Fotograftan slayt video uretimi yasak; once Meta AI/Veo ile gercek klip uretilmeli.')
    return pool[idx % len(pool)]


def _unused_resolve_visual_clip_legacy(tag, tmp_dir, idx):
    # Oncelik: Gercek hareketli sinematik .mp4 klip; yoksa Ken Burns
    item = VISUAL_CATALOG.get(tag) or VISUAL_CATALOG['aile_park']
    clip_path = item.get('clip', '')
    if clip_path and os.path.isfile(clip_path):
        return clip_path
    photo_path = item.get('photo', '')
    if not photo_path or not os.path.isfile(photo_path):
        pool = sorted(glob.glob(os.path.join(BASE_PHOTOS_DIR, '*.jpg')))
        photo_path = pool[idx % len(pool)]
    out_mp4 = os.path.join(tmp_dir, f'kb_{idx + 1}.mp4')
    build_kenburns_clip(photo_path, out_mp4, duration=8)
    return out_mp4


def generate_with_gemini(slot, candidates, api_key):
    visual_guide = '\n'.join([f'- "{k}": {v["desc"]}' for k, v in VISUAL_CATALOG.items()])
    slot_focus = {
        'sabah': 'Sabah motivasyonu: Beylikduzu yasam, etkinlik, kultur/spor veya aile butcesini rahatlatan sicak bir mujde',
        'ogle': 'Ogle Market Arastirmalari: BIM, A101, SOK, Migros gercek aktuel urunleri ve mutfak/ev butcesi rehberi',
        'aksam': 'Aksam Beylikduzu Yasam & Aile Rehberi: Hafta sonu/aksam ailece gidilecek etkinlikler, fuar, konser, spor veya ev ekonomisi',
        'bulten': '3 kartli net Beylikduzu bulteni (etkinlik, market, belediye/altyapi)',
    }.get(slot, 'Beylikduzu gundem ve yasam rehberi')

    prompt = f"""
Sen @beylikduzuekonomik (Beylikdüzü Ekonomik | TAN Medya) yaratıcı yönetmeni ve baş editörüsün.
Slot: {slot} — Odak: {slot_focus}

KESİN YÖNETMENLİK KURALLARI:
1) ASLA genel geçer sıkıcı bülten klişesi yazma ("Kamu hizmetleri hakkında en son bilgiler", "resmi duyurular derlendi" YASAK!). Doğrudan somut bir konuya odaklan: gerçek ürün, gerçek etkinlik, gerçek tarih veya gerçek fayda ver.
2) ASLA sayı, fiyat, tarih veya mekân uydurma; yalnızca aşağıdaki doğrulanmış adaylardaki somut bilgileri kullan.
3) ASLA "radar" kelimesini kullanma; market taramalarında yalnızca "Market Araştırmaları" de.
4) Beylikdüzü dışına çıkma (Büyükçekmece, Esenyurt, Avcılar yok).
5) ASLA uydurma web sitesi adı söyleme; yalnızca "@beylikduzuekonomik" veya "Beylikdüzü Ekonomik" de.
6) DUYGUSAL BAĞ VE HIZLI RİTİM (4 KISA, VURUCU, SICAK CÜMLE — TOPLAM 20-25 SANİYE):
   - sentences[0] (İlk 3 sn): Beylikdüzü'ndeki komşuna doğrudan seslenen sıcak, merak uyandıran güçlü kanca (max 12 kelime).
   - sentences[1]: Somut fayda / ana detay 1 (max 15 kelime, akıcı konuşma dili).
   - sentences[2]: Somut fayda / ana detay 2 (max 15 kelime, duygusal ve faydalı).
   - sentences[3]: Sıcak kapanış + kaydet & komşuna gönder çağrısı (max 13 kelime).
7) KONU-GÖRSEL %100 EŞLEŞMESİ (ÇOK KRİTİK!):
   - Her sahne için aşağıdaki listeden o cümlenin konusuna TAM UYAN `visual_tags` seç. (Örneğin market/mutfak anlatıyorsan `market_gida`, `ev_mutfak`, `kahve_mutfak`; Yaşam Vadisi/festival anlatıyorsan `yasam_vadisi`, `aile_park`; konser/fuar anlatıyorsan `kultur_merkezi`, `sergi_sanat`; spor anlatıyorsan `spor_turnuva`.)
   - `visual_tags[0]` aynı zamanda KAPAK fotoğrafı olacak — kapak başlığıyla %100 alakalı seç!
   - `scene_labels` her sahne için 2-3 kelimelik kısa etiket (örn: ["BİM AKTÜEL", "MUTFAK FIRSATI", "GIDA İNDİRİMİ", "BEYLİKDÜZÜ"]).
   - `cover_lines` tam 2 veya 3 kısa, vurucu satır (her satır max 16 karakter) + `cover_kicker` (max 22 karakter) + `cover_subtitle` (max 38 karakter).
8) INSTAGRAM KEŞFET VE ZORUNLU ETİKETLEME: ig_caption içinde sıcak hikâye + A/B yorum anket sorusu + Kaydet/Gönder çağrısı + mutlaka `#istanbul`, `#beylikdüzü` ve tanıtılan market/mekân/AVM hashtagleri (örn. `#watsons`, `#şokmarket`, `#bim`, `#a101`, `#migros`, `#gratis`, `#marmarapark`, `#perlavista`, `#yaşamvadisi`) + resmi `@` marka/mekân anımı bulunsun. story_poll içinde konuya özel 2 şıklı Beylikdüzü anketi.

MEVCUT GÖRSEL ETİKETLERİ (visual_tags yalnızca bunlardan seçilmeli):
{visual_guide}

Yalnızca geçerli tek JSON döndür:
{{
  "slug": "kisa-turkce-url-slug",
  "category": "KISA KATEGORİ",
  "title": "Somut ve ilgi çekici başlık (max 75 karakter)",
  "direct_answer": "45-60 kelimelik somut, faydalı özet paragrafı",
  "table": [["Konu / Ürün", "Kurum / Market", "Detay"], ["...", "...", "..."]],
  "faq": [{{"q": "Soru?", "a": "Net cevap."}}],
  "ig_caption": "Sıcak kancalı açıklama + A/B yorum anket sorusu + Kaydet/Gönder çağrısı + max 7 etiket",
  "alt_text": "Erişilebilirlik açıklaması",
  "sentences": ["Cümle 1", "Cümle 2", "Cümle 3", "Cümle 4"],
  "visual_tags": ["etiket1", "etiket2", "etiket3", "etiket4"],
  "scene_labels": ["ETİKET 1", "ETİKET 2", "ETİKET 3", "ETİKET 4"],
  "cover_kicker": "BEYLİKDÜZÜ REHBERİ",
  "cover_lines": ["SATIR 1", "SATIR 2"],
  "cover_subtitle": "Kısa açıklayıcı alt satır",
  "story_poll": {{"tag": "BEYLİKDÜZÜ ANKETİ", "question": "Kısa yerel soru?", "opt_a": "A) Seçenek 1", "opt_b": "B) Seçenek 2"}},
  "cards": [
    {{"tag": "KATEGORİ 1", "tag_color": "#dc2626", "headline": "Kart 1 Başlık", "bullets": ["Madde 1", "Madde 2"], "source": "Kaynak • Güncel", "footer_cta": "KAYDET →"}},
    {{"tag": "KATEGORİ 2", "tag_color": "#d97706", "headline": "Kart 2 Başlık", "bullets": ["Madde 1", "Madde 2"], "source": "Kaynak • Güncel", "footer_cta": "KONTROL ET →"}},
    {{"tag": "KATEGORİ 3", "tag_color": "#0284c7", "headline": "Kart 3 Başlık", "bullets": ["Madde 1", "Madde 2"], "source": "Beylikdüzü Ekonomik", "footer_cta": "PAYLAŞ →"}}
  ]
}}

Doğrulanmış adaylar: {json.dumps(candidates, ensure_ascii=False)}
"""
    payload = {
        'contents': [{'parts': [{'text': prompt}]}],
        'generationConfig': {'responseMimeType': 'application/json', 'temperature': 0.35},
    }
    models = ['gemini-2.5-flash', 'gemini-2.5-flash', 'gemini-2.5-flash-lite']
    last_err = None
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
            raw = data['candidates'][0]['content']['parts'][0]['text']
            return sanitize_brand_terms(json.loads(raw))
        except urllib.error.HTTPError as exc:
            last_err = exc
            if exc.code in (429, 500, 502, 503, 504) and attempt < len(models) - 1:
                time.sleep(5 * (attempt + 1))
                continue
            raise
    raise last_err


# Seslendirmede yanlis okunabilecek kisaltma ve araliklari dogal konusma diline cevir
SPOKEN_REPLACEMENTS = [
    (r'\bBAKSM\b', 'Atatürk Kültür ve Sanat Merkezi'),
    (r'\bTÜYAP\b', 'Tüyap'),
    (r'\bİSKİ\b', 'İski'),
    (r'\bBEDAŞ\b', 'Bedaş'),
    (r'\bA101\b', 'A yüz bir'),
    (r'\bŞOK\b', 'Şok'),
    (r'\bBİM\b', 'Bim'),
    (r'@beylikduzuekonomik', 'Beylikdüzü Ekonomik'),
]


def to_spoken_text(text):
    out = text
    out = re.sub(r'(\d{1,2})\s*[-–]\s*(\d{1,2})\s+(Ocak|Şubat|Mart|Nisan|Mayıs|Haziran|Temmuz|Ağustos|Eylül|Ekim|Kasım|Aralık)',
                 r'\1 ile \2 \3', out)
    for pat, rep in SPOKEN_REPLACEMENTS:
        out = re.sub(pat, rep, out)
    return out


def _normalize_words(text):
    t = text.lower().replace('i̇', 'i')
    t = re.sub(r"[^a-zçğıöşü0-9 ]+", ' ', t)
    return [w for w in t.split() if w]


def verify_voice(voice_mp3, expected_text, api_key):
    # KALITE KAPISI: Uretilen sesi yaziya dok, senaryo disinda tek kelime okunmussa (talimat sizmasi vb.) REDDET
    import difflib
    qa_mp3 = voice_mp3 + '.qa.mp3'
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', voice_mp3, '-ar', '16000', '-ac', '1', qa_mp3], check=True)
    b64 = base64.b64encode(open(qa_mp3, 'rb').read()).decode()
    os.remove(qa_mp3)
    payload = {'contents': [{'parts': [
        {'inlineData': {'mimeType': 'audio/mp3', 'data': b64}},
        {'text': 'Bu Türkçe ses kaydını kelimesi kelimesine, hiçbir şey eklemeden ve düzeltmeden yazıya dök. Yalnızca dökümü yaz.'},
    ]}], 'generationConfig': {'temperature': 0}}
    req = urllib.request.Request(
        f'https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}',
        data=json.dumps(payload).encode('utf-8'), headers={'Content-Type': 'application/json'}, method='POST')
    with urllib.request.urlopen(req, timeout=90) as resp:
        heard = json.loads(resp.read().decode('utf-8'))['candidates'][0]['content']['parts'][0]['text']
    exp_w = _normalize_words(expected_text)
    got_w = _normalize_words(heard)
    ratio = difflib.SequenceMatcher(None, exp_w, got_w).ratio()
    # Senaryoda olmayan fazladan kelime blogu (ornegin okunan talimat cumlesi) var mi?
    extra = 0
    for op, a1, a2, b1, b2 in difflib.SequenceMatcher(None, exp_w, got_w).get_opcodes():
        if op in ('insert', 'replace'):
            extra = max(extra, (b2 - b1) - (a2 - a1))
    ok = ratio >= 0.85 and extra <= 3
    print(f'VOICE_QA | ratio={ratio:.2f} | max_extra_words={extra} | ok={ok}')
    print(f'VOICE_QA_HEARD | {heard.strip()}')
    return ok, heard


def synthesize_voice(full_text, voice_mp3, api_key):
    # Sicak, enerjik Turkce seslendirme. TTS'e YALNIZCA okunacak senaryo gider; talimat metni ASLA gonderilmez.
    af_polish = (
        'silenceremove=start_periods=1:start_threshold=-38dB:start_silence=0.04,'
        'atempo=1.10,'
        'highpass=f=85,'
        'equalizer=f=220:t=q:w=1.2:g=2.2,'
        'equalizer=f=3200:t=q:w=1.4:g=2.4,'
        'acompressor=threshold=-18dB:ratio=3:attack=8:release=75'
    )
    if api_key:
        tts_url = f'https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-preview-tts:generateContent?key={api_key}'
        spoken = to_spoken_text(full_text)
        tts_payload = {
            'contents': [{'parts': [{'text': spoken}]}],
            'generationConfig': {
                'responseModalities': ['AUDIO'],
                'speechConfig': {'voiceConfig': {'prebuiltVoiceConfig': {'voiceName': 'Aoede'}}},
            },
        }
        for attempt in range(3):
            try:
                req = urllib.request.Request(
                    tts_url,
                    data=json.dumps(tts_payload).encode('utf-8'),
                    headers={'Content-Type': 'application/json'},
                    method='POST',
                )
                with urllib.request.urlopen(req, timeout=60) as resp:
                    data = json.loads(resp.read().decode('utf-8'))
                inline = data['candidates'][0]['content']['parts'][0]['inlineData']
                pcm_bytes = base64.b64decode(inline['data'])
                pcm_path = voice_mp3 + '.pcm'
                with open(pcm_path, 'wb') as pf:
                    pf.write(pcm_bytes)
                subprocess.run(
                    [
                        'ffmpeg', '-y', '-f', 's16le', '-ar', '24000', '-ac', '1', '-i', pcm_path,
                        '-af', af_polish,
                        '-c:a', 'libmp3lame', '-b:a', '192k', voice_mp3,
                    ],
                    check=True,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                os.remove(pcm_path)
                print(f'TTS_OK | engine=gemini_aoede_pro | bytes={len(pcm_bytes)}')
                ok, _ = verify_voice(voice_mp3, spoken, api_key)
                if ok:
                    return
                print(f'TTS_REJECTED | attempt={attempt + 1} | senaryo disi okuma tespit edildi, yeniden uretiliyor')
                continue
            except Exception as exc:
                print(f'TTS_GEMINI_WARN | attempt={attempt + 1} | {exc}')
                time.sleep(4)
    if api_key:
        raise RuntimeError('SES KALITE KAPISI: 3 denemede de senaryoya birebir uyan ses uretilemedi; video URETILMEDI.')
    # Yedek: edge-tts
    raw_mp3 = voice_mp3 + '.raw.mp3'
    subprocess.run(
        [sys.executable, '-m', 'edge_tts', '--voice', 'tr-TR-EmelNeural', '--rate=+12%', '--text', full_text, '--write-media', raw_mp3],
        check=True,
    )
    subprocess.run(['ffmpeg', '-y', '-i', raw_mp3, '-af', af_polish, '-c:a', 'libmp3lame', '-b:a', '192k', voice_mp3], check=True)
    os.remove(raw_mp3)
    print('TTS_OK | engine=edge_tts')


def build_kenburns_clip(image_path, out_mp4, duration=8):
    cmd = [
        'ffmpeg', '-y', '-loop', '1', '-i', image_path,
        '-vf', "scale=1200:2134:force_original_aspect_ratio=increase,crop=1200:2134,zoompan=z='min(zoom+0.0007,1.12)':d=240:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920:fps=30,format=yuv420p",
        '-t', str(duration), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-an', out_mp4,
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def run_bulletin(pkg, stamp, date_tr, out_dir=None):
    out_dir = out_dir or MEDIA_DIR
    os.makedirs(out_dir, exist_ok=True)
    photos = [
        os.path.join(BASE_PHOTOS_DIR, 'bulten_kultur.jpg'),
        os.path.join(BASE_PHOTOS_DIR, 'bulten_altyapi.jpg'),
        os.path.join(BASE_PHOTOS_DIR, 'bulten_guvenlik.jpg'),
    ]
    media_rel = []
    for idx, card in enumerate(pkg.get('cards', [])[:3]):
        out_name = f'{stamp}_bulten_{idx + 1}.jpg'
        out_path = os.path.join(out_dir, out_name)
        spec = {
            'photo': photos[idx % len(photos)],
            'centering': [0.5, 0.33],
            'date_badge': date_tr,
            'tag': card['tag'],
            'tag_color': card.get('tag_color', '#dc2626'),
            'headline': card['headline'],
            'bullets': card['bullets'],
            'source': card.get('source', 'Beylikdüzü Ekonomik'),
            'footer_cta': card.get('footer_cta', 'KAYDET & PAYLAŞ →'),
            'outputs': [out_path],
        }
        tan_kart_render.render_card(spec)
        media_rel.append(f'media/{out_name}')
    return 'CAROUSEL', media_rel, None


def run_video(pkg, stamp, slot, api_key='', out_dir=None):
    out_dir = out_dir or MEDIA_DIR
    os.makedirs(out_dir, exist_ok=True)
    tmp_dir = os.path.join(ROOT, 'tmp', stamp)
    os.makedirs(tmp_dir, exist_ok=True)
    voice_mp3 = os.path.join(tmp_dir, 'ses.mp3')
    full_text = ' '.join(pkg['sentences'])
    synthesize_voice(full_text, voice_mp3, api_key)

    visual_tags = pkg.get('visual_tags') or ['aile_park', 'yasam_vadisi', 'kultur_merkezi', 'aile_ev']
    scene_labels = pkg.get('scene_labels') or []
    explicit_clips = pkg.get('clips') or []
    scenes = []
    for idx in range(len(pkg['sentences'])):
        tag = visual_tags[idx % len(visual_tags)]
        clip_path = resolve_visual_clip(tag, tmp_dir, idx, explicit_clips[idx] if idx < len(explicit_clips) else '')
        lbl = scene_labels[idx] if idx < len(scene_labels) else ''
        scenes.append({
            'clip': clip_path,
            'ss': 0,
            'sent': [idx],
            'label': lbl,
            'min': 3.4 if idx < len(pkg['sentences']) - 1 else 4.2,
        })

    out_name = f'{stamp}_{slot}.mp4'
    out_mp4 = os.path.join(out_dir, out_name)
    plan = {
        'out': out_mp4,
        'voice': voice_mp3,
        'sentences': pkg['sentences'],
        'scenes': scenes,
        'brand_name': 'BEYLİKDÜZÜ EKONOMİK',
        'handle': '@beylikduzuekonomik',
        'band': pkg.get('cover_kicker', 'BEYLİKDÜZÜ REHBERİ'),
        'close_line': "Kaydet, Beylikdüzü'ndeki komşuna gönder!",
        'cover': {
            'kicker': pkg.get('cover_kicker', 'BEYLİKDÜZÜ REHBERİ'),
            'lines': pkg.get('cover_lines', ['BEYLİKDÜZÜ', 'ÖNE ÇIKANLAR']),
            'subtitle': pkg.get('cover_subtitle', ''),
            'accent': 1 if len(pkg.get('cover_lines', [])) > 1 else 0,
            'size': 82,
            'dur': 1.35,
        },
        'bpm': 84,
        'music_vol': 0.28,
        'grade': 'eq=contrast=1.05:saturation=1.08:brightness=0.015',
    }
    plan_path = os.path.join(tmp_dir, 'plan.json')
    with open(plan_path, 'w', encoding='utf-8') as f:
        json.dump(plan, f, ensure_ascii=False, indent=2)

    render_script = os.path.join(ENGINE_DIR, 'tan_reels_render.py')
    subprocess.run([sys.executable, render_script, plan_path], check=True)
    cover_name = f'{stamp}_{slot}_kapak.jpg'
    src_cover = out_mp4.replace('.mp4', '_kapak.jpg')
    if os.path.isfile(src_cover):
        os.replace(src_cover, os.path.join(out_dir, cover_name))
    return 'REELS', [f'media/{out_name}'], f'media/{cover_name}'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--slot', default='bulten', choices=['sabah', 'bulten', 'ogle', 'aksam', 'dry_run'])
    parser.add_argument('--plan-json', default='', help='Opsiyonel hazir dogrulanmis icerik paketi JSON dosyasi')
    args = parser.parse_args()

    if args.slot == 'dry_run':
        site_builder.build()
        report_builder.write_report()
        print('DRY_RUN_OK')
        return

    with open(DATA_FILE, encoding='utf-8') as f:
        posts = json.load(f)
    existing_titles = {p.get('title', '') for p in posts}
    api_key = os.environ.get('GEMINI_API_KEY', '').strip()

    if args.plan_json and os.path.isfile(args.plan_json):
        with open(args.plan_json, encoding='utf-8') as pf:
            pkg = sanitize_brand_terms(json.load(pf))
    else:
        candidates = fetch_candidates(existing_titles)
        if not api_key or not candidates:
            print('PIPELINE_SKIPPED: GEMINI_API_KEY veya yeni aday haber eksik; mevcut site derleniyor.')
            site_builder.build()
            report_builder.write_report()
            return
        pkg = generate_with_gemini(args.slot, candidates, api_key)

    tr_now = datetime.now(timezone(timedelta(hours=3)))
    date_iso = tr_now.strftime('%Y-%m-%d')
    date_tr = tr_now.strftime('%d.%m.%Y')
    stamp = tr_now.strftime('%Y-%m-%d_%H%M')
    slug = f"{date_iso}-{re.sub(r'[^a-z0-9-]+', '-', pkg['slug'].lower()).strip('-')}"

    draft_dir = os.path.join(DRAFT_ROOT, stamp)
    os.makedirs(draft_dir, exist_ok=True)
    if args.slot == 'bulten':
        media_type, media_rel, cover_rel = run_bulletin(pkg, stamp, date_tr, out_dir=draft_dir)
    else:
        media_type, media_rel, cover_rel = run_video(pkg, stamp, args.slot, api_key, out_dir=draft_dir)

    # Her slot icin konuya uyumlu 9:16 Instagram Story Anket Karti
    story_rel = None
    try:
        poll = pkg.get('story_poll') or {}
        story_name = f'{stamp}_story.jpg'
        story_path = os.path.join(draft_dir, story_name)
        first_tag = (pkg.get('visual_tags') or ['yasam_vadisi'])[0]
        story_photo = (VISUAL_CATALOG.get(first_tag) or {}).get('photo', '')
        if not story_photo or not os.path.isfile(story_photo):
            story_photo = os.path.join(BASE_PHOTOS_DIR, 'bulten_kultur.jpg')
        if os.path.isfile(story_photo):
            tan_kart_render.render_story_card({
                'photo': story_photo,
                'tag': poll.get('tag', 'BEYLİKDÜZÜ ANKETİ'),
                'question': poll.get('question', pkg['title']),
                'opt_a': poll.get('opt_a', 'A) Evet, katılıyorum'),
                'opt_b': poll.get('opt_b', 'B) Hayır, başka planım var'),
                'outputs': [story_path],
            })
            story_rel = f'media/{story_name}'
    except Exception as exc:
        print(f'STORY_WARN | {exc}')

    # ONAY KILIDI: Hicbir icerik blog'a veya Instagram'a otomatik gitmez.
    # Taslak onay_bekleyen/<stamp>/ altinda bekler; yalnizca `py -3.14 engine\onayla.py <stamp>` ile yayinlanir.
    post_entry = {
        'slug': slug,
        'date': date_iso,
        'category': pkg['category'],
        'title': pkg['title'],
        'direct_answer': pkg['direct_answer'],
        'table': pkg.get('table', []),
        'faq': pkg.get('faq', []),
        'media': media_rel,
        'story_media': story_rel or '',
        'instagram_url': '',
    }
    with open(os.path.join(draft_dir, 'paket.json'), 'w', encoding='utf-8') as pf:
        json.dump({
            'approved': False,
            'stamp': stamp,
            'post': post_entry,
            'publish': {
                'media_type': media_type,
                'media': media_rel,
                'cover': cover_rel,
                'story': story_rel,
                'caption': pkg['ig_caption'],
                'blog_slug': slug,
                'title': pkg['title'],
            },
            'script': pkg.get('sentences', []),
        }, pf, ensure_ascii=False, indent=2)
    print(f'ONAY_BEKLIYOR | type={media_type} | klasor={draft_dir}')


if __name__ == '__main__':
    main()
