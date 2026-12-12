#!/usr/bin/env python3
# TAN Medya Pro Sinematik Reels Kurgu Motoru v3
# Temiz editoryal alt-bant tipografi + yuz kapatmayan kapak + stereo duygusal muzik + dinamik tempo
import glob
import json
import os
import re
import subprocess
import sys
import tempfile
import wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# Windows'ta tasinabilir ffmpeg yolunu ekle
_KOK = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
_FF_BIN = os.path.join(_KOK, 'araclar', 'ffmpeg', 'bin')
if os.path.isdir(_FF_BIN):
    os.environ['PATH'] = _FF_BIN + os.pathsep + os.environ.get('PATH', '')


def _font_bul():
    adaylar = [
        os.environ.get('TAN_FONT', ''),
        os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'fonts', 'Montserrat[wght].ttf'),
        '/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[wght].ttf',
    ]
    adaylar += sorted(glob.glob(os.path.join(_KOK, 'araclar', 'fonts', 'Montserrat*.ttf')))
    adaylar += [r'C:\Windows\Fonts\Montserrat-ExtraBold.ttf', r'C:\Windows\Fonts\segoeuib.ttf', r'C:\Windows\Fonts\arialbd.ttf']
    for a in adaylar:
        if a and os.path.isfile(a):
            return a
    sys.exit('Font bulunamadi: TAN_FONT ortam degiskenine .ttf yolu verin.')


P = json.load(open(sys.argv[1], encoding='utf-8'))
OUT = P['out']
W, H = 1080, 1920
FONT = _font_bul()
TMP = P.get('tmp', os.path.join(_KOK, 'Uretim', '_tmp_reels') if os.name == 'nt' else os.path.join(tempfile.gettempdir(), 'be', 'r'))
os.makedirs(TMP, exist_ok=True)


def f(sz, w=b'Bold'):
    ft = ImageFont.truetype(FONT, sz)
    try:
        ft.set_variation_by_name(w)
    except Exception:
        pass
    return ft


def draw_tick(d, cx, cy, r):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill='#1d9bf0')
    d.line(
        [(cx - r * 0.44, cy + r * 0.02), (cx - r * 0.08, cy + r * 0.36), (cx + r * 0.46, cy - r * 0.32)],
        fill='white',
        width=max(2, int(r * 0.28)),
        joint='curve',
    )


