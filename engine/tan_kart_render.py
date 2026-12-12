#!/usr/bin/env python3
# TAN Medya 4:5 (1080x1350) Tam Ekran Editoryal Haber Bulteni Kart Motoru (v2)
# Kullanım: python tan_kart_render.py bulten.json
import glob
import json
import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))


def find_font():
    # Önce TAN_FONT, ardından Z:\TANMedya\araclar\fonts ve Windows yedekleri
    candidates = [
        os.environ.get('TAN_FONT', ''),
        os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'fonts', 'Montserrat[wght].ttf'),
        '/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[wght].ttf',
    ]
    candidates += sorted(glob.glob(os.path.join(_ROOT, 'araclar', 'fonts', 'Montserrat*.ttf')))
    candidates += [r'C:\Windows\Fonts\Montserrat-ExtraBold.ttf', r'C:\Windows\Fonts\arialbd.ttf']
    for path in candidates:
        if path and os.path.isfile(path):
            return path
    raise FileNotFoundError('Font bulunamadı.')


FONT_PATH = find_font()


def load_font(size, weight=b'ExtraBold'):
    font = ImageFont.truetype(FONT_PATH, size)
    try:
        font.set_variation_by_name(weight)
    except Exception:
        pass
    return font


def draw_verified_tick(draw, cx, cy, r):
    # Mavi onay rozeti
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill='#1d9bf0')
    draw.line(
        [(cx - r * 0.45, cy), (cx - r * 0.1, cy + r * 0.36), (cx + r * 0.48, cy - r * 0.32)],
        fill='white',
        width=max(2, int(r * 0.28)),
        joint='curve',
    )


def wrap_text(draw, text, font, max_width):
    # Metni piksel genişliğine göre satırlara böl
    lines, cur = [], ''
    for word in text.split():
        test = (cur + ' ' + word).strip()
        if draw.textlength(test, font=font) > max_width and cur:
            lines.append(cur)
            cur = word
        else:
            cur = test
    if cur:
        lines.append(cur)
    return lines


def build_editorial_scrim(w, h, top_alpha=72, bottom_start_ratio=0.40, bottom_alpha=236):
    # Tam ekran fotoğrafı karartmadan metin okunurluğu sağlayan sinematik geçiş katmanı
    y = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]

    # Üst yumuşak gölge (y: 0 -> %18)
    top_t = np.clip(1.0 - (y / 0.18), 0.0, 1.0) ** 1.4
    top_a = top_t * top_alpha

    # Alt dergi scrim geçişi (%40 -> %100)
    bot_t = np.clip((y - bottom_start_ratio) / (1.0 - bottom_start_ratio), 0.0, 1.0) ** 1.45
    bot_a = bot_t * bottom_alpha

    alpha_col = np.clip(np.maximum(top_a, bot_a), 0, 255).astype(np.uint8)
    alpha_2d = np.repeat(alpha_col, w, axis=1)

    scrim = Image.new('RGBA', (w, h), (10, 16, 26, 0))
    arr = np.array(scrim)
    arr[:, :, 3] = alpha_2d
    return Image.fromarray(arr, mode='RGBA')


def draw_shadow_text(base_canvas, xy, text, font, fill, anchor='la', shadow_alpha=150):
    # Metin arkasına hafif yumuşak derinlik gölgesi
    txt_layer = Image.new('RGBA', base_canvas.size, (0, 0, 0, 0))
    td = ImageDraw.Draw(txt_layer)
    td.text((xy[0], xy[1] + 2), text, font=font, fill=(0, 0, 0, shadow_alpha), anchor=anchor)
    txt_layer = txt_layer.filter(ImageFilter.GaussianBlur(radius=3))
    td2 = ImageDraw.Draw(txt_layer)
    td2.text(xy, text, font=font, fill=fill, anchor=anchor)
    return Image.alpha_composite(base_canvas, txt_layer)


