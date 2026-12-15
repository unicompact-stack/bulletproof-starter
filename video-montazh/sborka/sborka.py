#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Сборка ролика по монтажному листу (montage.json) через ffmpeg.

Бесплатно, локально, без API-ключей. Короткие клипы (< 12 с) собираются
ОДНИМ проходом ffmpeg: кадрирование 9:16, «как в кино» (тёплый цвет, полосы,
зерно, виньетка), переходы (резкий стык / наплыв / вспышка), замедление,
медленный зум на статичных кадрах, титры (кириллица, DejaVu), музыка.

Установка (один раз):
    python3 -m venv .venv
    .venv/bin/pip install imageio-ffmpeg
    (если в системе уже есть ffmpeg — imageio-ffmpeg не обязателен, скрипт его найдёт;
     шрифт для титров ищется сам: DejaVu на Linux, Arial на Windows/macOS)

Запуск:
    .venv/bin/python sborka.py montage.json -o ../output/rolik.mp4

montage.json — пример в demo/montage.example.json. Таймкоды — секунды от начала клипа.
Пути к файлам — относительно папки, где лежит montage.json (или абсолютные).
Поля: id, file, out (доля 0..1 или {x,y} — куда поставить кадр), volume (0..1),
       use (false — не брать), scale_to (>= 1 — увеличить кадр).

Сделано по видео-разделу: https://github.com/unicompact-stack/bulletproof-starter
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

def _find_ffmpeg():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        pass
    exe = os.environ.get("FFMPEG") or shutil.which("ffmpeg")
    if exe:
        return exe
    sys.exit("Не найден ffmpeg. Либо установи пакет imageio-ffmpeg (pip install imageio-ffmpeg), "
             "либо системный ffmpeg (winget install ffmpeg / brew install ffmpeg / apt install ffmpeg).")


FFMPEG = _find_ffmpeg()


def _find_fonts():
    """Ищет шрифт с кириллицей: Linux (DejaVu), Windows (Arial), macOS (Arial/Helvetica)."""
    cands = [
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        ("C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/arial.ttf"),
        ("C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/segoeui.ttf"),
        ("/System/Library/Fonts/Supplemental/Arial Bold.ttf",
         "/System/Library/Fonts/Supplemental/Arial.ttf"),
        ("/System/Library/Fonts/Helvetica.ttc", "/System/Library/Fonts/Helvetica.ttc"),
        ("/Library/Fonts/Arial Bold.ttf", "/Library/Fonts/Arial.ttf"),
    ]
    for b, r in cands:
        if os.path.exists(b) and os.path.exists(r):
            return b, r
    return "", ""


FONT, FONT_TXT = _find_fonts()

# ---------- маленькие помощники ----------


