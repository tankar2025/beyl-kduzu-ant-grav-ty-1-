#!/usr/bin/env python3
# TAN Medya — Beylikduzu Ekonomik Kadin Dergi Ek Uretim Render Motoru
# Ultra HD pembe traverten & ipek zemin uzerine:
#   - 9:16 Hikaye (1080x1920)
#   - 3 slaytlik 4:5 dergi serisi (1080x1350)
#   - 1:1 kare akis kapagi (1080x1080)
#   - Tam Instagram yayin paketi (.txt) + tekrarsiz urun gecmisi kaydi
import json
import os
import shutil
import sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
FONTS_DIR = os.path.join(ROOT, 'assets', 'fonts')
LOGO_PATH = r'Z:\TANMedya\logo\tanmedya_social.png'

# Zorunlu renk paleti (BEYLIKDUZU_EKONOMIK_EK_URETIM_PLANI.md)
COL_HEADLINE = '#9C3658'     # Koyu gul pembesi (beyaz dis konturlu)
COL_OUTLINE = '#FFFFFF'      # Belirgin beyaz dis kontur
COL_INFO = '#1D6F6A'         # Adacayi-turkuaz (urun adi, tarih, Beylikduzu market)
COL_PRICE = '#D1495B'        # Mercan-terakota (fiyat ve indirim rakamlari)
COL_TIP = '#7A2448'          # Murdum-gul (kadinlara ozel kullanim tuyosu)
COL_BLUSH_BG = (255, 246, 249, 224)
COL_BLUSH_PILL = (255, 248, 251, 228)
COL_ROSE_BORDER = (224, 174, 190, 175)


def load_font(filename, size, weight=None):
    path = os.path.join(FONTS_DIR, filename)
    ft = ImageFont.truetype(path, size)
    if weight is not None:
        try:
            ft.set_variation_by_axes([weight])
        except Exception:
            try:
                ft.set_variation_by_name(str(weight).encode())
            except Exception:
                pass
    return ft


def wrap_text(draw, text, font, max_w):
    lines = []
    cur = ''
    for word in text.split():
        cand = f'{cur} {word}'.strip()
        if draw.textlength(cand, font=font) > max_w and cur:
            lines.append(cur)
            cur = word
        else:
            cur = cand
    if cur:
        lines.append(cur)
    return lines


def draw_instagram_icon(draw, x, y, size, color):
    # Sade minimal Instagram kamera ikonu
    r = max(4, int(size * 0.26))
    lw = max(2, int(size * 0.10))
    draw.rounded_rectangle([x, y, x + size, y + size], radius=r, outline=color, width=lw)
    cx, cy = x + size / 2.0, y + size / 2.0
    ir = size * 0.24
    draw.ellipse([cx - ir, cy - ir, cx + ir, cy + ir], outline=color, width=lw)
    dr = max(1.5, size * 0.065)
    dx, dy = x + size * 0.74, y + size * 0.26
    draw.ellipse([dx - dr, dy - dr, dx + dr, dy + dr], fill=color)


def draw_outlined_headline(canvas, xy, text, font, fill=COL_HEADLINE, outline=COL_OUTLINE, stroke_w=5, anchor='la'):
    # Net, keskin beyaz dis konturlu koyu gul pembesi baslik (gri hale/golge olmadan)
    d = ImageDraw.Draw(canvas)
    d.text(xy, text, font=font, fill=fill, anchor=anchor, stroke_width=stroke_w, stroke_fill=outline)