def render_card(spec):
    w, h = 1080, 1350
    margin_x = 60
    max_w = w - margin_x * 2

    # 1) %100 Tam Ekran (Full-Bleed) yüksek çözünürlüklü editoryal fotoğraf
    centering = tuple(spec.get('centering', [0.5, 0.34]))
    img = Image.open(spec['photo']).convert('RGB')
    bg = ImageOps.fit(img, (w, h), method=Image.Resampling.LANCZOS, centering=centering).convert('RGBA')

    # 2) Alt sinematik gradyan + üst yumuşak vinyet
    scrim = build_editorial_scrim(w, h)
    canvas = Image.alpha_composite(bg, scrim)
    draw = ImageDraw.Draw(canvas)

    # 3) Üst künye şeridi (Sol: Marka rozeti | Sağ: Tarih rozeti)
    brand_name = spec.get('brand_name', 'BEYLİKDÜZÜ EKONOMİK')
    handle = spec.get('handle', '@beylikduzuekonomik')
    f_brand = load_font(24, b'ExtraBold')
    f_handle = load_font(18, b'SemiBold')
    bw = int(max(draw.textlength(brand_name, font=f_brand) + 46, draw.textlength(handle, font=f_handle)) + 36)
    draw.rounded_rectangle([margin_x, 44, margin_x + bw, 118], radius=16, fill=(255, 255, 255, 238))
    draw.text((margin_x + 18, 55), brand_name, font=f_brand, fill='#0f172a')
    draw_verified_tick(draw, int(margin_x + 18 + draw.textlength(brand_name, font=f_brand) + 18), 69, 10)
    draw.text((margin_x + 18, 86), handle, font=f_handle, fill='#1d6fd8')

    date_badge = spec.get('date_badge', '')
    if date_badge:
        f_date = load_font(18, b'Bold')
        dw = int(draw.textlength(date_badge, font=f_date)) + 34
        draw.rounded_rectangle(
            [w - margin_x - dw, 52, w - margin_x, 96],
            radius=12,
            fill=(15, 23, 42, 185),
            outline=(255, 255, 255, 70),
            width=1,
        )
        draw.text((w - margin_x - 17, 74), date_badge, font=f_date, fill='#f8fafc', anchor='rm')

    # 4) Alt tipografik yığını dinamik olarak alttan yukarı hizala (sıfır ölü beyaz boşluk)
    tag_color = spec.get('tag_color', '#d7263d')
    head_size = 52
    f_head = load_font(head_size, b'Black')
    h_lines = wrap_text(draw, spec['headline'], f_head, max_w)
    if len(h_lines) > 2:
        head_size = 45
        f_head = load_font(head_size, b'Black')
        h_lines = wrap_text(draw, spec['headline'], f_head, max_w)
    if len(h_lines) > 3:
        h_lines = h_lines[:3]

    f_body = load_font(28, b'SemiBold')
    bullet_lh = 38
    wrapped_bullets = []
    for item in spec['bullets'][:2]:
        wrapped_bullets.append(wrap_text(draw, item, f_body, max_w - 26))

    head_lh = int(head_size * 1.15)
    bullets_h = sum(len(b) * bullet_lh + 14 for b in wrapped_bullets) - (14 if wrapped_bullets else 0)
    tag_h = 44
    gap_tag_head = 18
    gap_head_body = 18

    foot_line_y = h - 94
    stack_bottom_y = foot_line_y - 28
    body_start_y = stack_bottom_y - bullets_h
    head_start_y = body_start_y - gap_head_body - (len(h_lines) * head_lh)
    tag_y0 = head_start_y - gap_tag_head - tag_h

    # Kategori etiketi + yatay dergi vurgu çizgisi
    tag = spec['tag'].upper()
    f_tag = load_font(20, b'ExtraBold')
    tag_w = int(draw.textlength(tag, font=f_tag)) + 40
    draw.line([(margin_x + tag_w + 18, tag_y0 + 22), (w - margin_x, tag_y0 + 22)], fill=(255, 255, 255, 65), width=2)
    draw.rounded_rectangle([margin_x, tag_y0, margin_x + tag_w, tag_y0 + tag_h], radius=10, fill=tag_color)
    draw.text((margin_x + 20, tag_y0 + 22), tag, font=f_tag, fill='#ffffff', anchor='lm')

    # Ana Başlık (gölgeli tam kontrast)
    cy = head_start_y
    for ln in h_lines:
        canvas = draw_shadow_text(canvas, (margin_x, cy), ln, f_head, '#ffffff')
        cy += head_lh

    # Özet Maddeler (sol dikey vurgu çizgili haber bülteni bloğu)
    by = body_start_y
    for b_lines in wrapped_bullets:
        block_h = len(b_lines) * bullet_lh - 10
        draw = ImageDraw.Draw(canvas)
        draw.rounded_rectangle([margin_x, by + 5, margin_x + 5, by + block_h], radius=2, fill=tag_color)
        for bl in b_lines:
            canvas = draw_shadow_text(canvas, (margin_x + 22, by), bl, f_body, '#e2e8f0', shadow_alpha=135)
            by += bullet_lh
        by += 14

    # Alt Bilgi Çizgisi ve Kaynak / CTA
    draw = ImageDraw.Draw(canvas)
    draw.line([(margin_x, foot_line_y), (w - margin_x, foot_line_y)], fill=(255, 255, 255, 55), width=2)
    f_src = load_font(19, b'SemiBold')
    f_cta = load_font(20, b'ExtraBold')
    source_text = spec.get('source', 'TANMEDYA SOCIAL')
    cta = spec.get('footer_cta', 'KAYDET & PAYLAŞ  →')
    draw.text((margin_x, foot_line_y + 28), source_text, font=f_src, fill='#cbd5e1', anchor='lm')
    draw.text((w - margin_x, foot_line_y + 28), cta, font=f_cta, fill='#38bdf8', anchor='rm')

    out = canvas.convert('RGB')
    for target in spec['outputs']:
        os.makedirs(os.path.dirname(target), exist_ok=True)
        out.save(target, quality=94)
        print(f'KART_OK | {target}')