def run(args, quiet=True):
    p = subprocess.run([FFMPEG, "-hide_banner", "-loglevel", "error"] + args,
                       capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError("ffmpeg: " + (p.stderr or "ошибка").strip()[-800:])
    return p


def probe(path):
    p = subprocess.run([FFMPEG, "-hide_banner", "-i", path], capture_output=True, text=True)
    s = p.stderr
    dur = 0.0
    m = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", s)
    if m:
        dur = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    vid = None
    for line in s.splitlines():
        if "Video:" in line and not line.strip().startswith("Metadata"):
            m2 = re.search(r"Video: (\w+).*?\b(\d{2,5})x(\d{2,5})\b", line)
            if m2:
                vid = m2
                break
    aud = bool(re.search(r"Stream #\d+:\d+.*?Audio:", s))
    fps = 30.0
    mf = re.search(r"(\d+(?:\.\d+)?) fps", s)
    if mf:
        fps = float(mf.group(1))
    return {
        "dur": dur,
        "w": int(vid.group(2)) if vid else 0,
        "h": int(vid.group(3)) if vid else 0,
        "vcodec": vid.group(1) if vid else "",
        "audio": aud,
        "fps": fps,
    }


def esc(text):
    """Экранирование для drawtext (значение text=...)."""
    return (text.replace("\\", "\\\\").replace(":", "\\:")
            .replace("'", "\u2019").replace("`", "\u2019")
            .replace("%", "\\%").replace(",", "\\,")
            .replace("[", "(").replace("]", ")"))


def num(x):
    return f"{float(x):.4f}".rstrip("0").rstrip(".")


# ---------- «как в кино» ---------



def wrap_text(text, size, frame_w):
    """Переносит длинный текст на строки, чтобы влез в ~88% ширины кадра."""
    max_chars = max(6, int(frame_w * 0.88 / (size * 0.60)))
    lines = []
    for para in text.split("\n"):
        words = para.split()
        cur = ""
        for w in words:
            cand = (cur + " " + w).strip()
            if len(cand) <= max_chars or not cur:
                cur = cand
            else:
                lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
    return lines or [text]


# ---------- основной сценарий ----------


def build(plan, out_path, workdir, music_path=None, gain_db=0.0, demo=False, base_dir=None):
    W, H = plan.get("size", [1080, 1920])
    fps = int(plan.get("fps", 30))
    look = dict(plan.get("look") or {})
    clips_by_id = {}
    for c in plan.get("clips", []):
        cc = dict(c)
        f0 = cc.get("file", "")
        if f0 and not os.path.isabs(f0) and base_dir:
            cand = os.path.join(base_dir, f0)
            if os.path.exists(cand):
                cc["file"] = cand
        clips_by_id[cc["id"]] = cc
    shots = [s for s in plan.get("shots", []) if not s.get("skip")]
    if not shots:
        sys.exit("В монтажном листе нет ни одного кадра (shots).")

    inputs = []
    n_in = 0         # сколько уже добавлено -i (индекс входа в filter_complex)
    fc = []          # общий filter_complex
    # готовим каждый кадр: [sN] — видео, [aN] — метка (если есть аудио)
    seg_labels = []
    for i, s in enumerate(shots):
        c = clips_by_id.get(s.get("id"))
        if not c:
            sys.exit(f"Кадр {i+1}: клип '{s.get('id')}' не найден в clips.")
        if c.get("use") is False:
            sys.exit(f"Кадр {i+1}: клип '{c['id']}' помечен use:false.")
        path = c["file"]
        if not os.path.isabs(path) and base_dir:
            cand = os.path.join(base_dir, path)
            if os.path.exists(cand):
                path = cand
        if not os.path.exists(path):
            sys.exit(f"Кадр {i+1}: файл не найден: {path} (путь в montage.json — относительно папки, где лежит montage.json)")
        info = probe(path)
        start = float(s.get("start", 0))
        end = float(s.get("end", start + 1))
        dur = max(0.2, end - start)
        if info["dur"] and end > info["dur"] + 0.05:
            dur = max(0.2, info["dur"] - start)
        speed = float(s.get("speed", 1.0))
        src_dur = dur * speed
        zoom = float(s.get("zoom", 0) or 0)
        # «как в кино»: общий стиль + возможная поправка на конкретный кадр
        L = dict(look)
        if s.get("brighten") is not None:
            L["brighten"] = float(s.get("brighten") or 0)
        is_img = info["vcodec"] in ("png", "mjpeg", "jpeg", "webp", "bmp")

        # входные потоки
        if is_img:
            f_in = n_in
            inputs += ["-loop", "1", "-framerate", str(fps), "-t", num(dur * speed + 0.5), "-i", path]
            n_in += 1
            has_audio = False
        else:
            f_in = n_in
            inputs += ["-ss", num(start), "-t", num(src_dur + (0.5 if src_dur < (info["dur"] - start) else 0)), "-i", path]
            n_in += 1
            has_audio = info["audio"]
        k = len(seg_labels)
        v = f"[{f_in}:v]"
        steps = [f"{v}setpts=PTS-STARTPTS,setsar=1,fps={fps},format=yuv420p"]
        steps.append(f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H}")
        # ВАЖНО: zoompan сбрасывает PTS и «съедает» замедление, поэтому зум — ДО setpts.
        if zoom:
            z = zoom * 2.2
            n_frames = max(1, int(round(src_dur * fps)))
            steps.append(
                f"zoompan=z='1+{num(z)}*min(on/{n_frames},1)':"
                f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps={fps}")
            steps.append("setsar=1")  # zoompan ставит SAR 10240:10239 — ломает concat
        if speed != 1.0:
            steps.append(f"setpts=PTS/{num(speed)}")
            if zoom:
                steps.append(f"fps={fps}")
        lh = 0
        if L.get("letterbox"):
            lh = int(round(H * (1 - 1 / look["letterbox"]) / 2 / 2)) * 2
            steps.append(f"drawbox=x=0:y=0:w=iw:h={lh}:color=black:t=fill")
            steps.append(f"drawbox=x=0:y={H - lh}:w=iw:h={lh}:color=black:t=fill")
        if L.get("warm"):
            wv = float(look["warm"])
            steps.append(f"colorchannelmixer=rr={1+wv*0.18:.3f}:gg={1+wv*0.06:.3f}:bb={1-wv*0.14:.3f}")
            steps.append(f"eq=saturation={1-wv*0.18:.3f}:contrast={1+wv*0.06:.3f}")
        if L.get("brighten"):
            bv = float(L["brighten"])
            steps.append(f"eq=brightness={bv*0.18:.3f}:contrast={1+bv*0.08:.3f}")
        if L.get("vignette"):
            steps.append(f"vignette=angle=PI/{num(L['vignette'])}")
        if L.get("grain"):
            steps.append(f"noise=alls={num(L['grain'])}:allf=t+u")
        steps.append(f"trim=duration={num(dur)},setpts=PTS-STARTPTS")
        steps.append("format=yuv420p")
        # единый таймбаз у всех кадров (иначе zoompan даёт 1/1000000 и пары concat/xfade ругаются)
        steps.append("settb=AVTB")
        steps.append(f"setpts=round(PTS*{fps}/1000000)*1000000/{fps}")
        fc.append(",".join(steps) + f"[s{k}]")

        # аудио кадра
        if has_audio and not demo:
            abits = [f"[{f_in}:a]asetpts=PTS-STARTPTS"]
            if speed != 1.0:
                abits.append(f"atempo={num(speed)}")
            abits.append(f"volume={num(float(c.get('volume', 1.0)))}")
            abits.append(f"apad=whole_dur={num(dur)}")
            abits.append(f"atrim=0:{num(dur)},asetpts=PTS-STARTPTS")
            fc.append(",".join(abits) + f"[a{k}]")
            seg_labels.append(("s" + str(k), "a" + str(k)))
        else:
            seg_labels.append(("s" + str(k), None))

    # склейка с переходами
    cur_v = "s0"
    cur_a = seg_labels[0][1]
    cur_len = float(shots[0].get("end", 1)) - float(shots[0].get("start", 0))
    # точные длительности для переходов: считаем по trim
    durs = []
    for i, s in enumerate(shots):
        info = probe(clips_by_id[s["id"]]["file"])
        st = float(s.get("start", 0)); en = float(s.get("end", st + 1))
        d = max(0.2, en - st)
        if info["dur"]:
            d = min(d, max(0.2, info["dur"] - st))
        durs.append(d)

    for i in range(1, len(shots)):
        tr = shots[i].get("transition") or {}
        kind = (tr.get("type") or "cut").lower()
        td = float(tr.get("dur", 0.4))
        nxt_v = f"s{i}"
        nxt_a = seg_labels[i][1]
        if kind in ("fade", "dissolve", "flash") and durs[i] > td + 0.2 and cur_len > td + 0.2:
            off = max(0.0, cur_len - td)
            xkind = "fadewhite" if kind == "flash" else "fade"
            fc.append(f"[{cur_v}][{nxt_v}]xfade=transition={xkind}:duration={num(td)}:offset={num(off)}[xf{i}]")
            fc.append(f"[xf{i}]settb=AVTB[x{i}]")
            cur_v = f"x{i}"
            cur_len = cur_len + durs[i] - td
            if cur_a and nxt_a:
                fc.append(f"[{cur_a}][{nxt_a}]acrossfade=d={num(td)}[xa{i}]")
                cur_a = f"xa{i}"
            elif nxt_a and not cur_a:
                fc.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{num(cur_len - durs[i])}[a0sil]")
                fc.append(f"[a0sil][{nxt_a}]acrossfade=d={num(td)}[xa{i}]")
                cur_a = f"xa{i}"
        else:
            fc.append(f"[{cur_v}][{nxt_v}]concat=n=2:v=1:a=0[c{i}]")
            cur_v = f"c{i}"
            cur_len += durs[i]
            if cur_a and nxt_a:
                fc.append(f"[{cur_a}][{nxt_a}]concat=n=2:v=1:a=0[ca{i}]")
                cur_a = f"ca{i}"
            elif nxt_a and not cur_a:
                fc.append(f"anullsrc=r=48000:cl=stereo,atrim=0:{num(cur_len - durs[i])}[a0sil{i}]")
                fc.append(f"[a0sil{i}][{nxt_a}]concat=n=2:v=1:a=0[ca{i}]")
                cur_a = f"ca{i}"

    total = cur_len
    video_label = cur_v
    audio_label = cur_a

    # титры (текст/титр) — с автопереносом строк по ширине кадра
    for j, t in enumerate(plan.get("texts", [])):
        txt = str(t.get("text", "")).strip()
        if not txt:
            continue
        ts = float(t.get("from", 0)); te = float(t.get("to", ts + 2))
        te = min(te, total)
        if te <= ts:
            continue
        size = int(t.get("size", 54))
        color = str(t.get("color", "white")).replace("#", "0x")
        dy = int(t.get("y", 0))
        pos = t.get("pos", "bottom")
        font = FONT if t.get("bold", True) else FONT_TXT
        lines = wrap_text(txt, size, W)
        lh_px = int(round(size * 1.25))
        n = len(lines)
        alpha = f"if(between(t,{num(ts)},{num(te)}),min(1,(t-{num(ts)})/0.35)*min(1,({num(te)}-t)/0.35),0)"
        for li, line in enumerate(lines):
            if pos == "center":
                yexpr = f"({H} - {n}*{lh_px})/2 + {li * lh_px}"
            elif pos == "top":
                yexpr = f"{lh} + {H}*0.10 + {li * lh_px}"
            else:
                yexpr = f"{H} - {H}*0.16 - {(n - li) * lh_px} + ({dy})"
            ff_opt = f"fontfile={font}:" if font else ""
            fc.append(
                f"[{video_label}]drawtext={ff_opt}text='{esc(line)}':fontcolor={color}:fontsize={size}:"
                f"x=(w-text_w)/2:y={yexpr}:shadowcolor=black@0.6:shadowx=3:shadowy=3:"
                f"borderw=0:alpha='{alpha}'[t{j}_{li}]")
            video_label = f"t{j}_{li}"

    # музыка (заглушка в демо)
    music_label = None
    if music_path and os.path.exists(music_path):
        mi = n_in
        inputs += ["-stream_loop", "-1", "-i", music_path]
        n_in += 1
        f_out = float(plan.get("music", {}).get("fade_out", 1.2))
        g = float(plan.get("music", {}).get("gain_db", gain_db))
        fc.append(
            f"[{mi}:a]atrim=0:{num(total)},asetpts=PTS-STARTPTS,volume={num(g)}dB,"
            f"afade=t=in:st=0:d=0.4,afade=t=out:st={num(max(0, total-f_out))}:d={num(f_out)}[mus]")
        music_label = "mus"
    elif demo:
        mi = n_in
        inputs += ["-f", "lavfi", "-i", f"aevalsrc='0.12*(sin(2*PI*262*t)+0.6*sin(2*PI*330*t)+0.5*sin(2*PI*392*t))*(1+0.3*sin(2*PI*0.5*t))':s=48000:d={num(total)}"]
        n_in += 1
        g = float(plan.get("music", {}).get("gain_db", -6))
        fc.append(f"[{mi}:a]atrim=0:{num(total)},volume={num(g)}dB,"
                  f"afade=t=in:st=0:d=0.4,afade=t=out:st={num(max(0, total-1.2))}:d=1.2[mus]")
        music_label = "mus"

    if audio_label and music_label:
        fc.append(f"[{audio_label}][{music_label}]amix=inputs=2:duration=first:normalize=0[aout]")
        final_a = "aout"
    elif audio_label:
        fc.append(f"[{audio_label}]anull[aout]")
        final_a = "aout"
    elif music_label:
        fc.append(f"[{music_label}]anull[aout]")
        final_a = "aout"
    else:
        mi = n_in
        inputs += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
        n_in += 1
        fc.append(f"[{mi}:a]atrim=0:{num(total)}[aout]")
        final_a = "aout"

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    args = ["-y"] + inputs + ["-filter_complex", ";".join(fc),
                              "-map", f"[{video_label}]", "-map", f"[{final_a}]",
                              "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                              "-pix_fmt", "yuv420p", "-r", str(fps),
                              "-c:a", "aac", "-b:a", "160k",
                              "-t", num(total), "-movflags", "+faststart", out_path]
    run(args)
    return {"out": out_path, "seconds": round(total, 2), "shots": len(shots)}


def main():
    ap = argparse.ArgumentParser(description="Сборка ролика по монтажному листу (montage.json)")
    ap.add_argument("plan", help="путь к montage.json")
    ap.add_argument("-o", "--out", default="rolik.mp4", help="готовый файл")
    ap.add_argument("--music", help="файл музыки (mp3/wav); если не указан — из plan.music.file")
    ap.add_argument("--music-gain-db", type=float, default=0.0, help="громкость музыки, дБ (например -6)")
    ap.add_argument("--demo", action="store_true", help="демо-режим: без звука исходников, музыка-заглушка")
    ap.add_argument("--workdir", default=None)
    a = ap.parse_args()
    with open(a.plan, encoding="utf-8") as f:
        plan = json.load(f)
    music = a.music or (plan.get("music") or {}).get("file")
    if music and not os.path.isabs(music):
        music = os.path.join(os.path.dirname(os.path.abspath(a.plan)), music)
    work = a.workdir or tempfile.mkdtemp(prefix="sborka-")
    base_dir = os.path.dirname(os.path.abspath(a.plan))
    try:
        res = build(plan, a.out, work, music_path=music, gain_db=a.music_gain_db, demo=a.demo, base_dir=base_dir)
    finally:
        if not a.workdir:
            shutil.rmtree(work, ignore_errors=True)
    info = probe(res["out"])
    mb = os.path.getsize(res["out"]) / 1024 / 1024
    print(f"Готово: {res['out']}")
    print(f"  {info['w']}x{info['h']}, {res['seconds']} с, {res['shots']} кадров, {mb:.1f} МБ")


if __name__ == "__main__":
    main()
