#!/usr/bin/env python3
# TAN Medya Reels kurgu motoru: klipler + Türkçe ses + plan.json -> 1080x1920 MP4
# Kullanım: python3 render.py plan.json
import json, subprocess, sys, os, re, glob, tempfile
import numpy as np, wave
from PIL import Image, ImageDraw, ImageFont

# Windows'ta taşınabilir ffmpeg'i (Z:\TANMedya\araclar\ffmpeg\bin) PATH'e ekle
_KOK = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
_FF_BIN = os.path.join(_KOK, 'araclar', 'ffmpeg', 'bin')
if os.path.isdir(_FF_BIN):
    os.environ['PATH'] = _FF_BIN + os.pathsep + os.environ.get('PATH', '')

def _font_bul():
    # Sıra: TAN_FONT ortam değişkeni -> Linux Montserrat -> Z:\TANMedya\araclar\fonts -> Windows yedek
    adaylar = [os.environ.get('TAN_FONT', ''),
               os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'fonts', 'Montserrat[wght].ttf'),
               '/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[wght].ttf']
    adaylar += sorted(glob.glob(os.path.join(_KOK, 'araclar', 'fonts', 'Montserrat*.ttf')))
    adaylar += [r'C:\Windows\Fonts\Montserrat-ExtraBold.ttf', r'C:\Windows\Fonts\arialbd.ttf']
    for a in adaylar:
        if a and os.path.isfile(a):
            return a
    sys.exit('Font bulunamadı: TAN_FONT ortam değişkenine bir .ttf yolu verin.')

P = json.load(open(sys.argv[1], encoding='utf-8'))
OUT = P['out']; W, H = 1080, 1920
FONT = _font_bul()
TMP = P.get('tmp', os.path.join(_KOK, 'Uretim', '_tmp_reels') if os.name == 'nt' else os.path.join(tempfile.gettempdir(), 'be', 'r')); os.makedirs(TMP, exist_ok=True)

def f(sz, w=b'ExtraBold'):
    ft = ImageFont.truetype(FONT, sz)
    try: ft.set_variation_by_name(w)
    except Exception: pass
    return ft

def tick(d, cx, cy, r):
    d.ellipse([cx-r, cy-r, cx+r, cy+r], fill='#1d9bf0')
    d.line([(cx-r*.45, cy), (cx-r*.1, cy+r*.36), (cx+r*.48, cy-r*.32)], fill='white', width=int(r*.3), joint='curve')

# 1) Ses: cümle aralarını bul (sessizlik tespiti)
def silences(path):
    r = subprocess.run(['ffmpeg','-i',path,'-af','silencedetect=noise=-32dB:d=0.22','-f','null','-'],capture_output=True,text=True).stderr
    st = [float(x) for x in re.findall(r'silence_start: ([\d.]+)', r)]
    en = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', r)]
    dur = float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',path],capture_output=True,text=True).stdout)
    return list(zip(st, en)), dur

sil, vdur = silences(P['voice'])
sil = [g for g in sil if g[1] < vdur-0.1 and g[0] > 0.2]
sents = P['sentences']; n = len(sents)
# her cümle sonunu karakter oranına göre tahmin et, en yakın sessizliği seç
lens = [len(x) for x in sents]; tot = sum(lens); acc = 0; gaps = []; used = set()
for i in range(n-1):
    acc += lens[i]; exp = vdur*acc/tot
    cand = [(abs((g[0]+g[1])/2-exp), j) for j, g in enumerate(sil) if j not in used]
    if cand:
        _, j = min(cand); used.add(j); gaps.append(sil[j])
    else:
        gaps.append((exp, exp))
gaps.sort()
bounds = []; s0 = 0.0
for g in gaps: bounds.append((s0, g[0])); s0 = g[1]
bounds.append((s0, vdur))
if P.get('bounds'): bounds = [tuple(b) for b in P['bounds']]  # elle düzeltilmiş cümle sınırları
# 2) Zaman çizelgesi: her cümle bir sahneye bağlı (plan sırası)
scenes = P['scenes']  # [{clip, ss, words:[...], sent:[i,...], min:float}]
lead = 0.35; tail = 0.45; xf = 0.4
CE = P['cover'].get('dur', 1.6) if P.get('cover') else 0.0
t = 0.0; place = {}; starts = []
for k, sc in enumerate(scenes):
    starts.append(t); cur = t + (max(lead, CE + 0.15) if k == 0 else lead)
    for i in sc['sent']:
        place[i] = cur; cur += bounds[i][1]-bounds[i][0] + 0.25
    d = max(sc.get('min', 4.5), cur - t + tail)
    sc['dur'] = d; t += d