def render_story_card(spec):
    # 9:16 (1080x1920) Instagram Story + Etkilesim/Anket Karti (Kesfet DM & Yorum sinyali)
    w, h = 1080, 1920
    margin_x = 72
    max_w = w - margin_x * 2

    img = Image.open(spec['photo']).convert('RGB')
    bg = ImageOps.fit(img, (w, h), method=Image.Resampling.LANCZOS, centering=(0.5, 0.35)).convert('RGBA')
    scrim = build_editorial_scrim(w, h, top_alpha=65, bottom_start_ratio=0.55, bottom_alpha=235)
    canvas = Image.alpha_composite(bg, scrim)
    draw = ImageDraw.Draw(canvas)

    # Ust marka rozeti (IG Story safe zone: y >= 200)
    brand_name = spec.get('brand_name', 'BEYLİKDÜZÜ EKONOMİK')
    handle = spec.get('handle', '@beylikduzuekonomik')
    f_brand = load_font(25, b'ExtraBold')
    f_handle = load_font(19, b'SemiBold')
    bw = int(max(draw.textlength(brand_name, font=f_brand) + 46, draw.textlength(handle, font=f_handle)) + 36)
    draw.rounded_rectangle([margin_x, 200, margin_x + bw, 276], radius=18, fill=(255, 255, 255, 232))
    draw.text((margin_x + 18, 212), brand_name, font=f_brand, fill='#0f172a')
    draw_verified_tick(draw, int(margin_x + 18 + draw.textlength(brand_name, font=f_brand) + 18), 228, 10)
    draw.text((margin_x + 18, 245), handle, font=f_handle, fill='#1d4ed8')

    # Etiket + Soru basligi (alt 1/3 bolgede, asla yuz kapatmaz!)
    tag = spec.get('tag', 'BEYLİKDÜZÜ ANKETİ').upper()
    tag_color = spec.get('tag_color', '#f59e0b')
    f_tag = load_font(22, b'ExtraBold')
    tw = int(draw.textlength(tag, font=f_tag)) + 40
    y = 1135
    draw.rounded_rectangle([margin_x, y, margin_x + tw, y + 44], radius=12, fill=tag_color)
    draw.text((margin_x + 20, y + 22), tag, font=f_tag, fill='#111827', anchor='lm')

    f_q = load_font(48, b'Black')
    q_lines = wrap_text(draw, spec['question'], f_q, max_w)[:2]
    y += 64
    for ln in q_lines:
        canvas = draw_shadow_text(canvas, (margin_x, y), ln, f_q, '#ffffff')
        y += 58

    # A / B Anket secenek kutulari
    y += 26
    f_opt = load_font(30, b'ExtraBold')
    for idx, opt_text in enumerate([spec.get('opt_a', 'A) Evet'), spec.get('opt_b', 'B) Hayır')]):
        draw = ImageDraw.Draw(canvas)
        draw.rounded_rectangle(
            [margin_x, y, w - margin_x, y + 88],
            radius=20,
            fill=(255, 255, 255, 240) if idx == 0 else (15, 23, 42, 224),
            outline=(245, 158, 11, 210) if idx == 1 else (255, 255, 255, 200),
            width=2,
        )
        txt_fill = '#0f172a' if idx == 0 else '#f8fafc'
        draw.text((margin_x + 30, y + 44), opt_text[:44], font=f_opt, fill=txt_fill, anchor='lm')
        y += 108

    # Alt CTA (DM / Son gonderi yorumu)
    f_cta = load_font(24, b'Bold')
    cta = spec.get('cta', 'Cevabını DM ile yaz veya son gönderiye yorum bırak →')
    canvas = draw_shadow_text(canvas, (w // 2, h - 185), cta, f_cta, '#fde047', anchor='mm')

    out = canvas.convert('RGB')
    for target in spec['outputs']:
        os.makedirs(os.path.dirname(target), exist_ok=True)
        out.save(target, quality=92)
        print(f'STORY_OK | {target}')


def main():
    specs = json.load(open(sys.argv[1], encoding='utf-8'))
    for spec in specs:
        render_card(spec)


if __name__ == '__main__':
    main()
