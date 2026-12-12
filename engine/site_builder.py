#!/usr/bin/env python3
# TAN Medya — Beylikduzu Ekonomik GEO + SEO Statik Site Derleyicisi
# Kullanım: python engine/site_builder.py
import html
import json
import os
from datetime import datetime, timezone

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
PUBLIC_DIR = os.path.join(ROOT, 'public')
DATA_FILE = os.path.join(PUBLIC_DIR, 'data', 'posts.json')
BASE_URL = os.environ.get('SITE_BASE_URL', 'https://beylikduzu-ekonomik.vercel.app').rstrip('/')

SAME_AS = [
    'https://www.instagram.com/beylikduzuekonomik/',
    'https://www.threads.com/@beylikduzuekonomik',
    'https://www.facebook.com/profile.php?id=61597005497766',
]

CSS = """
:root { --bg:#faf9f6; --ink:#0f172a; --muted:#475569; --line:#e2ded5; --accent:#c81e32; --card:#ffffff; }
* { box-sizing:border-box; }
body { margin:0; font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif; background:var(--bg); color:var(--ink); line-height:1.65; }
header { background:#fff; border-bottom:1px solid var(--line); padding:18px 24px; }
.wrap { max-width:980px; margin:0 auto; padding:24px; }
.brand { display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:12px; max-width:980px; margin:0 auto; }
.brand a { text-decoration:none; color:var(--ink); font-weight:800; font-size:1.2rem; letter-spacing:-0.02em; }
.nav-links a { text-decoration:none; color:#1d4ed8; font-weight:600; margin-left:16px; font-size:0.95rem; }
.hero { padding:28px 0 18px; border-bottom:1px solid var(--line); margin-bottom:28px; }
.hero h1 { margin:0 0 10px; font-size:2rem; line-height:1.2; }
.grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(300px,1fr)); gap:22px; }
.card { background:var(--card); border:1px solid var(--line); border-radius:14px; overflow:hidden; display:flex; flex-direction:column; }
.card img { width:100%; aspect-ratio:4/5; object-fit:cover; display:block; }
.card-body { padding:18px 20px 22px; flex:1; display:flex; flex-direction:column; }
.tag { display:inline-block; background:var(--accent); color:#fff; font-size:0.75rem; font-weight:800; padding:4px 10px; border-radius:6px; margin-bottom:10px; width:fit-content; }
.card h2 { margin:0 0 10px; font-size:1.2rem; line-height:1.35; }
.card p { margin:0 0 16px; color:var(--muted); font-size:0.95rem; }
.btn { margin-top:auto; display:inline-block; text-decoration:none; color:#1d4ed8; font-weight:700; font-size:0.95rem; }
.answer-box { background:#fff; border-left:4px solid var(--accent); padding:18px 22px; border-radius:8px; border-top:1px solid var(--line); border-right:1px solid var(--line); border-bottom:1px solid var(--line); margin:20px 0; }
table { width:100%; border-collapse:collapse; background:#fff; margin:20px 0; border:1px solid var(--line); }
th,td { text-align:left; padding:12px 14px; border-bottom:1px solid var(--line); font-size:0.95rem; }
th { background:#f3f0e8; font-weight:700; }
.gallery { display:grid; grid-template-columns:repeat(auto-fit,minmax(240px,1fr)); gap:14px; margin:22px 0; }
.gallery img { width:100%; border-radius:10px; border:1px solid var(--line); }
footer { border-top:1px solid var(--line); padding:24px; text-align:center; color:var(--muted); font-size:0.9rem; margin-top:42px; }
"""


def org_schema():
    return {
        '@context': 'https://schema.org',
        '@type': 'NewsMediaOrganization',
        'name': 'Beylikdüzü Ekonomik',
        'url': BASE_URL,
        'parentOrganization': {
            '@type': 'Organization',
            'name': 'TAN Medya',
            'url': 'https://medyayonetimi.com.tr/',
        },
        'sameAs': SAME_AS,
        'areaServed': {'@type': 'AdministrativeArea', 'name': 'Beylikdüzü, İstanbul'},
    }