TOTAL = t
# 3) Katmanlar
base = Image.new('RGBA', (W, H))
# Marka kilidi (lockup): kompakt rozet + gündem bandı + TAN Medya imzası
# brand_pos: 'tl' sol üst | 'br' sağ alt — videolar arasında dönüşümlü kullanılır
POS = P.get('brand_pos', 'tl')
LW, LH = 700, 220; lk = Image.new('RGBA', (LW, LH)); d = ImageDraw.Draw(lk)
f1 = f(28); f2 = f(21, b'SemiBold'); t1 = P['brand_name']; w1 = d.textlength(t1, font=f1); hw = d.textlength(P['handle'], font=f2)
pw = int(max(w1 + 46, hw) + 36)  # rozet genişliği
d.rounded_rectangle([0, 0, pw, 84], 20, fill=(255,255,255,215))
d.text((18, 12), t1, font=f1, fill='#101418'); tick(d, int(18+w1+20), 29, 12)
d.text((18, 50), P['handle'], font=f2, fill='#1d6fd8')
rowy = 92; rx = 0
if P.get('band'):
    fbd = f(22, b'ExtraBold'); bt = P['band']; bw2 = int(d.textlength(bt, font=fbd)) + 28
    d.rounded_rectangle([0, rowy, bw2, rowy+38], 10, fill='#d7263d'); d.text((14, rowy+19), bt, font=fbd, fill='white', anchor='lm'); rx = bw2 + 14
fb = f(18, b'Bold'); tm = 'TANMEDYA SOCIAL'; tmw = int(d.textlength(tm, font=fb))
d.text((rx+1, rowy+20), tm, font=fb, fill=(0,0,0,140), anchor='lm'); d.text((rx, rowy+19), tm, font=fb, fill=(255,255,255,235), anchor='lm')
lw = max(pw, rx + tmw); lh = rowy + 38
if P.get('source'):
    fs2 = f(18, b'SemiBold'); sy = lh + 10
    d.text((1, sy+1), P['source'], font=fs2, fill=(0,0,0,150)); d.text((0, sy), P['source'], font=fs2, fill=(255,255,255,235))
    lw = max(lw, int(d.textlength(P['source'], font=fs2))); lh = sy + 24
lk = lk.crop((0, 0, lw, lh))
if POS == 'br':
    if P.get('source'):  # sağ altta kaynak satırı kilidin üstünde dursun
        g = lk.crop((0, 0, lw, rowy+38)); s = lk.crop((0, rowy+48, lw, lh)); lk = Image.new('RGBA', (lw, lh)); lk.paste(s, (0, 0)); lk.paste(g, (0, lh-(rowy+38)))
    # sağa hizala: her satırı sağ kenara yasla
    bb = Image.new('RGBA', (lw, lh)); 
    for y0_, y1_ in ([(0, lh-(rowy+38)-6), (lh-(rowy+38), lh-38-8), (lh-38, lh)] if P.get('source') else [(0, 84), (rowy, lh)]):
        strip = lk.crop((0, y0_, lw, y1_)); bx = strip.getbbox()
        if bx: strip = strip.crop((0, 0, bx[2], y1_-y0_)); bb.paste(strip, (lw-bx[2], y0_))
    lk = bb; base.alpha_composite(lk, (940-lw, 1250-lh))
else:
    base.alpha_composite(lk, (60, 270))
d = ImageDraw.Draw(base)
base.save(f'{TMP}/base.png')

# kapak (videonun ilk karesi = Instagram kapağı): koyu degrade + 3 satır merak kancası
if P.get('cover'):
    C = P['cover']
    im = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(im)
    for yy in range(H):  # orta bölgeyi koyulaştır, okunurluk
        a_ = int(150*max(0.0, 1-abs(yy-960)/900)); d.line([(0,yy),(W,yy)], fill=(0,0,0,a_))
    fcv = f(C.get('size', 132), b'Black'); n_ = len(C['lines']); y_ = 960 - (n_-1)*80
    for j, ln in enumerate(C['lines']):
        col = '#ffd21f' if j == C.get('accent', -1) else 'white'
        d.text((W/2, y_+j*160), ln, font=fcv, fill=col, anchor='mm', stroke_width=14, stroke_fill='black')
    if False:  # kural: kapakta dipnot/meta yazı yok
        fk = f(46, b'ExtraBold'); kw = d.textlength(C['kicker'], font=fk); ky = y_ - 150
        d.rounded_rectangle([W/2-kw/2-30, ky-38, W/2+kw/2+30, ky+38], 38, fill='#d7263d')
        d.text((W/2, ky), C['kicker'], font=fk, fill='white', anchor='mm')
    im.save(f'{TMP}/cover.png')
