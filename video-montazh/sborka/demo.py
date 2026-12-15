#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ДЕМО: собирает 3 фейковых телефонных клипа (ёлка / подарок / снег), пишет под них
mонтажный лист montage.example.json и собирает по нему ролик «Новый год, как в кино»
через sborka.py — ровно тот же путь, что и с настоящими видео.

    .venv/bin/python sborka/demo.py

Результат: sborka/demo/klip1-елка.mp4, klip2-подарок.mp4, klip3-снег.mp4,
montage.example.json, gotovyi-rolik.mp4
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sborka  # noqa: E402
import imageio_ffmpeg  # noqa: E402

FF = imageio_ffmpeg.get_ffmpeg_exe()
OUT = os.path.join(HERE, "demo")
W, H = 1080, 1920


def run(*a):
    p = subprocess.run([FF, "-hide_banner", "-loglevel", "error", "-y"] + list(a),
                       capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError(p.stderr[-600:])


def make():
    os.makedirs(OUT, exist_ok=True)
    # 1. Ёлка: тёмно-зелёный градиент + мерцающие «гирлянды» + боке-огоньки, 22 с
    run("-f", "lavfi", "-i",
        f"gradients=s={W}x{H}:r=30:d=22:c0=0x0e1f14:c1=0x1c3a24:speed=0.02,"
        f"drawbox=x='{W//2-120}+30*sin(t*2)':y='120+20*sin(t*3)':w=240:h=240:color=0xffe08a@0.55:t=fill,"
        f"drawbox=x='{W//2-200}+40*cos(t*1.7)':y='420+25*sin(t*2.2)':w=180:h=180:color=0xff6a4a@0.45:t=fill,"
        f"drawbox=x='{W//2+40}+35*sin(t*2.6)':y='760+30*cos(t*1.9)':w=200:h=200:color=0x6ac8ff@0.4:t=fill,"
        f"gblur=sigma=18",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", os.path.join(OUT, "klip1-елка.mp4"))
    # 2. Подарок: горизонтальный кадр (чтобы проверить кадрирование в 9:16), 12 с
    gw, gh = 1920, 1080
    run("-f", "lavfi", "-i",
        f"gradients=s={gw}x{gh}:r=30:d=12:c0=0x3a1d1d:c1=0x6b2b2b:speed=0.03,"
        f"drawbox=x='{gw//2-140}+20*sin(t*1.5)':y='{gh//2-110}':w=280:h=220:color=0xc73e3e@0.95:t=fill,"
        f"drawbox=x='{gw//2-110}+20*sin(t*1.5)':y='{gh//2-150}':w=220:h=48:color=0xe8c56a@0.95:t=fill,"
        f"drawbox=x='{gw//2-14}+20*sin(t*1.5)':y='{gh//2-110}':w=28:h=220:color=0xe8c56a@0.95:t=fill,"
        f"boxblur=2",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", os.path.join(OUT, "klip2-подарок.mp4"))
    # 3. Снег за окном: тёмно-синий + падающие «снежинки», 15 с
    rnd = ("drawbox=x='mod(137*N,iw)':y='mod(53*N+t*180,ih)':w=10:h=10:color=white@0.85:t=fill")
    expr = "+".join(rnd.replace("N", str(k * 7 + 3)) for k in range(42))
    run("-f", "lavfi", "-i",
        f"gradients=s={W}x{H}:r=30:d=15:c0=0x0a1024:c1=0x1a2a52:speed=0.01,"
        f"drawbox=x='{W//2-150}+15*sin(t*1.2)':y=620:w=300:h=300:color=0xffc46a@0.35:t=fill,"
        f"gblur=sigma=14,{expr}",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", os.path.join(OUT, "klip3-снег.mp4"))
    return [os.path.join(OUT, n) for n in ("klip1-елка.mp4", "klip2-подарок.mp4", "klip3-снег.mp4")]


def plan(k1, k2, k3):
    return {
        "title": "Новый год, как в кино (демо)",
        "size": [1080, 1920],
        "fps": 30,
        "look": {"warm": 0.7, "letterbox": 2.35, "grain": 5, "vignette": 10, "brighten": 0.6},
        "clips": [
            {"id": "1", "file": os.path.basename(k1), "volume": 1.0},
            {"id": "2", "file": os.path.basename(k2), "volume": 1.0},
            {"id": "3", "file": os.path.basename(k3), "volume": 1.0, "brighten": 0.8},
        ],
        "shots": [
            {"id": "1", "start": 4, "end": 6, "transition": {"type": "cut"}},
            {"id": "1", "start": 7, "end": 12, "transition": {"type": "fade", "dur": 0.5}},
            {"id": "2", "start": 1, "end": 6, "speed": 0.8, "zoom": 0.03, "transition": {"type": "flash", "dur": 0.2}},
            {"id": "1", "start": 14, "end": 16, "transition": {"type": "fade", "dur": 0.5}},
            {"id": "3", "start": 0, "end": 6, "speed": 0.9, "zoom": 0.03, "brighten": 0.9},
        ],
        "texts": [
            {"text": "Так начинается наш Новый год", "from": 0.2, "to": 2.0, "pos": "bottom", "size": 58},
            {"text": "Самый главный подарок — быть вместе", "from": 8.6, "to": 13.0, "pos": "bottom", "size": 54},
            {"text": "С Новым годом!", "from": 16.6, "to": 19.6, "pos": "center", "size": 96},
        ],
        "music": {},
    }


if __name__ == "__main__":
    print("1/3 Рисую три демо-клипа…")
    k1, k2, k3 = make()
    p = plan(k1, k2, k3)
    pj = os.path.join(OUT, "montage.example.json")
    with open(pj, "w", encoding="utf-8") as f:
        json.dump(p, f, ensure_ascii=False, indent=2)
    print("2/3 Монтажный лист:", os.path.relpath(pj))
    out = os.path.join(OUT, "gotovyi-rolik.mp4")
    print("3/3 Собираю ролик через sborka.py…")
    res = sborka.build(p, out, None, music_path=None, demo=True, base_dir=OUT)
    info = sborka.probe(out)
    print(f"Готово: {os.path.relpath(out)} — {info['w']}x{info['h']}, {res['seconds']} с, "
          f"{os.path.getsize(out)/1024/1024:.1f} МБ")