def render_shell(title, description, body_html, json_ld_list, canonical):
    ld_scripts = '\n'.join(
        f'<script type="application/ld+json">{json.dumps(item, ensure_ascii=False)}</script>'
        for item in json_ld_list
    )
    return f"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(description)}">
<link rel="canonical" href="{html.escape(canonical)}">
<style>{CSS}</style>
{ld_scripts}
</head>
<body>
<header>
  <div class="brand">
    <a href="{BASE_URL}/">BEYLİKDÜZÜ EKONOMİK</a>
    <nav class="nav-links">
      <a href="https://www.instagram.com/beylikduzuekonomik/" target="_blank" rel="noopener">Instagram</a>
      <a href="https://www.threads.com/@beylikduzuekonomik" target="_blank" rel="noopener">Threads</a>
      <a href="https://www.facebook.com/profile.php?id=61597005497766" target="_blank" rel="noopener">Facebook</a>
    </nav>
  </div>
</header>
<main class="wrap">{body_html}</main>
<footer>Beylikdüzü Ekonomik • TAN Medya Yerel Ekonomi &amp; Kamu Bilgi Merkezi</footer>
</body>
</html>"""


def build():
    with open(DATA_FILE, encoding='utf-8') as f:
        posts = json.load(f)

    posts = sorted(posts, key=lambda p: p.get('date', ''), reverse=True)
    sitemap_urls = [f'{BASE_URL}/']

    # Ana sayfa kartları
    cards_html = []
    for p in posts:
        slug = p['slug']
        post_url = f'{BASE_URL}/posts/{slug}/'
        sitemap_urls.append(post_url)
        first_media = p['media'][0] if p.get('media') else ''
        if first_media.lower().endswith('.mp4'):
            cover_rel = first_media[:-4] + '_kapak.jpg'
            if os.path.isfile(os.path.join(PUBLIC_DIR, cover_rel)):
                img_tag = f'<img src="{BASE_URL}/{html.escape(cover_rel)}" alt="{html.escape(p["title"])}" loading="lazy">'
            else:
                img_tag = f'<video controls playsinline preload="metadata" style="width:100%;aspect-ratio:9/16;object-fit:cover;display:block;background:#0f172a" src="{BASE_URL}/{html.escape(first_media)}"></video>'
        elif first_media:
            img_tag = f'<img src="{BASE_URL}/{html.escape(first_media)}" alt="{html.escape(p["title"])}" loading="lazy">'
        else:
            img_tag = ''
        cards_html.append(f"""
        <article class="card">
          {img_tag}
          <div class="card-body">
            <span class="tag">{html.escape(p['category'])} • {html.escape(p['date'])}</span>
            <h2>{html.escape(p['title'])}</h2>
            <p>{html.escape(p['direct_answer'])}</p>
            <a class="btn" href="/posts/{html.escape(slug)}/">Detayları ve Tabloyu Gör →</a>
          </div>
        </article>""")

        # Tekil yazı sayfası (GEO Answer-First + Veri Tablosu + SSS + JSON-LD)
        post_dir = os.path.join(PUBLIC_DIR, 'posts', slug)
        os.makedirs(post_dir, exist_ok=True)
        table_rows = p.get('table', [])
        table_html = ''
        if table_rows:
            ths = ''.join(f'<th>{html.escape(c)}</th>' for c in table_rows[0])
            trs = ''.join('<tr>' + ''.join(f'<td>{html.escape(c)}</td>' for c in r) + '</tr>' for r in table_rows[1:])
            table_html = f'<h2>Doğrulanmış Veri Tablosu</h2><table><thead><tr>{ths}</tr></thead><tbody>{trs}</tbody></table>'

        faq_html = ''
        if p.get('faq'):
            faq_parts = []
            for item in p['faq']:
                if not isinstance(item, dict):
                    continue
                q_txt = item.get('q') or item.get('question') or ''
                a_txt = item.get('a') or item.get('answer') or ''
                if q_txt and a_txt:
                    faq_parts.append(f'<h3>{html.escape(str(q_txt))}</h3><p>{html.escape(str(a_txt))}</p>')
            if faq_parts:
                faq_html = f'<h2>Sıkça Sorulan Sorular</h2>{"".join(faq_parts)}'

        vids = ''.join(
            f'<video controls playsinline preload="metadata" poster="{BASE_URL}/{html.escape(m[:-4] + "_kapak.jpg")}" style="width:100%;max-width:420px;border-radius:12px;border:1px solid var(--line);display:block;margin:18px 0" src="{BASE_URL}/{html.escape(m)}"></video>'
            for m in p.get('media', [])
            if m.lower().endswith('.mp4')
        )
        imgs = ''.join(
            f'<img src="{BASE_URL}/{html.escape(m)}" alt="{html.escape(p["title"])}">'
            for m in p.get('media', [])
            if m.lower().endswith(('.jpg', '.jpeg', '.png'))
        )
        gallery_html = f'{vids}<div class="gallery">{imgs}</div>' if imgs else vids
        ig_link = f'<p><a href="{html.escape(p["instagram_url"])}" target="_blank" rel="noopener">Instagram Yayınını Görüntüle →</a></p>' if p.get('instagram_url') else ''

        article_body = f"""
        <p><a href="/">← Tüm Beylikdüzü Haberleri</a></p>
        <span class="tag">{html.escape(p['category'])} • {html.escape(p['date'])}</span>
        <h1>{html.escape(p['title'])}</h1>
        <div class="answer-box"><strong>Kısa Özet:</strong> {html.escape(p['direct_answer'])}</div>
        {gallery_html}
        {table_html}
        {faq_html}
        {ig_link}
        """
        article_schema = {
            '@context': 'https://schema.org',
            '@type': 'NewsArticle',
            'headline': p['title'],
            'datePublished': f'{p["date"]}T09:00:00+03:00',
            'dateModified': f'{p["date"]}T09:00:00+03:00',
            'contentLocation': {'@type': 'Place', 'name': 'Beylikdüzü, İstanbul'},
            'publisher': org_schema(),
        }
        post_html = render_shell(
            f"{p['title']} | Beylikdüzü Ekonomik",
            p['direct_answer'][:155],
            article_body,
            [org_schema(), article_schema],
            post_url,
        )
        with open(os.path.join(post_dir, 'index.html'), 'w', encoding='utf-8') as pf:
            pf.write(post_html)

    home_body = f"""
    <section class="hero">
      <h1>Beylikdüzü'nde Cüzdanı Koruyan Günlük Ekonomi &amp; Kamu Bülteni</h1>
      <p>Beylikdüzü Market Araştırmaları, belediye duyuruları, altyapı bilgilendirmeleri ve doğrulanmış yerel gündem merkezi.</p>
    </section>
    <section class="grid">{''.join(cards_html)}</section>
    """
    home_html = render_shell(
        'Beylikdüzü Ekonomik | İndirim, Market Araştırmaları ve Yerel Gündem',
        'Beylikdüzü Market Araştırmaları, güncel indirimler, belediye duyuruları ve günlük kamu haber bülteni.',
        home_body,
        [org_schema()],
        f'{BASE_URL}/',
    )
    with open(os.path.join(PUBLIC_DIR, 'index.html'), 'w', encoding='utf-8') as hf:
        hf.write(home_html)

    # Sitemap.xml ve Robots.txt
    now_iso = datetime.now(timezone.utc).strftime('%Y-%m-%d')
    url_nodes = ''.join(
        f'<url><loc>{html.escape(u)}</loc><lastmod>{now_iso}</lastmod></url>'
        for u in sitemap_urls
    )
    sitemap = f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{url_nodes}</urlset>'
    with open(os.path.join(PUBLIC_DIR, 'sitemap.xml'), 'w', encoding='utf-8') as sf:
        sf.write(sitemap)

    with open(os.path.join(PUBLIC_DIR, 'robots.txt'), 'w', encoding='utf-8') as rf:
        rf.write(f'User-agent: *\nAllow: /\nSitemap: {BASE_URL}/sitemap.xml\n')

    print(f'SITE_BUILD_OK | yazi={len(posts)}')


if __name__ == '__main__':
    build()