layers = []  # (png, start, end, fade)
if P.get('cover'): layers.append((f'{TMP}/cover.png', 0.0, CE, -0.35))
fs = f(50, b'Bold')
last_sents = set(scenes[-1]['sent'])
for i, txt in enumerate(sents):
    if i in last_sents: continue
    im = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(im)
    lines = []; cur = ''
    for w in txt.split():
        tt = (cur+' '+w).strip()
        if d.textlength(tt, font=fs) > 880 and cur: lines.append(cur); cur = w
        else: cur = tt
    lines.append(cur); lh = 66; h = len(lines)*lh+36; y0 = (1070 if POS == 'br' else 1290)-h
    mw = max(d.textlength(l, font=fs) for l in lines)
    d.rounded_rectangle([W/2-mw/2-30, y0, W/2+mw/2+30, y0+h], 24, fill=(0,0,0,150))
    for j, l in enumerate(lines): d.text((W/2, y0+18+lh/2+j*lh), l, font=fs, fill='white', anchor='mm')
    p = f'{TMP}/sub{i}.png'; im.save(p)
    a = place[i]; layers.append((p, a, a + bounds[i][1]-bounds[i][0] + 0.15, 0.15))
fw = f(P.get('word_size',108), b'Black')
for k, sc in enumerate(scenes):
    w_end = min(starts[k]+sc['dur']-0.2, starts[-1]+1.2) if k == len(scenes)-1 else starts[k]+sc['dur']-0.2
    for j, w in enumerate(sc.get('words', [])):
        a = max(starts[k] + 0.5 + j*1.3, CE + j*1.0 if k == 0 else 0)
        if a >= w_end - 0.2: continue
        im = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(im)
        d.text((W/2, (540 if POS == 'br' else 700)+j*135), w, font=fw, fill='white', anchor='mm', stroke_width=12, stroke_fill='black')
        p = f'{TMP}/w{k}_{j}.png'; im.save(p)
        layers.append((p, a, w_end, 0.25))
