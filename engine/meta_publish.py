#!/usr/bin/env python3
# TAN Medya — Meta Instagram & Facebook Graph API Yayinlayicisi (Sifir Tarayici)
# Kullanım: python engine/meta_publish.py
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
ENGINE_DIR = os.path.dirname(os.path.abspath(__file__))
if ENGINE_DIR not in sys.path:
    sys.path.insert(0, ENGINE_DIR)
import report_builder
PENDING_FILE = os.path.join(ROOT, 'pending_publish.json')


def wait_for_cdn(url, timeout_s=90):
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            req = urllib.request.Request(url, method='HEAD')
            with urllib.request.urlopen(req, timeout=10) as resp:
                if resp.status == 200:
                    return True
        except Exception:
            pass
        time.sleep(5)
    return False


def graph_post(path, payload):
    url = f'https://graph.facebook.com/v21.0/{path.lstrip("/")}'
    data = urllib.parse.urlencode(payload).encode('utf-8')
    req = urllib.request.Request(url, data=data, method='POST')
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode('utf-8'))


def graph_get(path, params):
    qs = urllib.parse.urlencode(params)
    url = f'https://graph.facebook.com/v21.0/{path.lstrip("/")}?{qs}'
    with urllib.request.urlopen(url, timeout=20) as resp:
        return json.loads(resp.read().decode('utf-8'))


def wait_container_ready(container_id, token, timeout_s=120):
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        res = graph_get(container_id, {'fields': 'status_code', 'access_token': token})
        if res.get('status_code') == 'FINISHED':
            return True
        if res.get('status_code') == 'ERROR':
            raise RuntimeError(f'IG container hatasi: {res}')
        time.sleep(5)
    raise TimeoutError('IG container isleme suresi doldu.')


# Resmi dogrulanmis Instagram yer bildirimi kimligi (Beylikduzu • 34520 • 86,1 B gonderi)
DEFAULT_LOCATION_ID = os.environ.get('IG_LOCATION_ID', '771188373063768')

# Kesin kural: Tanitilan mekan/market/AVM icin zorunlu konum+mekan hashtagleri ve guvenli kose user_tags haritasi
VENUE_DISCOVERY_MAP = [
    ('watsons', '#watsons', 'watsonsturkiye'),
    ('şok', '#şokmarket', 'sokmarketler'),
    ('bim', '#bim', 'bimturkiye'),
    ('a101', '#a101', 'a101iletisim'),
    ('migros', '#migros', 'migros_tr'),
    ('gratis', '#gratis', 'gratistr'),
    ('rossmann', '#rossmannturkiye', 'rossmannturkiye'),
    ('marmara park', '#marmarapark', 'marmaraparkavm'),
    ('perlavista', '#perlavista', 'perlavistaavm'),
    ('yaşam vadisi', '#yaşamvadisi', ''),
    ('baksm', '#baksm', ''),
    ('tüyap', '#tüyap', ''),
    ('beylikdüzü belediyesi', '#beylikdüzübelediyesi', 'beylikduzubelediyesi'),
]

# Gorselin ortasini ve yuzleri kapatmayan 4 guvenli kose koordinati (0..1)
SAFE_CORNER_COORDS = [
    (0.12, 0.86),
    (0.86, 0.86),
    (0.12, 0.14),
    (0.86, 0.14),
]


def ensure_discovery_caption(caption, title=''):
    # Her yayinda #istanbul, #beylikdüzü ve tanitilan mekan/market/AVM hashtaglerini zorunlu kil
    low = f'{title} {caption}'.lower()
    needed = ['#istanbul', '#beylikdüzü', '#beylikduzuekonomik']
    for kw, tag, _ in VENUE_DISCOVERY_MAP:
        if kw in low:
            needed.append(tag)
    missing = [t for t in needed if t.lower() not in caption.lower()]
    if missing:
        sep = ' ' if caption.rstrip().endswith('#') or '#' in caption.splitlines()[-1] else '\n\n'
        caption = caption.rstrip() + sep + ' '.join(missing)
    return caption