def draw_soft_shadow_text(canvas, xy, text, font, fill='white', anchor='la', shadow_alpha=175, shadow_blur=7, offset=(0, 3)):
    # Yumusak editoryal golge (kalin karikatur konturu yerine)
    sh = Image.new('RGBA', canvas.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.text((xy[0] + offset[0], xy[1] + offset[1]), text, font=font, fill=(10, 14, 22, shadow_alpha), anchor=anchor)
    sh = sh.filter(ImageFilter.GaussianBlur(radius=shadow_blur))
    canvas.alpha_composite(sh)
    td = ImageDraw.Draw(canvas)
    td.text(xy, text, font=font, fill=fill, anchor=anchor)


def wrap_lines(draw, text, font, max_w):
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


def silences(path):
    r = subprocess.run(
        ['ffmpeg', '-i', path, '-af', 'silencedetect=noise=-34dB:d=0.16', '-f', 'null', '-'],
        capture_output=True,
        text=True,
    ).stderr
    st = [float(x) for x in re.findall(r'silence_start: ([\d.]+)', r)]
    en = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', r)]
    dur = float(
        subprocess.run(
            ['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path],
            capture_output=True,
            text=True,
        ).stdout.strip()
    )
    return list(zip(st, en)), dur


def synthesize_emotional_music(total_sec, out_wav, bpm=84):
    # Sicak, duygusal, stereo sinematik felt-piyano + yumusak yayli pad + derin bas
    sr = 44100
    n_samples = int(sr * (total_sec + 1.5))
    t = np.arange(n_samples, dtype=np.float64) / sr
    left = np.zeros(n_samples, dtype=np.float64)
    right = np.zeros(n_samples, dtype=np.float64)

    # Fmaj7 -> Cmaj7 -> Dm9 -> Bbmaj7 (duygusal, umut verici sicak sinematik armoni)
    chords = [
        {'bass': 87.31, 'pad': [174.61, 220.00, 261.63, 329.63], 'arp': [349.23, 440.00, 523.25, 659.25]},
        {'bass': 130.81, 'pad': [196.00, 246.94, 261.63, 329.63], 'arp': [329.63, 392.00, 493.88, 659.25]},
        {'bass': 73.42, 'pad': [146.83, 220.00, 261.63, 329.63], 'arp': [293.66, 349.23, 440.00, 659.25]},
        {'bass': 116.54, 'pad': [174.61, 233.08, 293.66, 349.23], 'arp': [349.23, 440.00, 466.16, 587.33]},
    ]
    bar_sec = 4.0 * (60.0 / bpm)
    n_bars = int(np.ceil((total_sec + 1.0) / bar_sec))

    for b in range(n_bars):
        ch = chords[b % len(chords)]
        s0 = int(b * bar_sec * sr)
        blen = min(int((bar_sec + 0.8) * sr), n_samples - s0)
        if blen <= 0:
            break
        x = np.arange(blen, dtype=np.float64) / sr

        # Yumusak sicak nefes alan pad (hafif detune stereo genislik)
        pad_env = np.sin(np.clip(x / (bar_sec + 0.8), 0.0, 1.0) * np.pi) ** 0.75
        pad_l = np.zeros(blen, dtype=np.float64)
        pad_r = np.zeros(blen, dtype=np.float64)
        for freq in ch['pad']:
            pad_l += np.sin(2 * np.pi * (freq * 0.9985) * x) + 0.22 * np.sin(2 * np.pi * (freq * 2.0) * x)
            pad_r += np.sin(2 * np.pi * (freq * 1.0015) * x) + 0.22 * np.sin(2 * np.pi * (freq * 2.0) * x)
        left[s0:s0 + blen] += 0.055 * pad_env * pad_l
        right[s0:s0 + blen] += 0.055 * pad_env * pad_r

        # Sicak derin kalp-atisi sub bas
        bass_env = np.exp(-x * 0.95) * (1.0 - np.exp(-x * 16.0))
        bass_sig = 0.14 * bass_env * (np.sin(2 * np.pi * ch['bass'] * x) + 0.28 * np.sin(2 * np.pi * ch['bass'] * 2.0 * x))
        left[s0:s0 + blen] += bass_sig
        right[s0:s0 + blen] += bass_sig

        # Yumusak felt piyano arpejleri (sekizli nota akisi, stereo pan)
        step_sec = bar_sec / 8.0
        arp_pattern = [0, 1, 2, 3, 2, 1, 3, 2]
        for step_idx, note_idx in enumerate(arp_pattern):
            ns = s0 + int(step_idx * step_sec * sr)
            nlen = min(int(2.4 * sr), n_samples - ns)
            if nlen <= 0:
                continue
            nx = np.arange(nlen, dtype=np.float64) / sr
            fr = ch['arp'][note_idx]
            vel = 0.13 if step_idx in (0, 4) else 0.095
            env = np.exp(-nx * 1.85) * (1.0 - np.exp(-nx * 55.0))
            tone = (
                1.00 * np.sin(2 * np.pi * fr * nx)
                + 0.26 * np.exp(-nx * 3.5) * np.sin(2 * np.pi * fr * 2.0 * nx)
                + 0.08 * np.exp(-nx * 6.0) * np.sin(2 * np.pi * fr * 3.0 * nx)
            )
            pan = 0.35 + 0.30 * (note_idx / 3.0)
            left[ns:ns + nlen] += vel * env * tone * (1.0 - pan * 0.4)
            right[ns:ns + nlen] += vel * env * tone * (0.6 + pan * 0.4)

    # Coklu yumusak oda yankisi (sicak stereo mekan hissi)
    l_out = left.copy()
    r_out = right.copy()
    for d_sec, gain_l, gain_r in [(0.11, 0.22, 0.14), (0.19, 0.14, 0.24), (0.31, 0.12, 0.11), (0.47, 0.08, 0.09)]:
        dl = int(sr * d_sec)
        if dl < n_samples:
            l_out[dl:] += gain_l * right[:-dl]
            r_out[dl:] += gain_r * left[:-dl]

    # Yumusak alcak geciren sicaklik filtresi (sert tizleri giderir)
    kernel = np.hanning(11)
    kernel /= kernel.sum()
    l_out = np.convolve(l_out, kernel, mode='same')
    r_out = np.convolve(r_out, kernel, mode='same')

    peak = max(np.max(np.abs(l_out)), np.max(np.abs(r_out)), 1e-6)
    l_out = (l_out / peak) * 0.88
    r_out = (r_out / peak) * 0.88

    # Yumusak giris / cikis
    fi = min(int(sr * 0.7), n_samples // 4)
    fo = min(int(sr * 1.6), n_samples // 3)
    l_out[:fi] *= np.linspace(0.0, 1.0, fi)
    r_out[:fi] *= np.linspace(0.0, 1.0, fi)
    l_out[-fo:] *= np.linspace(1.0, 0.0, fo)
    r_out[-fo:] *= np.linspace(1.0, 0.0, fo)

    stereo = np.empty(n_samples * 2, dtype=np.int16)
    stereo[0::2] = np.clip(l_out * 32767, -32767, 32767).astype(np.int16)
    stereo[1::2] = np.clip(r_out * 32767, -32767, 32767).astype(np.int16)
    with wave.open(out_wav, 'wb') as wv:
        wv.setnchannels(2)
        wv.setsampwidth(2)
        wv.setframerate(sr)
        wv.writeframes(stereo.tobytes())


# 1) Ses cumle sinirlarini bul (dinamik, bosluksuz)
sil, vdur = silences(P['voice'])
sil = [g for g in sil if g[1] < vdur - 0.08 and g[0] > 0.15]
sents = P['sentences']
n = len(sents)
lens = [max(1, len(x)) for x in sents]
tot = sum(lens)
acc = 0
gaps = []
used = set()
for i in range(n - 1):
    acc += lens[i]
    exp = vdur * acc / tot
    cand = [(abs((g[0] + g[1]) / 2 - exp), j) for j, g in enumerate(sil) if j not in used]
    if cand:
        _, j = min(cand)
        used.add(j)
        gaps.append(sil[j])
    else:
        gaps.append((exp, exp))
gaps.sort()
bounds = []
s0 = 0.0
for g in gaps:
    bounds.append((s0, g[0]))
    s0 = g[1]
bounds.append((s0, vdur))
if P.get('bounds'):
    bounds = [tuple(b) for b in P['bounds']]

# 2) Dinamik tempo zaman cizelgesi (olu sessizlik yok!)
scenes = P['scenes']
lead = 0.12
tail = 0.22
xf = 0.28
CE = P['cover'].get('dur', 1.35) if P.get('cover') else 0.0
t = 0.0
place = {}
starts = []
for k, sc in enumerate(scenes):
    starts.append(t)
    # Ses kapak acilir acilmaz hemen baslasin (izleyiciyi ilk 1 saniyede yakala!)
    cur = t + (0.18 if k == 0 else lead)
    for i in sc['sent']:
        place[i] = cur
        cur += max(0.6, bounds[i][1] - bounds[i][0]) + 0.12
    is_last = (k == len(scenes) - 1)
    min_dur = sc.get('min', 4.4 if is_last else 3.4)
    extra_tail = 1.15 if is_last else tail
    d = max(min_dur, cur - t + extra_tail)
    sc['dur'] = d
    t += d
TOTAL = t

# 3) Temiz Sinematik Editoryal Katmanlar
# 3a) Taban katman: YALNIZCA alt %36 yumusak scrim + kompakt zarif sol ust marka rozeti
base = Image.new('RGBA', (W, H), (0, 0, 0, 0))
bd = ImageDraw.Draw(base)

# Alt yumusak sinematik degrade (y=1180..1920) — ust %62 tamamen acik ve aydinlik!
scrim_top = 1180
for yy in range(scrim_top, H):
    prog = (yy - scrim_top) / float(H - scrim_top)
    alpha = int(195 * (prog ** 1.55))
    bd.line([(0, yy), (W, yy)], fill=(12, 16, 24, alpha))

# Cok hafif ust kenar golgesi (yalnizca ust rozetin okunurlugu icin)
for yy in range(0, 270):
    prog = 1.0 - (yy / 270.0)
    alpha = int(55 * (prog ** 1.6))
    bd.line([(0, yy), (W, yy)], fill=(12, 16, 24, alpha))

# Zarif, kompakt buzlu cam marka rozeti (sol ust, IG ust arayuzunun altinda: y=180)
f_brand = f(24, b'ExtraBold')
f_handle = f(19, b'SemiBold')
brand_name = P.get('brand_name', 'BEYLİKDÜZÜ EKONOMİK')
handle = P.get('handle', '@beylikduzuekonomik')
bw_text = bd.textlength(brand_name, font=f_brand)
hw_text = bd.textlength(handle, font=f_handle)
pill_w = int(max(bw_text + 40, hw_text) + 40)
pill_x, pill_y, pill_h = 56, 178, 74
bd.rounded_rectangle(
    [pill_x, pill_y, pill_x + pill_w, pill_y + pill_h],
    radius=20,
    fill=(255, 255, 255, 224),
    outline=(255, 255, 255, 255),
    width=1,
)
bd.text((pill_x + 20, pill_y + 13), brand_name, font=f_brand, fill='#111827')
draw_tick(bd, int(pill_x + 20 + bw_text + 17), pill_y + 27, 10)
bd.text((pill_x + 20, pill_y + 44), handle, font=f_handle, fill='#1d4ed8')

base.save(f'{TMP}/base.png')

layers = []

# 3b) Editoryal Dergi Tarzi Kapak (0.0 .. CE) — ASLA yuz kapatmaz, alt 1/3 bolgede ve 4:5 izgara guvenli alaninda!
if P.get('cover'):
    C = P['cover']
    cim = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    cd = ImageDraw.Draw(cim)
    # Kapak alt bolgesini biraz daha zenginlestir (y=1020..1920)
    for yy in range(1020, H):
        prog = (yy - 1020) / float(H - 1020)
        alpha = int(170 * (prog ** 1.4))
        cd.line([(0, yy), (W, yy)], fill=(10, 14, 22, alpha))

    kicker = C.get('kicker') or P.get('band') or 'BEYLİKDÜZÜ REHBERİ'
    f_kick = f(24, b'ExtraBold')
    kw = int(cd.textlength(kicker, font=f_kick)) + 34
    kx, ky = 60, 1140
    cd.rounded_rectangle([kx, ky, kx + kw, ky + 44], radius=12, fill='#f59e0b')
    cd.text((kx + 17, ky + 22), kicker, font=f_kick, fill='#111827', anchor='lm')

    lines_cov = C.get('lines', ['BEYLİKDÜZÜ', 'HAFTA SONU REHBERİ'])[:3]
    cov_sz = C.get('size', 84)
    f_cov = f(cov_sz, b'Black')
    # Uzun satirlari sigdir (x=86..960 => max 860px)
    while any(cd.textlength(ln, font=f_cov) > 850 for ln in lines_cov) and cov_sz > 54:
        cov_sz -= 4
        f_cov = f(cov_sz, b'Black')

    line_h = int(cov_sz * 1.16)
    text_y0 = ky + 66
    accent_idx = C.get('accent', 1 if len(lines_cov) > 1 else 0)

    # Sol tarafta zarif altin dikey vurgu cizgisi
    bar_h = len(lines_cov) * line_h - 10
    cd.rounded_rectangle([60, text_y0 + 6, 70, text_y0 + bar_h], radius=5, fill='#f59e0b')

    for j, ln in enumerate(lines_cov):
        col = '#fde047' if j == accent_idx else '#ffffff'
        draw_soft_shadow_text(
            cim,
            (88, text_y0 + j * line_h),
            ln,
            font=f_cov,
            fill=col,
            anchor='la',
            shadow_alpha=200,
            shadow_blur=9,
            offset=(0, 4),
        )

    # Kapak altina kisa zarif alt-not (opsiyonel)
    sub_cov = C.get('subtitle', '')
    if sub_cov:
        f_csub = f(30, b'SemiBold')
        draw_soft_shadow_text(
            cim,
            (88, text_y0 + len(lines_cov) * line_h + 14),
            sub_cov,
            font=f_csub,
            fill='#e5e7eb',
            anchor='la',
            shadow_alpha=180,
            shadow_blur=6,
            offset=(0, 2),
        )

    cim.save(f'{TMP}/cover.png')
    layers.append((f'{TMP}/cover.png', 0.0, CE, -0.30))

# 3c) Sahne Etiketi + Temiz Editoryal Alt-Bant Altyazi (Yuzleri kapatmaz, sag IG ikonlarindan uzak!)
f_sub = f(43, b'Bold')
f_tag = f(22, b'ExtraBold')
sent_to_scene = {}
for k, sc in enumerate(scenes):
    for si in sc['sent']:
        sent_to_scene[si] = k

last_sents = set(scenes[-1]['sent'])
for i, txt in enumerate(sents):
    k = sent_to_scene.get(i, 0)
    sc = scenes[k]
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    # Sag taraftaki Instagram begeni/yorum ikonlarindan uzak kalmak icin x=62..910 (max_w=835)
    sub_lines = wrap_lines(d, txt, f_sub, 835)
    lh = 56
    block_h = len(sub_lines) * lh
    # Son sahnede kapanis kartindan once kisa sure goster, ustte dursun
    bottom_anchor = 1525 if i not in last_sents else 1235
    y0 = bottom_anchor - block_h

    # Sahneye ozel zarif kucuk kategori/konu etiketi (altyazinin hemen ustunde)
    scene_label = sc.get('label', '').strip()
    if not scene_label and sc.get('words'):
        scene_label = ' · '.join([w.strip() for w in sc['words'] if w.strip()][:2])
    if scene_label:
        tw_tag = int(d.textlength(scene_label, font=f_tag)) + 28
        ty = y0 - 52
        d.rounded_rectangle([62, ty, 62 + tw_tag, ty + 36], radius=10, fill=(245, 158, 11, 235))
        d.text((62 + 14, ty + 18), scene_label, font=f_tag, fill='#111827', anchor='lm')

    # Sol kenarda ince altin cizgi + yumusak golgeli tertemiz beyaz altyazi
    d.rounded_rectangle([62, y0 + 6, 68, y0 + block_h - 6], radius=3, fill='#f59e0b')
    for j, ln in enumerate(sub_lines):
        draw_soft_shadow_text(
            im,
            (84, y0 + j * lh),
            ln,
            font=f_sub,
            fill='#ffffff',
            anchor='la',
            shadow_alpha=215,
            shadow_blur=8,
            offset=(0, 3),
        )

    p = f'{TMP}/sub{i}.png'
    im.save(p)
    a = max(place[i], CE + 0.05 if i == 0 else place[i])
    b = place[i] + max(0.8, bounds[i][1] - bounds[i][0]) + 0.16
    if i in last_sents:
        b = min(b, TOTAL - 0.15)
    if b > a + 0.25:
        layers.append((p, a, b, 0.14))

# 3d) Zarif Alt-Bant Kapanis Karti (son 2.5 sn — asla yuzleri kapatmaz!)
cl_im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
cd = ImageDraw.Draw(cl_im)
cy = 1280
card_h = 250
cd.rounded_rectangle(
    [56, cy, 920, cy + card_h],
    radius=28,
    fill=(255, 255, 255, 238),
    outline=(245, 158, 11, 210),
    width=2,
)
ft_cl = f(40, b'Black')
tw_cl = cd.textlength(brand_name, font=ft_cl)
cd.text((92, cy + 34), brand_name, font=ft_cl, fill='#111827')
draw_tick(cd, int(92 + tw_cl + 22), cy + 56, 15)
cd.text((92, cy + 88), handle, font=f(28, b'Bold'), fill='#1d4ed8')
close_line = P.get('close_line', "Kaydet, Beylikdüzü'ndeki komşuna gönder!")
cd.text((92, cy + 132), close_line, font=f(25, b'SemiBold'), fill='#374151')
cd.rounded_rectangle([92, cy + 178, 336, cy + 226], radius=24, fill='#111827')
cd.text((214, cy + 202), 'TAKİP ET  →', font=f(24, b'ExtraBold'), fill='#fde047', anchor='mm')

cl_im.save(f'{TMP}/close.png')
cs = max(starts[-1] + 0.6, TOTAL - 2.6)
layers.append((f'{TMP}/close.png', cs, TOTAL, 0.35))

# 4) Stereo Sicak Duygusal Sinematik Muzik Uret
music_wav = f'{TMP}/music.wav'
synthesize_emotional_music(TOTAL, music_wav, bpm=P.get('bpm', 84))

# 5) FFmpeg Kurgu + Ses Sidechain Ducking + Sinematik Renk Sicakligi
grade = P.get('grade', 'eq=contrast=1.05:saturation=1.08:brightness=0.015')
V = f'scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,{grade},fps=30,tpad=stop_mode=clone:stop_duration=8,format=yuv420p'
args = ['ffmpeg', '-y', '-v', 'error']
for k, sc in enumerate(scenes):
    args += ['-ss', str(sc.get('ss', 0)), '-t', f"{sc['dur'] + (xf if k < len(scenes) - 1 else 0):.3f}", '-i', sc['clip']]
nv = len(scenes)
args += ['-i', P['voice'], '-i', music_wav, '-loop', '1', '-t', f'{TOTAL:.3f}', '-i', f'{TMP}/base.png']
for p, _, _, _ in layers:
    args += ['-loop', '1', '-t', f'{TOTAL:.3f}', '-i', p]

fc = [
    f"[{k}:v]{V},trim=duration={sc['dur'] + (xf if k < nv - 1 else 0):.3f},setpts=PTS-STARTPTS[v{k}]"
    for k, sc in enumerate(scenes)
]
prev = 'v0'
off = 0.0
for k in range(1, nv):
    off += scenes[k - 1]['dur']
    fc.append(f'[{prev}][v{k}]xfade=transition=fade:duration={xf:.2f}:offset={off:.3f}[x{k}]')
    prev = f'x{k}'

fc.append(f'[{prev}][{nv + 2}:v]overlay=0:0[o0]')
prev = 'o0'
for j, (p, a, b, fd) in enumerate(layers):
    idx = nv + 3 + j
    if fd < 0:
        fc.append(f'[{idx}:v]format=rgba,fade=out:st={max(0.0, b + fd):.2f}:d={-fd:.2f}:alpha=1[l{j}]')
    else:
        fc.append(f'[{idx}:v]format=rgba,fade=in:st={a:.2f}:d={fd:.2f}:alpha=1[l{j}]')
    fc.append(f"[{prev}][l{j}]overlay=enable='between(t,{a:.2f},{b:.2f})'[o{j + 1}]")
    prev = f'o{j + 1}'
fc.append(f'[{prev}]format=yuv420p[vout]')

# Ses miksaji: canli ses + muzik sidechain ducking (ses konusurken muzik yumusacik alttan akar, nefeslerde yukselir)
amix = []
for i in range(n):
    a0, a1 = bounds[i]
    dms = int(place[i] * 1000)
    fc.append(f'[{nv}:a]atrim={a0:.3f}:{a1:.3f},asetpts=PTS-STARTPTS,adelay={dms}|{dms}[a{i}]')
    amix.append(f'[a{i}]')
fc.append(''.join(amix) + f'amix=inputs={n}:normalize=0,aformat=sample_rates=44100:channel_layouts=stereo,asplit=2[vo_mix][vo_sc]')
mvol = P.get('music_vol', 0.28)
fc.append(f'[{nv + 1}:a]volume={mvol},aformat=sample_rates=44100:channel_layouts=stereo[mu_raw]')
fc.append('[mu_raw][vo_sc]sidechaincompress=threshold=0.025:ratio=4.5:attack=25:release=260:makeup=1[mu_duck]')
fc.append(f'[vo_mix][mu_duck]amix=inputs=2:normalize=0:duration=longest,atrim=0:{TOTAL:.3f},loudnorm=I=-14:TP=-1.5[aout]')

args += [
    '-filter_complex', ';'.join(fc),
    '-map', '[vout]',
    '-map', '[aout]',
    '-t', f'{TOTAL:.3f}',
    '-c:v', 'libx264',
    '-preset', 'medium',
    '-crf', '18',
    '-profile:v', 'high',
    '-c:a', 'aac',
    '-b:a', '192k',
    '-movflags', '+faststart',
    OUT,
]
subprocess.run(args, check=True)

# 6) Kapak ve 4:5 Instagram Izgara Onizlemesi
if P.get('cover'):
    cp = OUT.replace('.mp4', '_kapak.jpg')
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-ss', '0.25', '-i', OUT, '-frames:v', '1', '-q:v', '2', cp], check=True)
    Image.open(cp).crop((0, 240, 1080, 1680)).save(OUT.replace('.mp4', '_izgara_onizleme.jpg'), quality=90)

# 7) Kontrol Seridi (Kapak + Her sahneden temiz kare)
ts = [0.25] + [starts[k] + min(1.8, max(0.6, scenes[k]['dur'] * 0.52)) for k in range(nv)]
q_ims = []
for idx, x in enumerate(ts):
    qp = f'{TMP}/q{idx}.png'
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-ss', f'{x:.2f}', '-i', OUT, '-frames:v', '1', '-vf', 'scale=270:-1', qp], check=True)
    q_ims.append(Image.open(qp))
sh = Image.new('RGB', (270 * len(q_ims), q_ims[0].height))
for idx, im in enumerate(q_ims):
    sh.paste(im, (270 * idx, 0))
sh.save(OUT.replace('.mp4', '_kontrol.png'))
print(json.dumps({'total': round(TOTAL, 2), 'bounds': [[round(a, 2), round(b, 2)] for a, b in bounds], 'out': OUT}))