def paste_tan_signature(canvas, right_x, bottom_y, target_w=96):
    # Resmi TAN Medya logosu — orijinal renk ve oranlari %100 korunur
    if not os.path.isfile(LOGO_PATH):
        return
    logo = Image.open(LOGO_PATH).convert('RGBA')
    ratio = target_w / float(logo.width)
    target_h = max(1, int(round(logo.height * ratio)))
    logo_sm = logo.resize((target_w, target_h), Image.Resampling.LANCZOS)
    # Ince yuvarlatilmis kenar maskesi (logo rengi ve icerigi bozulmadan)
    mask = Image.new('L', (target_w, target_h), 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle([0, 0, target_w, target_h], radius=8, fill=242)
    logo_sm.putalpha(mask)
    canvas.alpha_composite(logo_sm, (int(right_x - target_w), int(bottom_y - target_h)))


def build_base_canvas(bg_path, w, h, top_y, date_tr, category):
    bg = Image.open(bg_path).convert('RGB')
    canvas = ImageOps.fit(bg, (w, h), method=Image.Resampling.LANCZOS, centering=(0.5, 0.36)).convert('RGBA')

    # Alt yari icin yumusak acik pembe aydinlik degrade (asla siyah/karanlik yok!)
    grad = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    start_y = int(h * 0.42)
    for yy in range(start_y, h):
        p = (yy - start_y) / float(h - start_y)
        alpha = int(175 * (p ** 1.35))
        gd.line([(0, yy), (w, yy)], fill=(255, 240, 246, alpha))
    canvas.alpha_composite(grad)
    d = ImageDraw.Draw(canvas)

    margin = 48
    # Sol ust: Instagram ikonu + @beylikduzuekonomik
    f_top = load_font('PlusJakartaSans.ttf', 22, 600)
    handle = '@beylikduzuekonomik'
    hw = int(d.textlength(handle, font=f_top))
    pill_h = 46
    pill_w = 18 + 24 + 10 + hw + 18
    d.rounded_rectangle([margin, top_y, margin + pill_w, top_y + pill_h], radius=23, fill=COL_BLUSH_PILL, outline=COL_ROSE_BORDER, width=1)
    draw_instagram_icon(d, margin + 16, top_y + 11, 24, COL_HEADLINE)
    d.text((margin + 50, top_y + 23), handle, font=f_top, fill=COL_HEADLINE, anchor='lm')

    # Sag ust: Guncel tarih + kategori basligi
    right_label = f'{date_tr}  •  {category.upper()}'
    f_right = load_font('PlusJakartaSans.ttf', 19, 600)
    rw = int(d.textlength(right_label, font=f_right)) + 34
    d.rounded_rectangle([w - margin - rw, top_y, w - margin, top_y + pill_h], radius=23, fill=COL_BLUSH_PILL, outline=COL_ROSE_BORDER, width=1)
    d.text((w - margin - 17, top_y + 23), right_label, font=f_right, fill=COL_INFO, anchor='rm')

    return canvas


def draw_footer(canvas, w, h, bottom_pad=34):
    d = ImageDraw.Draw(canvas)
    margin = 48
    f_disc = load_font('PlusJakartaSans.ttf', 18, 400)
    disc_text = 'Reklam değildir • Bilgilendirme amaçlıdır'
    d.text((margin, h - bottom_pad - 12), disc_text, font=f_disc, fill=COL_TIP, anchor='lm')
    paste_tan_signature(canvas, w - margin, h - bottom_pad + 6, target_w=92)


def render_cover_card(spec, out_path, size=(1080, 1350), top_y=48, bottom_pad=36):
    w, h = size
    canvas = build_base_canvas(spec['bg_cover'], w, h, top_y, spec['date_tr'], spec['category'])
    d = ImageDraw.Draw(canvas)
    margin = 54
    max_w = w - margin * 2

    # Alt bolumde aydinlik pembe-fildisi dergi karti
    is_story = (h >= 1800)
    is_square = (w == h)
    card_h = 430 if is_story else (370 if is_square else 400)
    card_y1 = h - bottom_pad - 58
    card_y0 = card_y1 - card_h

    d.rounded_rectangle([margin, card_y0, w - margin, card_y1], radius=32, fill=COL_BLUSH_BG, outline=COL_ROSE_BORDER, width=2)

    # Ana Baslik: Playfair Display Bold (700), #9C3658 + beyaz kontur
    head_sz = 62 if not is_square else 54
    f_head = load_font('PlayfairDisplay-Bold.ttf', head_sz, 700)
    h_lines = wrap_text(d, spec['cover_headline'], f_head, max_w - 64)[:2]
    while len(h_lines) > 2 and head_sz > 44:
        head_sz -= 4
        f_head = load_font('PlayfairDisplay-Bold.ttf', head_sz, 700)
        h_lines = wrap_text(d, spec['cover_headline'], f_head, max_w - 64)

    y = card_y0 + 34
    for ln in h_lines:
        draw_outlined_headline(canvas, (margin + 32, y), ln, f_head, stroke_w=6)
        y += int(head_sz * 1.16)

    # Zarif rose-altin ayirici cizgi
    d = ImageDraw.Draw(canvas)
    y += 12
    d.line([(margin + 32, y), (w - margin - 32, y)], fill=COL_ROSE_BORDER, width=2)
    y += 22

    # One cikan 2 urun + fiyat ozeti (#1D6F6A urun/market, #D1495B fiyat)
    f_item = load_font('PlusJakartaSans.ttf', 24 if not is_square else 22, 600)
    f_price = load_font('PlayfairDisplay-Bold.ttf', 34 if not is_square else 30, 700)
    f_meta = load_font('PlusJakartaSans.ttf', 19, 400)

    for prod in spec['products'][:2]:
        d.text((margin + 32, y), prod['short_name'], font=f_item, fill=COL_INFO, anchor='la')
        d.text((w - margin - 32, y - 4), prod['price'], font=f_price, fill=COL_PRICE, anchor='ra')
        y += 34
        d.text((margin + 32, y), f"{prod['store']}  •  {prod['campaign_dates']}", font=f_meta, fill=COL_INFO, anchor='la')
        y += 40

    # Kadinlara ozel kapak tuyo/davet satiri (#7A2448, Cormorant Garamond 500)
    f_tip = load_font('CormorantGaramond.ttf', 30 if not is_square else 26, 500)
    tip_lines = wrap_text(d, spec['cover_tip'], f_tip, max_w - 64)[:2]
    y += 6
    for tl in tip_lines:
        d.text((margin + 32, y), tl, font=f_tip, fill=COL_TIP, anchor='la')
        y += 34

    draw_footer(canvas, w, h, bottom_pad=bottom_pad)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    canvas.convert('RGB').save(out_path, quality=95)
    print(f'EK_URETIM_OK | {out_path}')


def render_product_slide(spec, prod, slide_no, out_path):
    w, h = 1080, 1350
    canvas = build_base_canvas(prod['bg'], w, h, 48, spec['date_tr'], spec['category'])
    d = ImageDraw.Draw(canvas)
    margin = 54
    max_w = w - margin * 2

    card_h = 438
    card_y1 = h - 94
    card_y0 = card_y1 - card_h
    d.rounded_rectangle([margin, card_y0, w - margin, card_y1], radius=32, fill=COL_BLUSH_BG, outline=COL_ROSE_BORDER, width=2)

    # Slayt rozeti + Fiyat rozeti ust satirda
    f_badge = load_font('PlusJakartaSans.ttf', 19, 600)
    badge = f'SEÇKİN FIRSAT  0{slide_no}'
    bw = int(d.textlength(badge, font=f_badge)) + 30
    d.rounded_rectangle([margin + 32, card_y0 + 28, margin + 32 + bw, card_y0 + 62], radius=17, fill=(255, 232, 240, 240), outline=COL_ROSE_BORDER, width=1)
    d.text((margin + 47, card_y0 + 45), badge, font=f_badge, fill=COL_HEADLINE, anchor='lm')

    # Fiyat (#D1495B mercan-terakota)
    f_price_big = load_font('PlayfairDisplay-Bold.ttf', 52, 700)
    d.text((w - margin - 32, card_y0 + 18), prod['price'], font=f_price_big, fill=COL_PRICE, anchor='ra')

    # Ana Baslik: Playfair Display Bold (700), #9C3658 + belirgin beyaz dis kontur
    y = card_y0 + 82
    head_sz = 46
    f_head = load_font('PlayfairDisplay-Bold.ttf', head_sz, 700)
    h_lines = wrap_text(d, prod['headline'], f_head, max_w - 64)[:2]
    for ln in h_lines:
        draw_outlined_headline(canvas, (margin + 32, y), ln, f_head, stroke_w=5)
        y += int(head_sz * 1.16)

    d = ImageDraw.Draw(canvas)
    y += 10
    # Urun adi, kampanya tarihi ve Beylikduzu market bilgisi (#1D6F6A adacayi-turkuaz)
    f_info_bold = load_font('PlusJakartaSans.ttf', 23, 600)
    f_info = load_font('PlusJakartaSans.ttf', 21, 400)
    for ln in wrap_text(d, prod['product_full'], f_info_bold, max_w - 64)[:2]:
        d.text((margin + 32, y), ln, font=f_info_bold, fill=COL_INFO, anchor='la')
        y += 30
    y += 4
    d.text((margin + 32, y), f"Kampanya: {prod['campaign_dates']}  •  {prod['store']}", font=f_info, fill=COL_INFO, anchor='la')
    y += 30
    d.text((margin + 32, y), f"Beylikdüzü Şubeleri: {prod['beylikduzu_branch']}", font=f_info, fill=COL_INFO, anchor='la')
    y += 38

    # Ayirici cizgi
    d.line([(margin + 32, y), (w - margin - 32, y)], fill=COL_ROSE_BORDER, width=2)
    y += 18

    # Kadinlara ozel kullanim tuyosu (#7A2448 murdum-gul, Cormorant Garamond 500)
    f_tip_lbl = load_font('PlusJakartaSans.ttf', 18, 600)
    d.text((margin + 32, y), 'KADINLARA ÖZEL KULLANIM TÜYOSU', font=f_tip_lbl, fill=COL_TIP, anchor='la')
    y += 28
    f_tip = load_font('CormorantGaramond.ttf', 31, 500)
    for tl in wrap_text(d, prod['tip'], f_tip, max_w - 64)[:3]:
        d.text((margin + 32, y), tl, font=f_tip, fill=COL_TIP, anchor='la')
        y += 34

    draw_footer(canvas, w, h, bottom_pad=36)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    canvas.convert('RGB').save(out_path, quality=95)
    print(f'EK_URETIM_OK | {out_path}')


def generate_package(spec_path):
    spec = json.load(open(spec_path, encoding='utf-8'))
    stamp = spec['stamp']
    draft_dir = os.path.join(ROOT, 'onay_bekleyen', stamp)
    gemini_dir = os.path.join(r'Z:\Gemini_Gorseller', stamp)
    os.makedirs(draft_dir, exist_ok=True)
    os.makedirs(gemini_dir, exist_ok=True)

    files = {
        'hikaye_9x16': os.path.join(draft_dir, f'{stamp}_hikaye_9x16.jpg'),
        'slayt1_kapak_4x5': os.path.join(draft_dir, f'{stamp}_slayt1_kapak_4x5.jpg'),
        'slayt2_urun1_4x5': os.path.join(draft_dir, f'{stamp}_slayt2_urun1_4x5.jpg'),
        'slayt3_urun2_4x5': os.path.join(draft_dir, f'{stamp}_slayt3_urun2_4x5.jpg'),
        'kapak_1x1': os.path.join(draft_dir, f'{stamp}_kapak_1x1.jpg'),
    }

    render_cover_card(spec, files['hikaye_9x16'], size=(1080, 1920), top_y=185, bottom_pad=135)
    render_cover_card(spec, files['slayt1_kapak_4x5'], size=(1080, 1350), top_y=48, bottom_pad=36)
    render_product_slide(spec, spec['products'][0], 1, files['slayt2_urun1_4x5'])
    render_product_slide(spec, spec['products'][1], 2, files['slayt3_urun2_4x5'])
    render_cover_card(spec, files['kapak_1x1'], size=(1080, 1080), top_y=40, bottom_pad=30)

    # Yayin paketi metni
    txt_path = os.path.join(draft_dir, f'{stamp}_yayin_paketi.txt')
    with open(txt_path, 'w', encoding='utf-8') as tf:
        tf.write(spec['yayin_paketi_txt'])

    # Z:\Gemini_Gorseller altina tarih damgali kopyala
    for fp in list(files.values()) + [txt_path]:
        shutil.copy2(fp, os.path.join(gemini_dir, os.path.basename(fp)))

    # Tekrarsiz urun VE tekil kapak gecmisini kaydet (ayni kapak tekrar kullanilmaz)
    hist_path = os.path.join(ROOT, 'public', 'data', 'ek_uretim_gecmis.json')
    hist = json.load(open(hist_path, encoding='utf-8')) if os.path.isfile(hist_path) else []
    hist.insert(0, {
        'stamp': stamp,
        'date': spec['date_iso'],
        'cover_bg': os.path.basename(spec.get('bg_cover', '')),
        'products': [p['product_full'] for p in spec['products']],
    })
    os.makedirs(os.path.dirname(hist_path), exist_ok=True)
    json.dump(hist, open(hist_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)

    # Onay paketi (approved: False — onay olmadan yayinlanmaz; ai_label ve location zorunlu kayitli)
    paket = {
        'approved': False,
        'ai_label': True,
        'stamp': stamp,
        'post': spec['post'],
        'publish': {
            'media_type': 'CAROUSEL',
            'media': [
                f"media/{os.path.basename(files['slayt1_kapak_4x5'])}",
                f"media/{os.path.basename(files['slayt2_urun1_4x5'])}",
                f"media/{os.path.basename(files['slayt3_urun2_4x5'])}",
            ],
            'cover': None,
            'story': f"media/{os.path.basename(files['hikaye_9x16'])}",
            'caption': spec['ig_caption'],
            'blog_slug': spec['post']['slug'],
            'title': spec['post']['title'],
            'ai_label': True,
        },
    }
    json.dump(paket, open(os.path.join(draft_dir, 'paket.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    print(f'EK_URETIM_PAKET_HAZIR | draft={draft_dir} | gemini={gemini_dir}')


if __name__ == '__main__':
    generate_package(sys.argv[1])
