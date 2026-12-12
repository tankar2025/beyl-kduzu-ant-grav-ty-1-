#!/usr/bin/env python3
# TAN Medya — Beylikduzu Ekonomik 7/24 Bulut Uretim Motoru
# Google Trends & Google News RSS -> Gemini COPE -> Video / Tam Ekran Bulten + Vercel GEO Blog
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

import site_builder
import tan_kart_render

PUBLIC_DIR = os.path.join(ROOT, 'public')
MEDIA_DIR = os.path.join(PUBLIC_DIR, 'media')
DATA_FILE = os.path.join(PUBLIC_DIR, 'data', 'posts.json')
BASE_PHOTOS_DIR = os.path.join(ROOT, 'assets', 'base_photos')
PENDING_FILE = os.path.join(ROOT, 'pending_publish.json')

RSS_FEEDS = [
    ('trends', 'https://trends.google.com/trending/rss?geo=TR'),
    ('beylikduzu', 'https://news.google.com/rss/search?q=Beylikd%C3%BCz%C3%BC+when:1d&hl=tr&gl=TR&ceid=TR:tr'),
    ('market', 'https://news.google.com/rss/search?q=(B%C4%B0M+OR+A101+OR+%C5%9EOK+OR+Migros)+akt%C3%BCel+indirim+when:2d&hl=tr&gl=TR&ceid=TR:tr'),
]

BLOCKED_TOPICS = ['cinayet', 'bıçak', 'silahlı', 'kavga', 'şiddet', 'esenyurt', 'avcılar', 'büyükçekmece']


def sanitize_brand_terms(value):
    # Marka kurali geregi yasakli 'radar' kelimesini temizle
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
    headers = {'User-Agent': 'Mozilla/5.0 (compatible; BeylikduzuEkonomikBot/1.0)'}
    for source_name, url in RSS_FEEDS:
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=15) as resp:
                root = ET.fromstring(resp.read())
            for item in root.findall('.//item')[:10]:
                title = (item.findtext('title') or '').strip()
                link = (item.findtext('link') or '').strip()
                raw_desc = item.findtext('description') or ''
                summary = re.sub(r'<[^>]+>', '', raw_desc).strip()[:320]
                lower = f'{title} {summary}'.lower()
                if not title or title in existing_titles:
                    continue
                if any(b in lower and 'beylikdüzü' not in lower for b in BLOCKED_TOPICS):
                    continue
                candidates.append({'source': source_name, 'title': title, 'link': link, 'summary': summary})
        except Exception as exc:
            print(f'RSS_WARN | {source_name} | {exc}')
    return candidates[:10]