def build_corner_user_tags(job):
    # Explicit user_tags verilmisse onu kullan; yoksa caption/title icindeki mekan/marketlerden otomatik uret
    if job.get('user_tags'):
        return job['user_tags']
    low = f"{job.get('title', '')} {job.get('caption', '')}".lower()
    handles = []
    for kw, _, handle in VENUE_DISCOVERY_MAP:
        if kw in low and handle and handle not in handles:
            handles.append(handle)
    tags = []
    for idx, username in enumerate(handles[:len(SAFE_CORNER_COORDS)]):
        x, y = SAFE_CORNER_COORDS[idx]
        tags.append({'username': username, 'x': x, 'y': y})
    return tags


def graph_post_with_tag_fallback(path, payload):
    # location_id / collaborators / user_tags sirali guvenli gecis: bir alan kisitliysa yalnizca onu cikarip yayini tamamla
    cur = dict(payload)
    for opt_key in ('collaborators', 'user_tags', 'location_id'):
        try:
            return graph_post(path, cur)
        except urllib.error.HTTPError as exc:
            err_body = ''
            try:
                err_body = exc.read().decode('utf-8', errors='replace')[:220]
            except Exception:
                pass
            if opt_key in cur:
                print(f'META_OPT_FALLBACK | key={opt_key} | code={exc.code} | {err_body}')
                cur.pop(opt_key, None)
                continue
            raise
    return graph_post(path, cur)


def load_local_env():
    env_path = os.path.join(ROOT, '.env.local')
    if not os.path.isfile(env_path):
        return
    with open(env_path, encoding='utf-8') as ef:
        for line in ef:
            s = line.strip()
            if s and not s.startswith('#') and '=' in s:
                k, v = s.split('=', 1)
                k, v = k.strip(), v.strip()
                if k and v and not os.environ.get(k):
                    os.environ[k] = v


