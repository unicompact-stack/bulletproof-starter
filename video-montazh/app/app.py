#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
«ИИ-режиссёр» — веб-приложение: загрузил телефонные клипы → получил монтажный лист
(последовательность, переходы, титры, стиль «как в кино») → собрал готовый MP4.

Бесплатно, локально, без API-ключей: Flask + sborka.py (ffmpeg).

Запуск:
    pip install -r requirements.txt
    python app.py                     # http://127.0.0.1:7860
    HOST=0.0.0.0 PORT=7860 python app.py   # для доступа извне (превью)
"""
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
import urllib.error
import uuid

from flask import Flask, jsonify, request, send_from_directory, render_template

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                    # video-montazh/
sys.path.insert(0, os.path.join(ROOT, "sborka"))
import sborka  # noqa: E402

UPLOAD_DIR = os.path.join(HERE, "uploads")
OUT_DIR = os.path.join(HERE, "out")
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUT_DIR, exist_ok=True)

app = Flask(__name__, template_folder="templates", static_folder="static")
app.config["MAX_CONTENT_LENGTH"] = 800 * 1024 * 1024  # 800 МБ на запрос

FILES = {}          # id -> {"path","name","info"}
JOBS = {}           # job_id -> {"state","message","out","error"}
LOCK = threading.Lock()

ALLOWED_V = {".mp4", ".mov", ".m4v", ".webm", ".mkv", ".avi", ".3gp", ".jpg", ".jpeg", ".png"}
ALLOWED_A = {".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac"}


def _safe_name(name):
    name = os.path.basename(name or "file")
    name = re.sub(r"[^\w.\-А-Яа-яЁё ]+", "_", name)
    return name[:80] or "file"


def _brightness(path, at=0.5):
    """Средняя яркость кадра 0..255 (через ffmpeg, быстро). None — если не вышло."""
    try:
        p = subprocess.run([sborka.FFMPEG, "-hide_banner", "-loglevel", "error",
                            "-ss", str(at), "-i", path, "-frames:v", "1",
                            "-vf", "scale=32:32", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                           capture_output=True, timeout=20)
        if p.returncode != 0 or not p.stdout:
            return None
        return sum(p.stdout) / len(p.stdout)
    except Exception:
        return None


# ---------------- «ИИ-режиссёр»: файлы + цель -> монтажный лист ----------------

STYLES = {
    "newyear": {"warm": 0.7, "letterbox": 2.35, "grain": 5, "vignette": 10, "brighten": 0.5},
    "cinema": {"warm": 0.5, "letterbox": 2.35, "grain": 6, "vignette": 12, "brighten": 0.3},
    "warm": {"warm": 0.8, "letterbox": 0, "grain": 0, "vignette": 8, "brighten": 0.4},
    "none": {"warm": 0, "letterbox": 0, "grain": 0, "vignette": 0, "brighten": 0},
}
MOODS = {"warm": "тёплое", "fun": "задорное", "calm": "спокойное"}


def _round(x, step=0.1):
    return round(round(x / step) * step, 2)


def make_plan(clips, goal, options):
    """clips: [{"id","name","dur","w","h","fps","audio","vcodec","bright"}]"""
    comments = []
    target = float(goal.get("duration") or 20)
    style = goal.get("style") or "newyear"
    mood = goal.get("mood") or "warm"
    hook_text = (goal.get("hook_text") or "").strip()
    final_text = (goal.get("final_text") or "").strip()
    opts = options or {}

    look = dict(STYLES.get(style, STYLES["none"]))
    if "letterbox" in opts:
        look["letterbox"] = 2.35 if opts["letterbox"] else 0
    if "grain" in opts:
        look["grain"] = 5 if opts["grain"] else 0
    if "warm" in opts and not opts["warm"]:
        look["warm"] = 0
    if "zoom" in opts and not opts["zoom"]:
        look["_nozoom"] = True

    usable = []
    for c in clips:
        dur = float(c.get("dur") or 0)
        if dur < 0.8:
            comments.append(f"Клип «{c['name']}» короче секунды — пропущен.")
            continue
        hor = c["w"] > c["h"]
        cap = min(6.0, max(1.2, dur - 0.3))
        if hor:
            cap = min(cap, 5.0)
        usable.append({"c": c, "cap": cap, "hor": hor, "dur": dur, "k": 1})
    if not usable:
        return None, "Нет подходящих клипов (нужны видео длиннее 1 секунды).", comments, {}

    if len(usable) > 8:
        comments.append(f"Клипов {len(usable)} — в ролик берём первые 8.")
        usable = usable[:8]

    def total_need():
        return sum(min(u["cap"], u["dur"] - 0.3) for u in usable)

    auto = target <= 0
    if auto:
        target = min(30.0, max(8.0, total_need()))

    # 1) по одному куску из каждого клипа
    # 2) добавляем куски по кругу, пока не наберём длительность
    def caps_sum():
        return sum(min(u["cap"], u["dur"] - 0.3) for u in usable)

    # считаем «ёмкость» клипа с учётом числа кусков: делим доступное время
    def clip_capacity(u):
        d = max(0.0, u["dur"] - 0.3)
        return min(u["cap"] * u["k"], d)

    while sum(clip_capacity(u) for u in usable) < target:
        grown = False
        for u in usable:
            if u["k"] < 3 and u["dur"] - 0.3 >= 1.2 * (u["k"] + 1):
                u["k"] += 1
                grown = True
                if sum(clip_capacity(u2) for u2 in usable) >= target:
                    break
        if not grown:
            break

    if sum(clip_capacity(u) for u in usable) < target - 0.5:
        comments.append(f"Материала хватило на {sum(clip_capacity(u) for u in usable):.1f} с "
                        f"вместо {target:.0f} — ролик получится короче.")

    # 3) конкретные куски
    shots, ci = [], 0
    for u in usable:
        c, k = u["c"], u["k"]
        d = max(0.0, u["dur"] - 0.3)
        window = d / k
        take = min(u["cap"], window * 0.85)
        if take < 1.2:
            take = min(1.2, d)
        # скорость: замедляем одиночные длинные куски (0.8x)
        # В sborka «end - start» — это длительность НА ЭКРАНЕ, а исходника тратится
        # (end - start) * speed. Значит при замедлении окно исходника даже меньше нужно.
        speed = 1.0
        if k == 1 and take >= 2.2 and not u["hor"] and mood != "fun":
            speed = 0.8
        take_screen = min(take, window / speed * 0.9)
        for j in range(k):
            src_needed = take_screen * speed
            start = j * window + (window - src_needed) / 2
            start = max(0.0, _round(min(start, max(0.0, u["dur"] - src_needed - 0.05))))
            dur_screen = take_screen
            # не вылезаем за длительность клипа: доступно исходника — (dur - start)
            max_screen = (u["dur"] - start - 0.05) / speed
            if dur_screen > max_screen:
                dur_screen = max(0.8, max_screen)
            end = _round(start + dur_screen)
            if end - start < 1.0:
                start = max(0.0, _round(end - 1.2))
            shot = {"id": c["id"], "start": start, "end": end}
            if speed != 1.0:
                shot["speed"] = speed
            # зум на статичных одиночных кусках (и на горизонтальных — оживляет кроп)
            if not look.get("_nozoom") and end - start >= 2.2 and (k == 1 or u["hor"]):
                shot["zoom"] = 0.03
            # тёмный клип — поднять
            if c.get("bright") is not None and c["bright"] < 60:
                shot["brighten"] = 0.7
                if c["id"] not in [x["id"] for x in shots]:
                    comments.append(f"Клип «{c['name']}» тёмный — поднимаем яркость.")
            elif c["bright"] is not None and c["bright"] < 85 and look.get("brighten", 0) < 0.3:
                shot["brighten"] = 0.4
            shots.append(shot)

    # 4) подгонка под целевую длительность: укорачиваем/убираем с конца
    def shot_len(s):
        return s["end"] - s["start"]  # длительность на экране

    def screen_total():
        return sum(shot_len(s) for s in shots)

    while len(shots) > 1 and screen_total() > target + 0.4:
        excess = screen_total() - target
        last = shots[-1]
        L = shot_len(last)
        if L - excess >= 1.5:
            last["end"] = _round(last["start"] + (L - excess))
            break
        else:
            shots.pop()

    # 5) переходы
    def trans_for(i, s):
        L = shot_len(s)
        if i == 0 or L < 2.2:
            return {"type": "cut"}
        if mood == "fun":
            seq = [{"type": "cut"}, {"type": "flash", "dur": 0.2}, {"type": "fade", "dur": 0.4}]
        elif mood == "calm":
            seq = [{"type": "fade", "dur": 0.6}]
        else:
            seq = [{"type": "fade", "dur": 0.5}, {"type": "cut"}, {"type": "fade", "dur": 0.5}, {"type": "flash", "dur": 0.25}]
        return dict(seq[(i - 1) % len(seq)])

    for i, s in enumerate(shots):
        s["transition"] = trans_for(i, s)

    # 6) титры
    total = round(screen_total(), 2)
    texts = []
    if hook_text:
        texts.append({"text": hook_text, "from": 0.2, "to": min(2.4, total * 0.4), "pos": "bottom", "size": 56})
    if final_text:
        texts.append({"text": final_text, "from": max(0.5, round(total - 3.2, 1)),
                      "to": round(total - 0.3, 1), "pos": "center", "size": 92})

    # 7) заметки
    for u in usable:
        if u["hor"]:
            comments.append(f"Клип «{u['c']['name']}» горизонтальный — в 9:16 обрежется по центру.")
        if u["k"] > 1:
            comments.append(f"Клип «{u['c']['name']}» взят {u['k']} кусками.")
    if not any(c.get("audio") for c in clips):
        comments.append("Звука в клипах нет — ролик будет только с музыкой (или без звука).")

    look = {k: v for k, v in look.items() if not k.startswith("_")}
    plan = {
        "title": goal.get("title") or "Ролик",
        "size": [1080, 1920],
        "fps": 30,
        "look": look,
        "clips": [{"id": c["id"], "file": c["name"], "volume": 1.0} for c in clips
                  if c["id"] in {s["id"] for s in shots}],
        "shots": shots,
        "texts": texts,
        "music": {},
    }
    meta = {"total": total, "style": style, "mood": mood}
    return plan, None, comments, meta


# ---------------- нейросеть (по желанию: OpenAI-совместимый API) ----------------

def _extract_json(text):
    """Достать JSON-объект из ответа модели (даже если он в ```json ... ```)."""
    if not text:
        return None
    t = text.strip()
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", t, re.S)
    if m:
        t = m.group(1)
    else:
        a, b = t.find("{"), t.rfind("}")
        if a != -1 and b > a:
            t = t[a:b + 1]
    try:
        return json.loads(t)
    except Exception:
        return None


def _clip_list_text(clips):
    lines = []
    for i, c in enumerate(clips, 1):
        orient = "вертикальный 9:16" if c.get("w", 1080) <= c.get("h", 1920) else "горизонтальный 16:9"
        bits = [f"{i}. id={c['id']}", f"«{c.get('title') or c.get('name')}»",
                f"{c['dur']} с", orient]
        if c.get("fps"):
            bits.append(f"{c['fps']} fps")
        bits.append("звук есть" if c.get("audio") else "без звука")
        if c.get("bright") is not None:
            bits.append("тёмный" if c["bright"] < 60 else "нормальный по свету")
        desc = (c.get("desc") or "").strip()
        if desc:
            bits.append(f"в кадре: {desc}")
        lines.append(" | ".join(bits))
    return "\n".join(lines)


def ai_plan(clips, goal, options):
    """Просит LLM (OpenAI-совместимый /chat/completions) составить монтажный лист.
    Возвращает (plan, meta) или бросает RuntimeError с понятным текстом."""
    base = (goal.get("ai_base_url") or "").strip().rstrip("/")
    key = (goal.get("ai_api_key") or "").strip()
    model = (goal.get("ai_model") or "").strip()
    if not base or not model:
        raise RuntimeError("Не указан адрес API или модель нейросети.")
    if not re.match(r"^https?://", base):
        raise RuntimeError("Адрес API должен начинаться с http:// или https://")
    if not key and not re.search(r"(localhost|127\.0\.0\.1|0\.0\.0\.0)", base):
        raise RuntimeError("Не указан API-ключ нейросети.")

    target = float(goal.get("duration") or 0)
    style = goal.get("style") or "newyear"
    mood = goal.get("mood") or "warm"
    style_desc = {"newyear": "Новый год: тепло, уют, огни, «как в кино»",
                  "cinema": "«как в кино»: тёплый цвет, полосы 2.35:1, зерно",
                  "warm": "тёплый уютный",
                  "none": "без особого стиля"}.get(style, style)
    mood_desc = MOODS.get(mood, mood)
    total_note = (f"длительность ролика примерно {target:g} секунд"
                  if target > 0 else "длительность выбери сам: 8–25 секунд")
    notes = (goal.get("notes") or "").strip()

    system = (
        "Ты — режиссёр коротких вертикальных видео (VK Клипы, Reels, Shorts) и монтажёр. "
        "Ты составляешь «монтажный лист» по описанию клипов. Ты НЕ видишь сами видео — "
        "знаешь только описания. Отвечай строго одним JSON-объектом без пояснений и без markdown."
    )
    user = f"""Цель ролика: {goal.get('title') or 'короткий ролик'}.