def generate_with_gemini(slot, candidates, api_key):
    prompt = f"""
Sen @beylikduzuekonomik (Beylikdüzü Ekonomik | TAN Medya) baş editörüsün.
Slot: {slot}. Kurallar:
1) ASLA sayı, fiyat, tarih veya mekân uydurma; yalnızca aşağıdaki doğrulanmış kaynakları kullan.
2) ASLA "radar" kelimesini kullanma; market taramalarında yalnızca "Market Araştırmaları" de.
3) Beylikdüzü dışına çıkma (Büyükçekmece, Esenyurt, Avcılar yok).
4) Bülten ("bulten") üretiyorsan videolardan bağımsız 3 farklı kamu/belediye/altyapı/güvenlik haberi seç.
5) ASLA "beylikduzuekonomik.com" gibi uydurma web sitesi adı söyleme; yalnızca "@beylikduzuekonomik" veya "Beylikdüzü Ekonomik" de.
6) INSTAGRAM KEŞFET MÜHENDİSLİĞİ:
   - sentences[0] ilk 3 saniyede merak/fayda kancası olsun (izlenme süresi için).
   - sentences[3] kaydetme + DM paylaşımı ("Alışveriş öncesi kaydet, Beylikdüzü'ndeki komşuna gönder!") istesin.
   - ig_caption içinde doğal Beylikdüzü arama kelimeleri, kaydet/gönder çağrısı ve yorumu tetikleyen A/B mini anket sorusu + en fazla 7 temiz yerel etiket bulunsun.
   - story_poll alanında o günün haberiyle ilgili 2 seçenekli kısa Beylikdüzü anketi üret.
7) Yalnızca geçerli tek JSON döndür:
{{
  "slug": "kisa-turkce-url-slug",
  "category": "KISA KATEGORİ",
  "title": "Başlık (max 75 karakter)",
  "direct_answer": "45-60 kelimelik net cevap paragrafı",
  "table": [["Başlık", "Kurum/Market", "Detay"], ["...", "...", "..."]],
  "faq": [{{"q": "Soru?", "a": "Net cevap."}}],
  "ig_caption": "Kancalı sade açıklama + A/B yorum anket sorusu + Kaydet/Komşuna gönder çağrısı + max 7 temiz etiket (#beylikdüzü #beylikduzuekonomik ...)",
  "alt_text": "Erişilebilirlik açıklaması",
  "sentences": ["Cümle 1 (3 sn güçlü kanca)", "Cümle 2", "Cümle 3", "Cümle 4 (Kaydet ve komşuna gönder CTA)"],
  "words": [["SATIR 1", "SATIR 2"], ["HABER 2", "DETAY"], ["HABER 3", "DETAY"], []],
  "cover_lines": ["BEYLİKDÜZÜ", "ÖNE ÇIKAN", "GÜNDEM"],
  "story_poll": {{"tag": "BEYLİKDÜZÜ ANKETİ", "question": "Kısa yerel soru?", "opt_a": "A) Kısa seçenek 1", "opt_b": "B) Kısa seçenek 2"}},
  "cards": [
    {{"tag": "KAMU BİLGİ", "tag_color": "#dc2626", "headline": "Kart 1 Başlık", "bullets": ["Madde 1", "Madde 2"], "source": "Kaynak • Güncel", "footer_cta": "KAYDET →"}},
    {{"tag": "ALTYAPI", "tag_color": "#d97706", "headline": "Kart 2 Başlık", "bullets": ["Madde 1", "Madde 2"], "source": "Kaynak • Güncel", "footer_cta": "KONTROL ET →"}},
    {{"tag": "BELEDİYE", "tag_color": "#0284c7", "headline": "Kart 3 Başlık", "bullets": ["Madde 1", "Madde 2"], "source": "Beylikdüzü Bld.", "footer_cta": "BEYLİKDÜZÜ EKONOMİK"}}
  ]
}}
Doğrulanmış adaylar: {json.dumps(candidates, ensure_ascii=False)}
"""
    payload = {
        'contents': [{'parts': [{'text': prompt}]}],
        'generationConfig': {'responseMimeType': 'application/json', 'temperature': 0.25},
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


def synthesize_voice(full_text, voice_mp3, api_key):
    # Birincil: Gemini 2.5 Flash TTS (ucretsiz katman, 403 engeli yok); yedek: edge-tts
    if api_key:
        tts_url = f'https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-preview-tts:generateContent?key={api_key}'
        tts_payload = {
            'contents': [{'parts': [{'text': f'Haber spikeri tonunda, doğal, net ve akıcı Türkçe ile oku: {full_text}'}]}],
            'generationConfig': {
                'responseModalities': ['AUDIO'],
                'speechConfig': {'voiceConfig': {'prebuiltVoiceConfig': {'voiceName': 'Kore'}}},
            },
        }
        for attempt in range(2):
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
                    ['ffmpeg', '-y', '-f', 's16le', '-ar', '24000', '-ac', '1', '-i', pcm_path, '-c:a', 'libmp3lame', '-b:a', '192k', voice_mp3],
                    check=True,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                os.remove(pcm_path)
                print(f'TTS_OK | engine=gemini | bytes={len(pcm_bytes)}')
                return
            except Exception as exc:
                print(f'TTS_GEMINI_WARN | attempt={attempt + 1} | {exc}')
                time.sleep(4)
    # Yedek: edge-tts
    subprocess.run(
        [sys.executable, '-m', 'edge_tts', '--voice', 'tr-TR-EmelNeural', '--rate=+7%', '--text', full_text, '--write-media', voice_mp3],
        check=True,
    )
    print('TTS_OK | engine=edge_tts')


def build_kenburns_clip(image_path, out_mp4, duration=12):
    cmd = [
        'ffmpeg', '-y', '-loop', '1', '-i', image_path,
        '-vf', "scale=1200:2134:force_original_aspect_ratio=increase,crop=1200:2134,zoompan=z='min(zoom+0.0005,1.12)':d=360:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920:fps=30,format=yuv420p",
        '-t', str(duration), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20', '-an', out_mp4,
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def run_bulletin(pkg, stamp, date_tr):
    photos = [
        os.path.join(BASE_PHOTOS_DIR, 'bulten_guvenlik.jpg'),
        os.path.join(BASE_PHOTOS_DIR, 'bulten_altyapi.jpg'),
        os.path.join(BASE_PHOTOS_DIR, 'bulten_kultur.jpg'),
    ]
    media_rel = []
    for idx, card in enumerate(pkg.get('cards', [])[:3]):
        out_name = f'{stamp}_bulten_{idx + 1}.jpg'
        out_path = os.path.join(MEDIA_DIR, out_name)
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


def run_video(pkg, stamp, slot, api_key=''):
    tmp_dir = os.path.join(ROOT, 'tmp', stamp)
    os.makedirs(tmp_dir, exist_ok=True)
    voice_mp3 = os.path.join(tmp_dir, 'ses.mp3')
    full_text = ' '.join(pkg['sentences'])
    synthesize_voice(full_text, voice_mp3, api_key)

    pool = sorted(glob.glob(os.path.join(BASE_PHOTOS_DIR, '2026-*.jpg')))
    if len(pool) < 4:
        pool = sorted(glob.glob(os.path.join(BASE_PHOTOS_DIR, '*.jpg')))
    clips = []
    for idx in range(len(pkg['sentences'])):
        clip_mp4 = os.path.join(tmp_dir, f's{idx + 1}.mp4')
        build_kenburns_clip(pool[idx % len(pool)], clip_mp4)
        clips.append(clip_mp4)

    out_name = f'{stamp}_{slot}.mp4'
    out_mp4 = os.path.join(MEDIA_DIR, out_name)
    words = pkg.get('words', [])
    scenes = []
    for idx in range(len(pkg['sentences'])):
        w = words[idx] if idx < len(words) else []
        scenes.append({
            'clip': clips[idx],
            'ss': 0,
            'sent': [idx],
            'words': [] if idx == len(pkg['sentences']) - 1 else w,
            'min': 6.5 if idx < len(pkg['sentences']) - 1 else 5.5,
        })

    plan = {
        'out': out_mp4,
        'voice': voice_mp3,
        'sentences': pkg['sentences'],
        'scenes': scenes,
        'brand_name': 'BEYLİKDÜZÜ EKONOMİK',
        'handle': '@beylikduzuekonomik',
        'brand_pos': 'tl',
        'band': f'BEYLİKDÜZÜ {slot.upper()}',
        'source': 'Kaynak: Beylikdüzü Bld. & Market Araştırmaları',
        'close_line': 'Kaydet, komşuna gönder!',
        'cover': {'lines': pkg.get('cover_lines', ['BEYLİKDÜZÜ', 'GÜNDEM', 'ÖZETİ']), 'accent': 1, 'size': 116, 'dur': 1.6},
        'word_size': 80,
        'music_vol': 0.14,
    }
    plan_path = os.path.join(tmp_dir, 'plan.json')
    with open(plan_path, 'w', encoding='utf-8') as f:
        json.dump(plan, f, ensure_ascii=False, indent=2)

    render_script = os.path.join(ENGINE_DIR, 'tan_reels_render.py')
    subprocess.run([sys.executable, render_script, plan_path], check=True)
    cover_name = f'{stamp}_{slot}_kapak.jpg'
    src_cover = out_mp4.replace('.mp4', '_kapak.jpg')
    if os.path.isfile(src_cover):
        os.replace(src_cover, os.path.join(MEDIA_DIR, cover_name))
    return 'REELS', [f'media/{out_name}'], f'media/{cover_name}'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--slot', default='bulten', choices=['sabah', 'bulten', 'ogle', 'aksam', 'dry_run'])
    args = parser.parse_args()

    if args.slot == 'dry_run':
        site_builder.build()
        print('DRY_RUN_OK')
        return

    with open(DATA_FILE, encoding='utf-8') as f:
        posts = json.load(f)
    existing_titles = {p.get('title', '') for p in posts}

    candidates = fetch_candidates(existing_titles)
    api_key = os.environ.get('GEMINI_API_KEY', '').strip()
    if not api_key or not candidates:
        print('PIPELINE_SKIPPED: GEMINI_API_KEY veya yeni aday haber eksik; mevcut site derleniyor.')
        site_builder.build()
        return

    pkg = generate_with_gemini(args.slot, candidates, api_key)
    tr_now = datetime.now(timezone(timedelta(hours=3)))
    date_iso = tr_now.strftime('%Y-%m-%d')
    date_tr = tr_now.strftime('%d.%m.%Y')
    stamp = tr_now.strftime('%Y-%m-%d_%H%M')
    slug = f"{date_iso}-{re.sub(r'[^a-z0-9-]+', '-', pkg['slug'].lower()).strip('-')}"

    if args.slot == 'bulten':
        media_type, media_rel, cover_rel = run_bulletin(pkg, stamp, date_tr)
    else:
        media_type, media_rel, cover_rel = run_video(pkg, stamp, args.slot, api_key)

    # Her slot icin otomatik 9:16 Instagram Story + Anket karti uret
    story_rel = None
    try:
        poll = pkg.get('story_poll') or {}
        story_name = f'{stamp}_story.jpg'
        story_path = os.path.join(MEDIA_DIR, story_name)
        story_photo = os.path.join(BASE_PHOTOS_DIR, 'bulten_kultur.jpg')
        if not os.path.isfile(story_photo):
            pool = sorted(glob.glob(os.path.join(BASE_PHOTOS_DIR, '*.jpg')))
            story_photo = pool[0] if pool else ''
        if story_photo:
            tan_kart_render.render_story_card({
                'photo': story_photo,
                'tag': poll.get('tag', 'BEYLİKDÜZÜ ANKETİ'),
                'question': poll.get('question', pkg['title']),
                'opt_a': poll.get('opt_a', 'A) Faydalı / Katılıyorum'),
                'opt_b': poll.get('opt_b', 'B) Eksik / Katılmıyorum'),
                'outputs': [story_path],
            })
            story_rel = f'media/{story_name}'
    except Exception as exc:
        print(f'STORY_WARN | {exc}')

    posts.insert(0, {
        'slug': slug,
        'date': date_iso,
        'category': pkg['category'],
        'title': pkg['title'],
        'direct_answer': pkg['direct_answer'],
        'table': pkg.get('table', []),
        'faq': pkg.get('faq', []),
        'media': media_rel,
        'instagram_url': '',
    })
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(posts, f, ensure_ascii=False, indent=2)

    site_builder.build()

    with open(PENDING_FILE, 'w', encoding='utf-8') as pf:
        json.dump({
            'media_type': media_type,
            'media': media_rel,
            'cover': cover_rel,
            'story': story_rel,
            'caption': pkg['ig_caption'],
            'blog_slug': slug,
            'title': pkg['title'],
        }, pf, ensure_ascii=False, indent=2)
    print(f'PIPELINE_OK | type={media_type} | slug={slug}')


if __name__ == '__main__':
    main()