def main():
    load_local_env()
    if not os.path.isfile(PENDING_FILE):
        print('META_SKIPPED: Yayinlanacak yeni icerik yok.')
        return

    token = os.environ.get('META_GRAPH_TOKEN', '').strip()
    ig_id = os.environ.get('IG_BUSINESS_ID', '').strip()
    fb_page_id = os.environ.get('FB_PAGE_ID', '').strip()
    base_url = os.environ.get('SITE_BASE_URL', 'https://beylikduzu-ekonomik.vercel.app').rstrip('/')

    if not token or not ig_id:
        print('META_SKIPPED: META_GRAPH_TOKEN veya IG_BUSINESS_ID GitHub Secrets icinde tanimli degil.')
        return

    with open(PENDING_FILE, encoding='utf-8') as f:
        job = json.load(f)

    # ONAY KILIDI: Kullanici onayi olmadan Instagram'a hicbir sey gonderilmez
    if job.get('approved') is not True:
        print('META_BLOCKED: Icerik onaylanmamis. Yayin icin: py -3.14 engine\\onayla.py <stamp>')
        return

    media_urls = [f"{base_url}/{m.lstrip('/')}" for m in job['media']]
    for u in media_urls:
        if not wait_for_cdn(u):
            print(f'META_WARN: CDN erisimi zaman asimina ugradi: {u}')
            return

    caption = ensure_discovery_caption(job.get('caption', ''), job.get('title', ''))
    corner_tags = build_corner_user_tags(job)
    location_id = str(job.get('location_id') or DEFAULT_LOCATION_ID).strip()
    collaborators = job.get('collaborators') or [t['username'] for t in corner_tags[:2]]

    ig_pub_id = ''
    ig_permalink = ''
    if job['media_type'] == 'REELS':
        params = {
            'media_type': 'REELS',
            'video_url': media_urls[0],
            'caption': caption,
            'share_to_feed': 'true',
            'access_token': token,
        }
        if location_id:
            params['location_id'] = location_id
        if corner_tags:
            params['user_tags'] = json.dumps(corner_tags)
        if collaborators:
            params['collaborators'] = json.dumps(collaborators)
        if job.get('cover'):
            cover_url = f"{base_url}/{job['cover'].lstrip('/')}"
            if wait_for_cdn(cover_url, timeout_s=60):
                params['cover_url'] = cover_url
        cid = graph_post_with_tag_fallback(f'{ig_id}/media', params)['id']
        wait_container_ready(cid, token)
        pub = graph_post(f'{ig_id}/media_publish', {'creation_id': cid, 'access_token': token})
        ig_pub_id = pub.get('id', '')
        print(f"IG_REELS_PUBLISHED | id={ig_pub_id} | loc={location_id} | corner_tags={len(corner_tags)}")
    else:
        child_ids = []
        for idx, u in enumerate(media_urls):
            c_params = {'image_url': u, 'is_carousel_item': 'true', 'access_token': token}
            # Ilk kapak slaytinda tanitilan mekan/marketleri gorselin ortasini kapatmayan kose koordinatlarina etiketle
            if idx == 0 and corner_tags:
                c_params['user_tags'] = json.dumps(corner_tags)
            c = graph_post_with_tag_fallback(f'{ig_id}/media', c_params)['id']
            wait_container_ready(c, token, timeout_s=60)
            child_ids.append(c)
        parent_params = {
            'media_type': 'CAROUSEL',
            'children': ','.join(child_ids),
            'caption': caption,
            'access_token': token,
        }
        if location_id:
            parent_params['location_id'] = location_id
        if collaborators:
            parent_params['collaborators'] = json.dumps(collaborators)
        parent = graph_post_with_tag_fallback(f'{ig_id}/media', parent_params)['id']
        wait_container_ready(parent, token, timeout_s=60)
        pub = graph_post(f'{ig_id}/media_publish', {'creation_id': parent, 'access_token': token})
        ig_pub_id = pub.get('id', '')
        print(f"IG_CAROUSEL_PUBLISHED | id={ig_pub_id} | loc={location_id} | corner_tags={len(corner_tags)}")

    if ig_pub_id:
        try:
            meta_info = graph_get(ig_pub_id, {'fields': 'permalink', 'access_token': token})
            ig_permalink = meta_info.get('permalink', '')
        except Exception:
            pass

    # Instagram Story (9:16 Anket / Etkilesim karti) otomatik yayini
    story_pub_id = ''
    if job.get('story'):
        try:
            story_url = f"{base_url}/{job['story'].lstrip('/')}"
            if wait_for_cdn(story_url, timeout_s=60):
                scid = graph_post(
                    f'{ig_id}/media',
                    {'media_type': 'STORIES', 'image_url': story_url, 'access_token': token},
                )['id']
                wait_container_ready(scid, token, timeout_s=60)
                spub = graph_post(f'{ig_id}/media_publish', {'creation_id': scid, 'access_token': token})
                story_pub_id = spub.get('id', '')
                print(f"IG_STORY_PUBLISHED | id={story_pub_id}")
        except Exception as exc:
            print(f'STORY_PUB_WARN: {exc}')

    # Tiklanabilir yayin raporunu otomatik guncelle (Z:\Gemini_Gorseller + sag panel)
    try:
        report_builder.record_instagram_publish(
            job.get('blog_slug', ''),
            ig_id=ig_pub_id,
            ig_permalink=ig_permalink,
            story_rel=job.get('story') or '',
            story_id=story_pub_id,
        )
    except Exception as exc:
        print(f'REPORT_PUB_WARN: {exc}')

    # Facebook Sayfasina otomatik paylasim kullanici talimatiyla devre disi birakildi (yalnizca Instagram + GEO Blog).

    # Yayin tamamlandiktan sonra cift paylasimi onlemek icin kuyruk dosyasini temizle
    try:
        os.remove(PENDING_FILE)
    except OSError:
        pass


if __name__ == '__main__':
    main()
