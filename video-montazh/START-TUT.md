# Как настроить всё у себя, в VS Code (по шагам, бесплатно)

Два момента, коротко:

- **VS Code** — это просто редактор. Он бесплатный, но **сам по себе ничего не «делает с видео»**.
  Видео делают Python-скрипт + ffmpeg (лежат в `video-montazh/sborka`) — они работают и без VS Code.
- **VS Code нужен, чтобы удобно править `montage.json`, видеть файлы и, если захочешь,
  пользоваться ИИ-помощником** (GitHub Copilot, бесплатный тариф; или Claude Code / Codex — но
  это уже платно). Без VS Code то же самое делается в Блокноте и PowerShell — см. README в `sborka`.

В песочнице (через меня) AI-подписка не нужна вовсе — см. [`START-ZDES.md`](START-ZDES.md).

---

## Что понадобится (всё бесплатно)

1. **Python 3.10+** — [python.org/downloads](https://www.python.org/downloads/)
   ⚠️ на Windows при установке отметь **«Add python.exe to PATH»**.
2. **VS Code** — [code.visualstudio.com](https://code.visualstudio.com/)
3. **Клипы и музыка** — твои файлы с телефона (mp4/mov) и трек (mp3/wav).
   Положи их, например, в `Документы\rolik\klip1.mp4`, `klip2.mp4`, `klip3.mp4`, `music.mp3`.
4. *(необязательно)* **ffmpeg в системе** — не нужен: скрипт возьмёт его из пакета `imageio-ffmpeg`.

---

## Шаг 1. Скачай себе папку проекта

Есть готовый репозиторий на GitHub: `unicompact-stack/bulletproof-starter`.

**Вариант А — без git:** на GitHub открой репозиторий → зелёная кнопка **Code** → **Download ZIP**
→ распакуй, например в `Документы\bulletproof-starter`.

**Вариант Б — через VS Code (если у тебя уже есть git):**
1. Открой VS Code → `Файл → Открыть папку…` → выбери распакованную папку (или клонируй:
   слева значок «Исходный код» → Clone Repository → вставь ссылку на репозиторий).
2. Убедись, что ты в **левой панели** видишь папку `video-montazh`.

---

## Шаг 2. Открой терминал VS Code

Меню **Terminal → New Terminal** (или `Ctrl` + `` ` ``). Внизу откроется командная строка.
Дальше — команды оттуда.

---

## Шаг 3. Установи окружение Python (один раз)

**Windows (PowerShell):**
```powershell
cd video-montazh\sborka
python -m venv .venv
.venv\Scripts\pip install imageio-ffmpeg
```

**macOS / Linux (Terminal):**
```bash
cd video-montazh/sborka
python3 -m venv .venv
.venv/bin/pip install imageio-ffmpeg
```

Если на Windows команда `python` не находится — попробуй `py -3 -m venv .venv` и дальше
`.venv\Scripts\pip …` (то же самое).

---

## Шаг 4. Проверь, что всё работает (демо)

```powershell
.venv\Scripts\python demo.py        # Windows
.venv/bin/python demo.py             # macOS / Linux
```

Что произойдёт: скрипт нарисует 3 фейковых клипа, напишет монтажный лист
`demo/montage.example.json` и соберёт `demo/gotovyi-rolik.mp4` (1080×1920, ~19 с).
Открой его двойным щелчком — если проигрывается и видны титры, всё готово.

> Первый запуск — 1–2 минуты (идут расчёты). Если что-то ругается — скопируй ошибку сюда, я разберу.

---

## Шаг 5. Собери свой ролик

1. В `video-montazh/sborka/` создай папку `work` и положи туда свои клипы и музыку:
   `work/klip1.mp4`, `work/klip2.mp4`, `work/klip3.mp4`, `work/music.mp3`.
2. В VS Code создай файл `work/montage.json` — скопируй образец из
   `demo/montage.example.json` (файл `montage.example.json` в папке `demo`) и поправь:
   - пути к файлам: `"file": "klip1.mp4"` и т.д. (путь считается от папки, где лежит `montage.json`, т.е. от `work/`; можно писать и абсолютные);
   - `shots` — какие куски брать (секунды от начала клипа), скорость, зум, переходы;
   - `texts` — титры (что, когда, где, размер);
   - `music.file` — `work/music.mp3`.
   Подробно каждое поле — в [`sborka/README.md`](sborka/README.md#что-значат-поля).
3. Запусти сборку:

```powershell
.venv\Scripts\python sborka.py work\montage.json -o work\rolik.mp4     # Windows
.venv/bin/python sborka.py work/montage.json -o work/rolik.mp4          # macOS / Linux
```

Готовый файл — `work/rolik.mp4`. Открой, посмотри, не понравилось — поправь JSON и запусти
ещё раз (одна минута).

**Важно про пути:** `montage.json` лежит в `work/` — пути в нём пиши от этой папки
(`"file": "klip1.mp4"`), либо абсолютные (`"C:/Users/Ты/rolik/klip1.mp4"`).
А `-o workolik.mp4` в команде запуска — уже от папки `sborka`, откуда ты запускаешь скрипт.

---

## Шаг 6. Как получить сам монтажный лист (JSON)

Здесь и пригодится VS Code + ИИ-помощник:

- **Бесплатно:** в VS Code открой чат Copilot (значок чата справа; нужен бесплатный аккаунт GitHub).
  Скопируй промпт из [`prompt-rezhisser.md`](prompt-rezhisser.md) в чат и опиши клипы.
  Добавь в конце: «Выдай результат **только JSON** по схеме из `montage.example.json`
  (поля: size, fps, look, clips, shots, texts, music), пути к файлам — `klip1.mp4`, `klip2.mp4`, `klip3.mp4`.
  Вставь ответ в `work/montage.json` — и на шаг 5.
- **Или без ИИ:** открой `montage.example.json` и поправь руками — полей немного.
- **Платно (если захочешь):** Claude Code / Codex прямо в терминале VS Code — им можно сказать
  «опиши мои клипы из папки work и собери по моему промпту montage.json» — они сделают это сами.
- Ещё вариант — я в песочнице: пришли клипы, я соберу и лист, и MP4. См. [`START-ZDES.md`](START-ZDES.md).

---

## Шаг 7. Если что-то не работает

| Симптом | Что делать |
|---|---|
| `python` не найден (Windows) | `py -3 -m venv .venv`, дальше `.venv\Scripts\python …`; или переустанови Python с галочкой «Add to PATH» |
| `Нет imageio-ffmpeg` | выполни `.venv\Scripts\pip install imageio-ffmpeg` из папки `sborka` |
| `Кадр N: файл не найден` | проверь путь в `clips[].file` — он считается от папки, где лежит `montage.json` (или пиши абсолютный) |
| Титры «квадратики» / не видно кириллицу | установлен ли Arial (Windows/macOS есть по умолчанию); на Linux поставь `fonts-dejavu-core` |
| Ролик получился короче/длиннее плана | сумма `end-start` всех `shots` (с учётом `speed`) ≈ длительность; тексты дальше конца ролика не покажутся |
| ffmpeg ругается на переход | переход работает между кадрами длиннее `dur`+0.2 с; для коротких — `"type": "cut"` |
| Скрипт долго думает | 20-секундный ролик — 1–2 минуты; это нормально (пересчёт в полном разрешении) |

Скопируй сообщение об ошибке в чат — помогу разобраться.

---

## Итог: что где делать

| Что | Где | Сколько |
|---|---|---|
| Собрать ролик из клипов, ничего не устанавливая | **песочница** (я) — [`START-ZDES.md`](START-ZDES.md) | 10–15 минут на первый ролик |
| Разобраться и правки вносить самому | **VS Code** + `sborka` на своём ПК — этот файл | установка 10 минут, сборка 1–2 минуты |
| Просто «чтобы было красиво» без кода | CapCut (или бесплатный Concat) + наш промпт | 10–15 минут |
