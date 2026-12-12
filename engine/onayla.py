#!/usr/bin/env python3
# TAN Medya — Onay Kapisi: Yalnizca Erdinc Karatas'in onayladigi taslak yayinlanir.
# Kullanim:
#   py -3.14 engine\onayla.py listele          -> onay bekleyen taslaklari gosterir
#   py -3.14 engine\onayla.py <stamp>           -> secilen taslagi Blog + Instagram'a yayinlar
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
ENGINE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ENGINE_DIR)

import report_builder
import site_builder

DRAFT_ROOT = os.path.join(ROOT, 'onay_bekleyen')
PUBLIC_DIR = os.path.join(ROOT, 'public')
MEDIA_DIR = os.path.join(PUBLIC_DIR, 'media')
DATA_FILE = os.path.join(PUBLIC_DIR, 'data', 'posts.json')
PENDING_FILE = os.path.join(ROOT, 'pending_publish.json')


def listele():
    if not os.path.isdir(DRAFT_ROOT):
        print('ONAY_BEKLEYEN_YOK')
        return
    for stamp in sorted(os.listdir(DRAFT_ROOT)):
        pk = os.path.join(DRAFT_ROOT, stamp, 'paket.json')
        if os.path.isfile(pk):
            d = json.load(open(pk, encoding='utf-8'))
            print(f"{stamp} | onay={d.get('approved')} | {d['post']['title']}")


def yayinla(stamp):
    draft_dir = os.path.join(DRAFT_ROOT, stamp)
    pk_path = os.path.join(draft_dir, 'paket.json')
    if not os.path.isfile(pk_path):
        sys.exit(f'TASLAK_YOK | {stamp}')
    pk = json.load(open(pk_path, encoding='utf-8'))

    # 1) Taslak medyayi public/media altina tasi
    os.makedirs(MEDIA_DIR, exist_ok=True)
    for fn in os.listdir(draft_dir):
        if fn.lower().endswith(('.mp4', '.jpg', '.jpeg', '.png')) and '_kontrol' not in fn and '_izgara' not in fn:
            shutil.copy2(os.path.join(draft_dir, fn), os.path.join(MEDIA_DIR, fn))

    # 2) Blog kaydi + site derleme
    posts = json.load(open(DATA_FILE, encoding='utf-8'))
    posts = [p for p in posts if p.get('slug') != pk['post']['slug']]
    posts.insert(0, pk['post'])
    json.dump(posts, open(DATA_FILE, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    site_builder.build()
    report_builder.write_report()

    # 3) Git push (Vercel otomatik yayinlar)
    subprocess.run(['git', 'add', 'public/'], cwd=ROOT)
    subprocess.run(['git', 'commit', '-m', f'Onayli yayin: {stamp}'], cwd=ROOT)
    subprocess.run(['git', 'push'], cwd=ROOT)

    # 4) Instagram yayini
    pub = dict(pk['publish'])
    pub['approved'] = True
    json.dump(pub, open(PENDING_FILE, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    r = subprocess.run([sys.executable, os.path.join(ENGINE_DIR, 'meta_publish.py')], cwd=ROOT)
    if r.returncode == 0:
        pk['approved'] = True
        json.dump(pk, open(pk_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
        subprocess.run(['git', 'add', 'public/data/posts.json'], cwd=ROOT)
        subprocess.run(['git', 'commit', '-m', f'Instagram kaydi: {stamp}'], cwd=ROOT)
        subprocess.run(['git', 'push'], cwd=ROOT)
        print(f'ONAYLI_YAYIN_OK | {stamp}')


if __name__ == '__main__':
    if len(sys.argv) < 2 or sys.argv[1] == 'listele':
        listele()
    else:
        yayinla(sys.argv[1])