# kapanış paneli (son sahne)
im = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(im); y = (560 if POS == 'br' else 1250-470)
d.rounded_rectangle([60, y, W-60, y+470], 40, fill=(255,255,255,235))
ft = f(64, b'Black'); tw = d.textlength(t1, font=ft)
d.text((W/2-24, y+92), t1, font=ft, fill='#101418', anchor='mm'); tick(d, int(W/2-24+tw/2+38), y+90, 26)
d.text((W/2, y+172), P['handle'], font=f(46, b'Bold'), fill='#1d6fd8', anchor='mm')
d.text((W/2, y+242), P['close_line'], font=f(38, b'SemiBold'), fill='#3a434e', anchor='mm')
d.rounded_rectangle([W/2-210, y+306, W/2+210, y+414], 54, fill='#1d9bf0')
d.text((W/2, y+361), 'TAKİP ET', font=f(52, b'Black'), fill='white', anchor='mm')
im.save(f'{TMP}/close.png'); cs = starts[-1] + 1.4; layers.append((f'{TMP}/close.png', cs, TOTAL, 0.5))
# 4) Müzik (yumuşak piyano arpej)
sr = 44100; tt = np.arange(int(sr*(TOTAL+1)))/sr; out = np.zeros_like(tt)
ch = [[261.63,329.63,392.0],[220.0,261.63,329.63],[174.61,220.0,261.63],[196.0,246.94,293.66]]; beat = 60/P.get("bpm", 96); m = 0
while m*beat < TOTAL:
    c = ch[(m//8)%4]; fr = c[m%3]*(2 if m%4==3 else 1); s0 = int(m*beat*sr); e = min(int(sr*2.2), len(tt)-s0); x = np.arange(e)/sr
    out[s0:s0+e] += 0.18*np.exp(-x*2.6)*(1-np.exp(-x*80))*(np.sin(2*np.pi*fr*x)+0.3*np.sin(4*np.pi*fr*x)); m += 1
dl = int(sr*0.23); r = out.copy(); r[dl:] += 0.35*out[:-dl]; r /= np.max(np.abs(r))*1.05
fi, fo = int(sr*1.2), int(sr*2); r[:fi] *= np.linspace(0,1,fi); r[-fo:] *= np.linspace(1,0,fo)
wv = wave.open(f'{TMP}/music.wav','wb'); wv.setnchannels(1); wv.setsampwidth(2); wv.setframerate(sr); wv.writeframes((r*32767).astype(np.int16).tobytes()); wv.close()
# 5) ffmpeg grafiği
grade = P.get('grade', 'eq=saturation=1.0:contrast=1.0')
V = f"scale=1080:1920:flags=lanczos,{grade},fps=30,tpad=stop_mode=clone:stop_duration=10,format=yuv420p,setsar=1"
args = ['ffmpeg','-y','-v','error']
for k, sc in enumerate(scenes): args += ['-ss', str(sc.get('ss',0)), '-t', f"{sc['dur']+(xf if k<len(scenes)-1 else 0):.3f}", '-i', sc['clip']]
nv = len(scenes); args += ['-i', P['voice'], '-i', f'{TMP}/music.wav', '-loop','1','-t',f'{TOTAL:.3f}','-i',f'{TMP}/base.png']
for p,_,_,_ in layers: args += ['-loop','1','-t',f'{TOTAL:.3f}','-i',p]
fc = [f"[{k}:v]{V},trim=duration={sc['dur']+(xf if k<nv-1 else 0):.3f},setpts=PTS-STARTPTS[v{k}]" for k, sc in enumerate(scenes)]
prev = 'v0'; off = 0.0
for k in range(1, nv):
    off += scenes[k-1]['dur']; fc.append(f'[{prev}][v{k}]xfade=transition=fade:duration={xf}:offset={off:.3f}[x{k}]'); prev = f'x{k}'
fc.append(f'[{prev}][{nv+2}:v]overlay=0:0[o0]'); prev = 'o0'
for j, (p, a, b, fd) in enumerate(layers):
    idx = nv+3+j
    if fd < 0: fc.append(f'[{idx}:v]format=rgba,fade=out:st={b+fd:.2f}:d={-fd}:alpha=1[l{j}]')  # kapak: baştan tam görünür, sonda solar
    else: fc.append(f'[{idx}:v]format=rgba,fade=in:st={a:.2f}:d={fd}:alpha=1[l{j}]')
    fc.append(f"[{prev}][l{j}]overlay=enable='between(t,{a:.2f},{b:.2f})'[o{j+1}]"); prev = f'o{j+1}'
fc.append(f'[{prev}]format=yuv420p[vout]')
amix = []
for i in range(n):
    a0, a1 = bounds[i]; dms = int(place[i]*1000)
    fc.append(f'[{nv}:a]atrim={a0:.3f}:{a1:.3f},asetpts=PTS-STARTPTS,adelay={dms}|{dms}[a{i}]'); amix.append(f'[a{i}]')
fc.append(''.join(amix)+f'amix=inputs={n}:normalize=0,aformat=channel_layouts=stereo[vo]')
fc.append(f'[{nv+1}:a]volume={P.get("music_vol",0.22)},aformat=channel_layouts=stereo[mu]')
fc.append(f'[vo][mu]amix=inputs=2:normalize=0:duration=longest,atrim=0:{TOTAL:.3f},loudnorm=I=-14:TP=-1.5[aout]')
args += ['-filter_complex', ';'.join(fc), '-map','[vout]','-map','[aout]','-t',f'{TOTAL:.3f}','-c:v','libx264','-preset','medium','-crf','17','-profile:v','high','-c:a','aac','-b:a','192k','-movflags','+faststart', OUT]
subprocess.run(args, check=True)
# 6) Kapak çıktıları
if P.get('cover'):
    cp = OUT.replace('.mp4', '_kapak.jpg'); subprocess.run(['ffmpeg','-y','-v','error','-ss','0.3','-i',OUT,'-frames:v','1','-q:v','2',cp])
    Image.open(cp).crop((0, 240, 1080, 1680)).save(OUT.replace('.mp4', '_izgara_onizleme.jpg'), quality=90)
# 7) Kontrol karesi
ts = [starts[k]+min(3.2, scenes[k]['dur']-0.5) for k in range(nv)]
for k, x in enumerate(ts): subprocess.run(['ffmpeg','-y','-v','error','-ss',f'{x:.2f}','-i',OUT,'-frames:v','1','-vf','scale=270:-1',f'{TMP}/q{k}.png'])
ims = [Image.open(f'{TMP}/q{k}.png') for k in range(nv)]; sh = Image.new('RGB', (270*nv, ims[0].height))
for k, im in enumerate(ims): sh.paste(im, (270*k, 0))
sh.save(OUT.replace('.mp4', '_kontrol.png'))
print(json.dumps({'total': round(TOTAL,2), 'bounds': [[round(a,2),round(b,2)] for a,b in bounds], 'out': OUT}))