Стиль: {style_desc}. Настроение: {mood_desc}.
{total_note}.
Текст в начале (хук): {goal.get('hook_text') or '— можно предложить свой, 3–6 слов'}.
Текст в конце: {goal.get('final_text') or '— можно предложить свой'}.
{('Пожелания: ' + notes) if notes else ''}

Клипы (id | имя | длительность | ориентация | специфика | описание):
{_clip_list_text(clips)}

Верни JSON строго такой формы:
{{
  "shots": [
    {{"id": "id клипа из списка", "start": 0.0, "end": 2.0, "speed": 1.0, "transition": {{"type": "cut"}}}}
  ],
  "texts": [{{"text": "…", "from": 0.2, "to": 2.4, "pos": "bottom", "size": 56}}],
  "comments": ["1–3 коротких замечания по монтажу"]
}}
Правила: start/end — секунды от начала клипа; сумма (end-start) всех кадров с поправкой на speed
(замедление 0.8 растягивает кусок на экране в 1/0.8 раза) ≈ нужная длительность;
transition.type — только "cut", "fade" или "flash" (для fade/flash добавь "dur": 0.2–0.6);
speed — от 0.5 до 1.0 (0.8 — легкое замедление); order — это порядок показа.
Тексты — по-русски, короткие. Если клипов не хватает — используй клипы повторно разными кусками."""

    url = base + ("/chat/completions" if not base.endswith("/chat/completions") else "")
    body = {"model": model, "temperature": 0.4, "messages": [
        {"role": "system", "content": system}, {"role": "user", "content": user}]}
    if model.lower().startswith("o") or "gpt-5" in model.lower():
        body.pop("temperature", None)
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), method="POST",
                                 headers={"Content-Type": "application/json",
                                          **({"Authorization": "Bearer " + key} if key else {})})
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            data = json.loads(resp.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        detail = ""
        try:
            detail = e.read().decode("utf-8", "replace")[:200]
        except Exception:
            pass
        raise RuntimeError(f"Нейросеть вернула ошибку {e.code}: {detail or e.reason}")
    except Exception as e:  # noqa: BLE001
        raise RuntimeError("Не удалось связаться с нейросетью: " + str(e)[:200])
    try:
        content = data["choices"][0]["message"]["content"]
    except Exception:
        raise RuntimeError("Непонятный ответ нейросети: " + json.dumps(data)[:200])
    if isinstance(content, list):  # некоторые API возвращают список частей
        content = "".join(p.get("text", "") for p in content if isinstance(p, dict))
    parsed = _extract_json(content)
    if not parsed or not isinstance(parsed.get("shots"), list) or not parsed["shots"]:
        raise RuntimeError("Нейросеть не вернула JSON с кадрами (shots). Попробуй ещё раз или другую модель.")

    # нормализация и проверка
    ids = {c["id"]: c for c in clips}
    look = dict(STYLES.get(style, STYLES["none"]))
    if "letterbox" in options:
        look["letterbox"] = 2.35 if options["letterbox"] else 0
    if "grain" in options:
        look["grain"] = 5 if options["grain"] else 0
    if "warm" in options and not options["warm"]:
        look["warm"] = 0
    shots = []
    for s in parsed["shots"][:24]:
        cid = str(s.get("id"))
        if cid not in ids:
            continue
        c = ids[cid]
        try:
            st = max(0.0, float(s.get("start", 0)))
            en = min(float(c["dur"]) - 0.05, float(s.get("end", st + 2)))
        except Exception:
            continue
        if en - st < 0.5:
            continue
        sp = 1.0
        try:
            sp = min(1.0, max(0.5, float(s.get("speed", 1.0))))
        except Exception:
            pass
        tr = s.get("transition") or {}
        tt = str(tr.get("type", "cut")).lower()
        if tt not in ("cut", "fade", "flash"):
            tt = "cut"
        t = {"type": tt}
        if tt != "cut":
            try:
                t["dur"] = min(0.8, max(0.15, float(tr.get("dur", 0.4))))
            except Exception:
                t["dur"] = 0.4
        shot = {"id": cid, "start": round(st, 2), "end": round(en, 2)}
        if sp != 1.0:
            shot["speed"] = round(sp, 2)
        if s.get("zoom"):
            shot["zoom"] = 0.03
        shot["transition"] = t
        shots.append(shot)
    if not shots:
        raise RuntimeError("В ответе нейросети не нашлось ни одного корректного кадра.")
    for sh in shots:
        if sh["transition"]["type"] != "cut" and (sh["end"] - sh["start"]) < sh["transition"].get("dur", 0.4) + 0.3:
            sh["transition"] = {"type": "cut"}
    texts = []
    for t in (parsed.get("texts") or [])[:4]:
        txt = str(t.get("text", "")).strip()
        if not txt:
            continue
        try:
            fr = max(0.0, float(t.get("from", 0)))
            to = float(t.get("to", fr + 2))
            pos = t.get("pos") if t.get("pos") in ("bottom", "center", "top") else "bottom"
            size = int(t.get("size", 56))
            size = min(120, max(28, size))
        except Exception:
            continue
        if to - fr >= 0.5:
            texts.append({"text": txt[:80], "from": round(fr, 2), "to": round(to, 2), "pos": pos, "size": size})

    comments = [str(x)[:200] for x in (parsed.get("comments") or []) if str(x).strip()][:4]
    plan = {"title": goal.get("title") or "Ролик", "size": [1080, 1920], "fps": 30, "look": look,
            "clips": [{"id": cid, "file": ids[cid]["name"], "volume": 1.0}
                      for cid in {s["id"] for s in shots}],
            "shots": shots, "texts": texts, "music": {}}
    total = round(sum((sh["end"] - sh["start"]) for sh in shots), 2)
    # переходы fade/flash «съедают» dur секунд на стыке — реальная длина ролика меньше
    overlaps = sum(sh["transition"].get("dur", 0) for sh in shots if sh["transition"]["type"] != "cut")
    visible = max(1.0, total - overlaps)
    for t in texts:  # титры, уехавшие за конец ролика, прижимаем к финалу
        if t["from"] >= visible:
            ln = min(t["to"] - t["from"], 2.5)
            t["to"] = round(visible, 2)
            t["from"] = round(max(0.0, visible - ln), 2)
        elif t["to"] > visible:
            t["to"] = round(visible, 2)
            if t["to"] - t["from"] < 0.6:
                t["from"] = round(max(0.0, visible - 0.6), 2)
    return plan, {"total": total, "engine": "ai", "model": model}, comments


# ---------------- маршруты ----------------

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/health")
def health():
    return jsonify({"ok": True, "ffmpeg": bool(sborka.FFMPEG), "font": bool(sborka.FONT)})


@app.route("/api/upload", methods=["POST"])
def upload():
    files = request.files.getlist("files") or ([request.files["file"]] if "file" in request.files else [])
    if not files:
        return jsonify({"error": "Нет файлов"}), 400
    out = []
    for f in files:
        ext = os.path.splitext(f.filename)[1].lower()
        fid = uuid.uuid4().hex[:10]
        safe = _safe_name(f.filename)
        if ext in ALLOWED_A:
            path = os.path.join(UPLOAD_DIR, fid + "__" + safe)
            f.save(path)
            out.append({"id": fid, "name": os.path.basename(path), "title": safe, "kind": "audio",
                        "size": os.path.getsize(path)})
            continue
        if ext not in ALLOWED_V:
            out.append({"error": f"Формат {ext} не поддерживается", "title": safe})
            continue
        path = os.path.join(UPLOAD_DIR, fid + "__" + safe)
        f.save(path)
        info = sborka.probe(path)
        bright = _brightness(path, min(0.5, max(0.1, info["dur"] / 2)))
        rec = {"id": fid, "name": os.path.basename(path), "title": safe, "kind": "video",
               "size": os.path.getsize(path), "dur": round(info["dur"], 1),
               "w": info["w"], "h": info["h"], "fps": info["fps"], "audio": info["audio"],
               "vcodec": info["vcodec"], "bright": None if bright is None else round(bright, 1)}
        FILES[fid] = rec
        out.append(rec)
    return jsonify({"files": out})


@app.route("/api/plan", methods=["POST"])
def plan_route():
    data = request.get_json(force=True, silent=True) or {}
    clips, musics = [], []
    for f in data.get("files", []):
        rec = FILES.get(f.get("id")) or {}
        if not rec:
            return jsonify({"error": "Файл не найден на сервере (он перезапускался?). Загрузите клипы заново."}), 400
        if f.get("kind") == "audio" or (rec.get("kind") == "audio"):
            musics.append(f)
            continue
        merged = dict(rec)
        merged.update({k: v for k, v in f.items() if v is not None})
        merged["id"] = f.get("id")
        clips.append(merged)
    if not clips:
        return jsonify({"error": "Сначала загрузите хотя бы один клип."}), 400
    goal = data.get("goal") or {}
    options = data.get("options") or {}
    engine = (goal.get("engine") or "rules").lower()
    if engine == "ai":
        try:
            plan, meta, comments = ai_plan(clips, goal, options)
        except RuntimeError as e:
            return jsonify({"error": str(e), "ai_error": True}), 400
    else:
        plan, err, comments, meta = make_plan(clips, goal, options)
        if err:
            return jsonify({"error": err, "comments": comments}), 400
        meta["engine"] = "rules"
    # музыка: первый аудиофайл
    music_name = None
    if musics:
        m = musics[0]
        rec = FILES.get(m.get("id")) or {}
        music_name = rec.get("name") or m.get("name")
    if music_name:
        gain = float(options.get("music_gain_db", -8))
        plan["music"] = {"file": music_name, "gain_db": gain, "fade_out": 1.2}
    # человекочитаемая таблица для UI
    titles = {c["id"]: c.get("title") or c.get("name") for c in clips}
    rows = []
    for i, s in enumerate(plan["shots"]):
        L = s["end"] - s["start"]  # длительность на экране
        rows.append({
            "n": i + 1, "clip": titles.get(s["id"], s["id"]),
            "from": s["start"], "to": s["end"], "len": round(L, 1),
            "speed": s.get("speed", 1.0), "zoom": bool(s.get("zoom")),
            "transition": s.get("transition", {}).get("type", "cut"),
            "brighten": s.get("brighten"),
        })
    return jsonify({"plan": plan, "rows": rows, "comments": comments, "total": meta.get("total"),
                    "has_music": bool(music_name), "engine": meta.get("engine", "rules"),
                    "model": meta.get("model")})


def _run_job(job_id, plan):
    try:
        JOBS[job_id]["message"] = "Собираю ролик (ffmpeg)…"
        music = (plan.get("music") or {}).get("file")
        out_name = job_id + "__rolik.mp4"
        out_path = os.path.join(OUT_DIR, out_name)
        res = sborka.build(plan, out_path, None, music_path=music, demo=False, base_dir=UPLOAD_DIR)
        JOBS[job_id].update({"state": "done", "out": "/out/" + out_name,
                             "seconds": res["seconds"], "message": "Готово"})
    except SystemExit as e:  # sborka.py выходит через sys.exit с текстом ошибки
        JOBS[job_id].update({"state": "error", "error": str(e) or "Ошибка сборки"})
    except Exception as e:  # noqa: BLE001
        JOBS[job_id].update({"state": "error", "error": str(e)[:600]})


@app.route("/api/render", methods=["POST"])
def render():
    data = request.get_json(force=True, silent=True) or {}
    plan = data.get("plan")
    if not isinstance(plan, dict) or not plan.get("shots"):
        return jsonify({"error": "Нет монтажного листа"}), 400
    job_id = uuid.uuid4().hex[:10]
    JOBS[job_id] = {"state": "queued", "message": "В очереди", "created": time.time()}
    t = threading.Thread(target=_run_job, args=(job_id, plan), daemon=True)
    t.start()
    return jsonify({"job_id": job_id})


@app.route("/api/status/<job_id>")
def status(job_id):
    j = JOBS.get(job_id)
    if not j:
        return jsonify({"state": "error", "error": "Задача не найдена"}), 404
    return jsonify(j)


@app.route("/out/<path:name>")
def out_file(name):
    return send_from_directory(OUT_DIR, name, conditional=True)


@app.errorhandler(413)
def too_big(_e):
    return jsonify({"error": "Файл слишком большой (лимит ~800 МБ на запрос)."}), 413


if __name__ == "__main__":
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "7860"))
    print(f"ИИ-режиссёр: http://{host}:{port}")
    app.run(host=host, port=port, threaded=True, debug=False)
