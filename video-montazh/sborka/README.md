# sborka — монтажный лист → готовый MP4 (бесплатно, без API-ключей)

Один Python-скрипт + один ffmpeg. Никаких подписок, аккаунтов и интернета.
Берёт **montage.json** (тот самый монтажный лист, который выдаёт ИИ по промпту
[`prompt-rezhisser.md`](../prompt-rezhisser.md)) и собирает ролик:

- 9:16 (1080×1920) — кадр обрезается/вписывается под телефон;
- «как в кино»: тёплый цвет, полосы 2.35:1, лёгкое зерно, виньетка, подъём тёмных клипов;
- переходы: резкий стык, наплыв (fade), вспышка (flash);
- замедление (0.5–1.0×) и медленный зум на статичных кадрах;
- титры на русском (с автопереносом строк, DejaVu / Arial);
- музыка (mp3/wav) с плавным входом и выходом + звук исходных клипов (если он есть).

Проверено в песочнице: демо [`demo/gotovyi-rolik.mp4`](demo/gotovyi-rolik.mp4) —
18,8 с, 1080×1920, собрано за ~100 с на 2 ядрах.

---

## Что нужно (один раз)

1. **Python 3.10+** — [python.org/downloads](https://www.python.org/downloads/)
   (на Windows при установке поставь галочку **«Add python.exe to PATH»**).
2. **ffmpeg** — не обязательно ставить вручную: скрипт возьмёт его из пакета `imageio-ffmpeg`
   (см. ниже). Если в системе уже есть `ffmpeg` — тоже подойдёт.
3. Шрифт с кириллицей — ищется сам: DejaVu (Linux), Arial (Windows), Arial/Helvetica (macOS).

### Windows (PowerShell)

```powershell
cd путь\к\bulletproof-starter\video-montazh\sborka
python -m venv .venv
.venv\Scripts\pip install imageio-ffmpeg
.venv\Scripts\python demo.py
```

### macOS / Linux

```bash
cd путь/к/bulletproof-starter/video-montazh/sborka
python3 -m venv .venv
.venv/bin/pip install imageio-ffmpeg
.venv/bin/python demo.py
```

`demo.py` нарисует три фейковых клипа (ёлка / подарок / снег), напишет монтажный лист
`demo/montage.example.json` и соберёт `demo/gotovyi-rolik.mp4`. Это и есть проверка,
что всё работает.

---

## Как собрать ролик из СВОИХ клипов

1. Положи клипы и музыку в папку `work/` (например `work/klip1.mp4`, `work/klip2.mp4`,
   `work/klip3.mp4`, `work/music.mp3`).
2. Сделай `work/montage.json` — по образцу [`demo/montage.example.json`](demo/montage.example.json).
   В примере пути к клипам написаны относительно папки `demo/` (`klip1-елка.mp4` и т.д.) —
   в твоём `work/montage.json` пиши просто `klip1.mp4`, `klip2.mp4`, `klip3.mp4`, `music.mp3`:

```json
{
  "title": "Новый год",
  "size": [1080, 1920],
  "fps": 30,
  "look": { "warm": 0.7, "letterbox": 2.35, "grain": 5, "vignette": 10, "brighten": 0.6 },
  "clips": [
    { "id": "1", "file": "klip1.mp4", "volume": 1.0 },
    { "id": "2", "file": "klip2.mp4", "volume": 1.0 },
    { "id": "3", "file": "klip3.mp4", "volume": 1.0 }
  ],
  "shots": [
    { "id": "1", "start": 4, "end": 6, "transition": { "type": "cut" } },
    { "id": "1", "start": 7, "end": 12, "transition": { "type": "fade", "dur": 0.5 } },
    { "id": "2", "start": 1, "end": 6, "speed": 0.8, "zoom": 0.03, "transition": { "type": "flash", "dur": 0.2 } },
    { "id": "1", "start": 14, "end": 16, "transition": { "type": "fade", "dur": 0.5 } },
    { "id": "3", "start": 0, "end": 6, "speed": 0.9, "zoom": 0.03, "brighten": 0.9 }
  ],
  "texts": [
    { "text": "Так начинается наш Новый год", "from": 0.2, "to": 2.0, "pos": "bottom", "size": 58 },
    { "text": "С Новым годом!", "from": 16.6, "to": 19.6, "pos": "center", "size": 96 }
  ],
  "music": { "file": "music.mp3", "gain_db": -6, "fade_out": 1.2 }
}
```

3. Запусти:

```powershell
.venv\Scripts\python sborka.py work\montage.json -o work\rolik.mp4
```

```bash
.venv/bin/python sborka.py work/montage.json -o work/rolik.mp4
```

Готовый файл — `work/rolik.mp4` (1080×1920, H.264 + AAC, можно сразу заливать в VK Клипы / Reels).

### Что значат поля

| Поле | Смысл |
|---|---|
| `clips[].id`, `clips[].file` | номер клипа и путь к файлу: **относительно папки, где лежит `montage.json`** (например, `klip1.mp4`), или абсолютный |
| `clips[].volume` | громкость звука клипа, 1.0 = как есть, 0 = без звука |
| `clips[].use: false` | клип не брать совсем |
| `clips[].brighten` / у `shots[].brighten` | поднять тёмный клип (0–1.5) |
| `shots[].start`, `end` | **секунды от начала клипа**: какой кусок взять |
| `shots[].speed` | скорость: 0.8 = замедление, 1.0 = как есть, 1.5 = ускорение |
| `shots[].zoom` | медленный зум на куске (0.03 ≈ 6% за длительность), 0 = выключен |
| `shots[].transition` | `{"type":"cut"}` — резкий стык, `"fade"` — наплыв, `"flash"` — вспышка; `dur` — длительность в секундах |
| `shots[].skip: true` | кадр не брать (то же, что убрать строку) |
| `look.warm` | теплота «кино»: 0–1 (0.7 — заметно, 0 — без цветокора) |
| `look.letterbox` | полосы: 2.35 — кинополосы, 0/нет — без полос |
| `look.grain` | зерно, 0–12 (5 — лёгкое) |
| `look.vignette` | виньетка, 8–12 |
| `texts[].pos` | `bottom` / `center` / `top`; `from`/`to` — секунды от начала ролика; `size` — кегль (58 ≈ 3 строки на 1080p) |
| `music.gain_db` | громкость музыки, дБ: −6 — заметно тише, −12 — фон |
| `music.fade_out` | плавное затухание в конце, сек |

**Подсказка:** при замедлении бери кусок покороче (например, `start 1 end 4 speed 0.8` →
на экране 3,75 с) и помни, что сумма кусков ≈ длительность ролика.

---

## Как получить сам montage.json

Два способа:

1. **Вручную** — открой ИИ-чат, скопируй промпт из [`prompt-rezhisser.md`](../prompt-rezhisser.md),
   опиши клипы (что в кадре, сколько секунд, где пик) — и попроси дополнительно:
   «выдай результат **только JSON** по схеме из `montage.example.json`, пути к файлам — `klip1.mp4`, `klip2.mp4`, `klip3.mp4`».
   Сохрани ответ в `work/montage.json`.
2. **В песочнице** — см. [`../START-ZDES.md`](../START-ZDES.md): там я делаю то же самое
   по твоему описанию клипов.

---

## Ограничения (честно)

- Без звука: исходники без аудиодорожки → ролик будет только с музыкой (или совсем без звука).
- Переходы работают только между кадрами длиннее `dur` + 0.2 с — для коротких кусков ставь `cut`.
- Речь не распознаётся: субтитров из речи здесь нет (это отдельный шаг — Whisper/GigaAM).
- Полный пересбор каждый раз: правка одного кадра = пересборка всего ролика (для 20-секундного ролика — минута-две).
- Длинные ролики (> 60 с) на 2 ядрах собираются медленнее; для них — так же, но подождать.
- Не заменяет монтаж в CapCut по «вкусу»: это черновик «по листу» — если что-то не так,
  поправь `montage.json` и пересобери (или доведи в CapCut, если хочешь идеал).

---

## Файлы

- `sborka.py` — сборщик (один файл, ~350 строк).
- `demo.py` — генерирует демо-клипы + лист + ролик (проверка установки).
- `demo/` — результаты демо (`gotovyi-rolik.mp4`, `montage.example.json`, клипы).
- `requirements.txt` — `imageio-ffmpeg`.
