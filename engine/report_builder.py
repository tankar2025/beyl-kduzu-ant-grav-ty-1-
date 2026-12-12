#!/usr/bin/env python3
# TAN Medya — Beylikduzu Ekonomik Otomatik Tiklanabilir Yayin & Medya Raporu Ureticisi
import json
import os
from datetime import datetime, timedelta, timezone

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
PUBLIC_DIR = os.path.join(ROOT, 'public')
DATA_FILE = os.path.join(PUBLIC_DIR, 'data', 'posts.json')
BASE_URL = os.environ.get('SITE_BASE_URL', 'https://beylikduzu-ekonomik.vercel.app').rstrip('/')

REPORT_TARGETS = [
    r'Z:\Gemini_Gorseller\BEYLIKDUZU_YAYIN_RAPORU.md',
    r'C:\Users\Lenovo\.gemini\antigravity\brain\d04a8a9b-1ddb-4ca6-ba3a-11535a9cdc88\BEYLIKDUZU_YAYIN_RAPORU.md',
]


def _file_link(abs_path):
    norm = abs_path.replace('\\', '/')
    name = os.path.basename(abs_path)
    return f'[{name}](file:///{norm})'


def record_instagram_publish(blog_slug, ig_id='', ig_permalink='', story_rel='', story_id=''):
    if not os.path.isfile(DATA_FILE):
        return
    with open(DATA_FILE, encoding='utf-8') as f:
        posts = json.load(f)
    for p in posts:
        if p.get('slug') == blog_slug:
            if ig_permalink:
                p['instagram_url'] = ig_permalink
            if ig_id:
                p['instagram_id'] = str(ig_id)
            if story_rel:
                p['story_media'] = story_rel
            if story_id:
                p['story_id'] = str(story_id)
            break
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(posts, f, ensure_ascii=False, indent=2)
    write_report()


def write_report():
    if not os.path.isfile(DATA_FILE):
        return
    with open(DATA_FILE, encoding='utf-8') as f:
        posts = json.load(f)

    now_tr = datetime.now(timezone(timedelta(hours=3))).strftime('%d.%m.%Y %H:%M')
    lines = [
        '# Beylikdüzü Ekonomik — Canlı Yayın ve Medya Raporu',
        '',
        f'> **Son Güncelleme:** `{now_tr}` (Türkiye saati) · **Aktif Kanallar:** Instagram (`@beylikduzuekonomik`) + SEO/GEO Blog (`{BASE_URL}`)',
        '> Bu rapor her otomatik üretim ve Instagram paylaşımından sonra kendiliğinden güncellenir; tüm dosya ve web bağlantıları tek tıkla açılır.',
        '',
        '## Hızlı Erişim',
        f'- **Instagram Hesabı:** [@beylikduzuekonomik](https://www.instagram.com/beylikduzuekonomik/)',
        f'- **Canlı SEO/GEO Blog:** [{BASE_URL}]({BASE_URL})',
        '- **Çalışma Günlüğü (Log):** [yerel_otomasyon.log](file:///Z:/TANMedya/beylikduzu-ekonomik-bulut/tmp/yerel_otomasyon.log)',
        '- **Kurulum & Teslim Özeti:** [BEYLIKDUZU_EKONOMIK_INSTAGRAM_OTOMASYON_TESLIM.md](file:///Z:/Gemini_Gorseller/BEYLIKDUZU_EKONOMIK_INSTAGRAM_OTOMASYON_TESLIM.md)',
        '',
        '## Üretilen ve Yayınlanan İçerikler',
        '',
        '| Tarih | Başlık & Canlı Blog | Instagram Yayını | Üretilen Yerel Dosyalar |',
        '| :--- | :--- | :--- | :--- |',
    ]

    for p in posts:
        date_str = p.get('date', '')
        title = p.get('title', '').replace('|', '-')
        slug = p.get('slug', '')
        blog_url = f'{BASE_URL}/posts/{slug}'
        blog_cell = f'[{title}]({blog_url})'

        ig_url = p.get('instagram_url', '')
        ig_id = p.get('instagram_id', '')
        story_id = p.get('story_id', '')
        if ig_url:
            ig_cell = f'[Instagram Yayını]({ig_url})'
        elif ig_id:
            ig_cell = f'[Yayında (`id:{ig_id}`)](https://www.instagram.com/beylikduzuekonomik/)'
        else:
            ig_cell = 'Yalnızca Blog (Token öncesi)'
        if story_id:
            ig_cell += f' + Story (`{story_id}`)'

        file_links = []
        for rel in p.get('media', []):
            abs_m = os.path.join(PUBLIC_DIR, rel.replace('/', os.sep))
            if os.path.isfile(abs_m):
                file_links.append(_file_link(abs_m))
            if rel.lower().endswith('.mp4'):
                abs_cov = os.path.join(PUBLIC_DIR, (rel[:-4] + '_kapak.jpg').replace('/', os.sep))
                if os.path.isfile(abs_cov):
                    file_links.append(_file_link(abs_cov))
        if p.get('story_media'):
            abs_st = os.path.join(PUBLIC_DIR, p['story_media'].replace('/', os.sep))
            if os.path.isfile(abs_st):
                file_links.append(_file_link(abs_st))
        files_cell = '<br>'.join(file_links) if file_links else '-'
        lines.append(f'| {date_str} | {blog_cell} | {ig_cell} | {files_cell} |')

    lines += [
        '',
        '## Günlük Otomatik Saatler (Windows Görev Zamanlayıcısı)',
        '- `09:00` — Sabah Reels + 9:16 Story Anket Kartı + GEO Blog',
        '- `11:00` — 3 Kartlı Haber Bülteni + 9:16 Story Anket Kartı + GEO Blog',
        '- `13:00` — Öğle Market Araştırmaları Reels + 9:16 Story Anket Kartı + GEO Blog',
        '- `16:30` — 3 Kartlı Haber Bülteni + 9:16 Story Anket Kartı + GEO Blog',
        '- `19:30` — Akşam Reels + 9:16 Story Anket Kartı + GEO Blog',
        '',
    ]

    content = '\n'.join(lines)
    for target in REPORT_TARGETS:
        try:
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, 'w', encoding='utf-8') as rf:
                rf.write(content)
        except Exception as exc:
            print(f'REPORT_WARN | {target} | {exc}')
    print(f'REPORT_OK | kayit={len(posts)}')


if __name__ == '__main__':
    write_report()
