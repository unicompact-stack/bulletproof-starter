# Конкуренты и аналоги: Open Source и сервисы (дополнение к аудиту)

**Дата:** 2026-12-15
**Вопрос владельца:** «Поищи, какие есть конкуренты подобного сервиса, open source решения, аналоги — может, подобное уже есть и делать ничего не надо».
**Метод:** GitHub API (поиск репозиториев + метаданные: звёзды, лицензия, дата создания, последний push — всё на 15.12.2026) + веб-поиск + чтение README крупнейших проектов. Звёзды и лицензии — снимок на сегодня; проекты 2026 года молодые, цифры меняются быстро.
**Связь:** дополняет [`2026-12-15-audit-ii-rezhisser-videomontazha.md`](2026-12-15-audit-ii-rezhisser-videomontazha.md) (там — рынок коммерческих сервисов и план проверки).

---

## Короткий ответ

**Да, «уже есть» — и намного больше, чем казалось в первом аудите. За 2026 год open source по теме взорвался: десятки проектов, у крупных — от 10 до 100 тысяч звёзд. Свой видеоредактор с ИИ делать точно не надо.**

Но есть три «но», которые важнее списка:

1. **Почти всё крупное — либо «длинное видео → клипы» (клоны OpusClip), либо «видео как код» для программистов и агентов** (Claude Code, Codex, MCP). Чтобы этим пользоваться, нужен агент/CLI/Python — для «мамы с телефоном» и «новогоднего ролика из трёх клипов» это не путь.
2. **Твоя задача («разные телефонные клипы → короткий ролик под настроение/событие с музыкой») в open source почти не закрыта как продукт.** Есть 5–10 маленьких проектов «бит-синхронного монтажа» (10–100 звёзд, CLI/скиллы), но ни один не сделан для обычного человека и не по-русски.
3. **«Монтажный лист» (сценарий + таймкоды + музыка + хук + добавки) как продукт — никто не упаковывает.** Его роль выполняют «скиллы для агентов» — по сути те же промпты, что мы собрали в [`prompt-rezhisser.md`](../prompt-rezhisser.md), только их уже десятки и они бесплатные.

**Вывод:** «делать своё» имеет смысл только в узкой щели — русский язык, телефонные клипы обычного человека, события/семья/праздники, простой веб-интерфейс. Если это не про тебя — бери готовое (раздел «Что делать» в конце).

---

## 1. Open Source: карта по категориям

Все цифры — из GitHub API на 15.12.2026. «Живой» = последний push за последние ~7 дней.

### A. Агентные видеоредакторы и «видео как код» — самая горячая категория

| Проект | ★ | Лицензия | Язык | Создан | Что делает |
|---|---:|---|---|---|---|
| **heygen-com/hyperframes** | 106 474 | Apache-2.0 | TS | 03.2026 | «Open-source AI видео-редактор» от HeyGen: HTML/CSS → детерминированный MP4; Studio в браузере; скиллы для Claude Code/Codex/Cursor; «опиши видео / вставь своё сырьё / переделай чужое» |
| **OpenMontageInc/OpenMontage** | 88 561 | AGPL-3.0 | Python | 03.2026 | Агентная видеопродукция: промпт → исследование, сценарий, ассеты, монтаж, композиция; старт с референс-видео; «beat cuts», вертикальный рефрейм, стилизованные субтитры, звук |
| **browser-use/video-use** | 32 392 | MIT | Python | 04.2026 | «Сырьё в папку → чат с Claude Code → final.mp4»: вырезает филлеры и паузы, цветокор, субтитры, анимации (HyperFrames/Remotion/Manim), сам себя проверяет. **Работает для любых видео: говорящие головы, монтажи, путешествия, интервью** |
| **jub0t/Concat** | 27 542 | AGPL-3.0 | Rust | 08.2026 | «Open-source альтернатива CapCut с MCP»: авто-субтитры, изоляция голоса, TTS, удаление фона, 4K, кроссплатформенный |
| **nexu-io/openmotion** | 19 973 | Apache-2.0 | TS | 05.2026 | Из референс-видео → редактируемая motion-графика с brand kit; альтернатива CapCut/Claude Motion |
| **kajisho5/ffmpeg-skill** | 16 970 | MIT | Python | 09.2026 | 41 FFmpeg-инструмент + MCP для кодинг-агентов: резать, субтитры, рефрейм, громкость, экспорт под площадки, без облака |
| **palmier-io/palmier-pro** | 14 856 | GPL-3.0 | Swift | 04.2026 | Видеоредактор для macOS, «built for AI» |
| **openfilm/openfilm** | 10 756 | MIT | JS | 10.2026 | «Open source AI video agent»: любого кодинг-агента превращает в видео-агента; живой редактор, где агент и человек правят один фильм; desktop-приложение, README на 20+ языках (включая русский) |
| **FireRedTeam/FireRed-OpenStoryline** | 3 825 | Apache-2.0 | Python | 02.2026 | ИИ-режиссёр: естественный язык → сценарий, поиск медиа, **рекомендация музыки с бит-синхроном**, TTS, шрифты, «Style Skills»; китайский |
| **diffusionstudio/editor** | 3 681 | MPL-2.0 | TS | 07.2026 | «VS Code видеомонтажа, built for agents» |
| **0xsline/OpenChatCut** | 3 639 | AGPL-3.0 | TS | 07.2026 | Локальный «разговорный» ИИ-редактор: многодорожечный таймлайн, Agent Skills, MCP, рендер Remotion |
| **HKUDS/VideoAgent** | 2 236 | MIT | Python | 07.2025 | Научный фреймворк (EMNLP 2026): понимание + редактирование + ремейк видео агентом |
| **Forward-Future/scarlet** | 2 047 | MIT | TS | 11.2026 | ИИ-видеоредактор для macOS/Windows |
| **JimLiu/baocut** | 1 988 | NOASSERTION | TS | 07.2026 | ИИ-агент с редактируемым таймлайном: транскрипт, субтитры, перевод, дубляж, анимация |
| **veedstudio/open-edit** | 1 883 | Apache-2.0 | TS | 07.2026 | Агентный пайплайн: субтитры, motion-графика, слайды, рендер |
| **pireel/pireel** | 1 580 | AGPL-3.0 | TS | 07.2026 | Альтернатива CapCut/ChatCut: субтитры, нарезка, B-roll, **экспорт в Premiere и DaVinci**, MCP |
| **Hao0321/Editkin** | 1 432 | GPL-3.0 | TS | 09.2026 | Локальный редактор с редактируемым таймлайном и структурными ИИ-командами |
| **kurbaitaev/ghost-editor** | 1 385 | MIT | Python | 09.2026 | Claude Code-редактор: сырьё говорящей головы → готовый рилс, 21 стиль |
| **ChatCut-Inc/agent-plugin** | 1 192 | Apache-2.0 | JS | 06.2026 | Плагин + MCP-сервер для агентов (Codex, ChatGPT, Claude Code, Cursor…) |
| **MartinDelophy/ai-video-editor** | 1 061 | MIT | JS | — | Локальный редактор, где человек и агент правят один таймлайн |

Ещё из кураторского списка (★ — по его данным): **herk-edit-kit** (2.5k, 15 скиллов, 406 motion-карточек), **trykimu/videoeditor** (2.2k), **video-db/Director** (1.5k, MIT, фреймворк видео-агентов), **cartcut** (820, MIT), **FableCut** (770, MIT, браузерный редактор с JSON-таймлайном и MCP), **VelornLabs/velorn** (520), **SeeCut** (420), **WeftCut** (300, MIT), **claude-youtube-editor** (360), **Remocn Studio** (210), **vidpipe** (230), **easyedit** (160, MIT, монтаж под бит), **free247editor** (160), **ai-video-editor-cooked** (140), **jianshuo/claude-skills** (130), **mrbuslov/capcut-ai-editor** (120, MCP для CapCut), **metiutek/editorvideo-ai** (48, MIT — настоящий NLE + 83 MCP-инструмента, локальный ffmpeg, экспорт FCPXML/OTIO/EDL).

**Что это значит:** «ИИ, который сам монтирует видео» — уже не идея, а десятки бесплатных реализаций. Но все они ждут агента (Claude Code/Codex) или разработчика.

### B. Альтернативы OpusClip: длинное видео → короткие клипы (категория забита)

| Проект | ★ | Лицензия | Что делает |
|---|---:|---|---|
| **mutonby/openshorts** | 10 598 | MIT | Self-hosted клон OpusClip: моменты через Gemini/Ollama, лицо в кадре, субтитры, дубляж; есть MCP-сервер и облако от $12/мес |
| **Anil-matcha/AI-Youtube-Shorts-Generator** | 6 810 | MIT | Альтернатива Opus Clip/Klap/SubMagic: LLM ищет хайлайты, Whispers, автокроп 9:16 |
| **FujiwaraChoki/supoclip** | 4 545 | некоммерческая | OpusClip-альтернатива (Docker, AssemblyAI + LLM) |
| **modelscope/FunClip** | 6 400* | MIT | Транскрипция (FunASR), субтитры, LLM-клипание, локальный Gradio UI |
| **jipraks/yt-short-clipper** | 1 000* | MIT | Windows-приложение: нарезка + трекинг лица + пословные субтитры |
| **SamurAIGPT/Clip-Anything** | 310* | MIT | Клип из любого момента по промпту |
| **mutonby/shortcast** | 390* | Apache-2.0 | macOS-приложение, 100% на устройстве (Gemma + WhisperKit) |
| **fralapo/clippyme** | 86 | MIT | Self-hosted OpusClip-альтернатива (FastAPI + ffmpeg + YOLO) |
| + ещё ~15 | 100–440* | разные | clips-studio, autoclip, opensource-clipping, ViralMint, chopify, cutawan, vibeclip… |

### C. Строительные блоки (то, из чего собирают всё остальное)

- **WyattBlue/auto-editor** — 6 450 ★, Unlicense — «скучные места долой»: автоматически режет тишину/неподвижность.
- **OpenTimelineIO (OTIO)** — стандарт обмена таймлайнами (Pixar → ASWF): JSON, который читает и пишет LLM; конвертируется в FCPXML/EDL/AAF для Resolve/Premiere/Final Cut.
- **Субтитры:** SubtitleEdit (14.8k*), tmoroney/auto-subs (4.4k*, встраивается в Resolve/Premiere/After Effects), ffsubsync (7.9k*), whishper (3k*).
- **Речь:** Whisper / faster-whisper, **GigaAM v4** (Сбер, MIT, русский, локально).
- **FFmpeg**, **Remotion**, **MoviePy** — «руки» любого из проектов выше.

### D. Ближайшее к твоей задаче: «сырьё + музыка → смонтированный ролик»

Это самая маленькая и самая близкая к затее категория. Отсюда видно, что поляна уже засеяна — но только «для своих» (CLI, Python, скиллы для агентов):

| Проект | ★ | Лицензия | Что делает |
|---|---:|---|---|
| **Merserk/BeatSync-Engine** | 97 | GPL-3.0 | Портативный ИИ-редактор: сам делает бит-синхронные AMV/GMV/клипы под музыку |
| **mfahsold/montage-ai** | 76 | своя | Локальный ИИ-редактор: правка по транскрипту, бит-синхронные склейки, экспорт OTIO/EDL для Premiere/Resolve, шортсы |
| **ZiadAbdelkarim/beat-synced-edit** | 15 | MIT | Песня + сырьё → готовый бит-синхронный монтаж: librosa (BPM, энергия), PySceneDetect, раскладка «энергичные клипы на пики», рендер ffmpeg; Claude Code-скилл («порежь под припев, белая вспышка на дропах, сделай 9:16») |
| **TheMarco/claude-music-video** | 15 | MIT | Claude Code-плагин: клип под песню целиком — бит-сетка, футаж (свой или archive.org), GPU-композитор, оверлеи |
| **Dazzog/PMVeaver** | 8 | — | Динамичные монтажи из папки клипов/фото: BPM, поддержка бита |
| **mysticalg/Montage-Studio**, **vmatrixdev/frame-beat**, **A1mL3ssNoob/kadian**, **ecliptic-ai/skills**, **LAPTOPDDD/videomontage**, **michalasobczak/cutandtrack** | 0–1 | разные | То же самое, только что появившиеся: бит-синхрон, фото+видео+музыка, локально |
| **330312/beat-sync-video-editor** | — | — | Codex-скилл: папка фото и видео + трек → выверенный бит-синхронный монтаж с «картой битов» на утверждение |
| **petergyang/video-short** | 260 | MIT | Сырая запись → отполированный короткий ролик (B-roll, motion-графика, субтитры, музыка) через ИИ-агента |
| **aimusicvideogen-com/music-video-cli** | 0 | MIT | BPM/тональность, список кадров по тактам, Spotify Canvas; CLI + MCP |

**Итог по категории D:** технически всё, что ты описал, собирается из готовых кусков. Но каждый проект — это Python/CLI/скилл для агента; «загрузил три видео с телефона в браузере — получил новогодний ролик» — такого нет.

### E. Генерация проектов для CapCut / Resolve — практический слой «выдать не совет, а готовый проект»

| Инструмент | ★ | Лицензия | Что умеет / где ломается |
|---|---:|---|---|
| **GuanYixuan/pyJianYingDraft** | 5 291 | Apache-2.0 | Создаёт черновики CapCut/JianYing кодом: треки, сегменты, переходы, текст, ключевые кадры, шаблоны. **Ограничения:** CapCut 8.4+ отвергает «чужие» черновики («нестандартный путь»), 10.x — ломает; JianYing 6+ шифрует |
| **GuanYixuan/pyCapCut** | 812 | — | Версия для международного CapCut |
| **VectCutAPI / CapCutAPI, capcut-cli** | — | — | HTTP/MCP-обёртки поверх того же формата (в основном на них стоят MCP-серверы для CapCut) |
| **OTIO / FCPXML / EDL** | — | — | Метод «сделать таймлайн файлом» для Resolve/Premiere/Final Cut — надёжнее, чем лезть в черновики CapCut |

**Вывод:** «ИИ выдаёт готовый проект CapCut» — реально и уже сделано, но хрупко из-за версий CapCut. Надёжный путь — либо ffmpeg-рендер, либо OTIO/FCPXML в Resolve/Premiere.

### F. Русскоязычное

| Проект | Что делает |
|---|---|
| **Kkaprizzz/trans-subtitles** | Electron-приложение (Linux/Windows): локальное распознавание русской речи (GigaAM v3, Whisper), пословные субтитры с подсветкой, таймлайн, нарезка подкаста на клипы 9:16 (DeepSeek/Groq), экспорт MP4/ProRes/оверлей |
| **SergeyShk/Speech-to-Text-Russian (stt-ru)** | GigaAM-v3 на CPU (ONNX), TXT/SRT/VTT/ASS/CSV, CLI + REST + Docker |
| **tmoroney/auto-subs** | Встраивает **GigaAM v3/v4** в Resolve/Premiere/After Effects — русский поддерживается и в западных инструментах |
| **andrey-voronin-dev/smart-reel-cutter**, **itbortnik/cliplocal**, **mihailpisarev1970-cmd/auto-cutter-ai** | Мелкие: длинное → рилсы 9:16, Whisper, GigaAM, чистка пауз |

**Русскоязычного «ИИ-режиссёра» или «монтажёра телефонных клипов» не нашлось.** Русский язык — не ров (GigaAM открыт и MIT), но и никто его для этой задачи не упаковывал.

---

## 2. Твои 5 функций: кто их уже закрывает

| Что хотел | Кто закрывает в open source | Готовность |
|---|---|---|
| 1. Понять сырьё (речь, сцены, кадры) | Whisper/GigaAM + PySceneDetect + VLM-подписи | Полностью, бесплатно |
| 2. Сценарий и последовательность | video-use, OpenStoryline, video-short, OpenMontage, HyperFrames; скиллы herk-edit-kit, video-editor-skills | Есть у агентов; «человеческим языком для новичка» — нет |
| 3. Музыка (настроение, темп) | beat-synced-edit, BeatSync-Engine, OpenStoryline (BGM по настроению), music-video-cli | Есть, но CLI/скилл |
| 4. Хук / «продать начало» | Opus-альтернативы (hook titles, виральность), Submagic-клоны | Есть в клипперах |
| 5. «Всё само» (сборка) | video-use (`final.mp4`), OpenMontage, HyperFrames, OpenShorts, Concat; CapCut-черновики | Есть, но это инструменты для агента/программиста |
| **Монтажный лист** (то, что мы собрали промптом) | По сути = agent skills: petergyang/video-short, appariciojunior/video-editor-skills (390★, CC BY-NC), herk-edit-kit, free247editor, ai-video-editor-cooked | Есть, но по-английски и для агента |

---

## 3. Чего в open source НЕТ (где реально пусто)

1. **«Телефонные клипы обычного человека → короткий ролик под событие»** (праздник, семья, дети, Новый год) — простой русский веб-сервис без установки, без Claude Code, без Python. Ближайшие — beat-synced-edit (15★, CLI+скилл) и video-short (260★, агент, английский).
2. **«Монтажный лист» как отдельный продукт для новичка** — нет; есть как побочный вывод агентных скиллов.
3. **Русский интерфейс + русская речь «под ключ»** — только транскрибация (trans-subtitles, stt-ru, auto-subs).
4. **«Что добавить, чтобы было как в кино»** — как общие советы в скиллах (video-editor-skills, CC BY-NC — некоммерческая лицензия), но не как сервис.
5. **Готовый CapCut-проект, собранный ИИ, у обычного пользователя** — технически есть (pyJianYingDraft), но ломается на новых версиях CapCut.

**Важная оговорка:** любой из агентных скиллов закрывает 70% этих пунктов, если у тебя есть Claude Code/Codex и готовность возиться. То есть «делать своё» — это не про функции, а про упаковку: язык, простота, «для человека, а не для разработчика».

---

## 4. Обновлённый вердикт

Первый аудит говорил: «щель узкая, но есть». После просмотра open source: **по функциям щель стала ещё уже — всё реализуемо готовыми бесплатными кусками. По аудитории, языку и простоте — щель осталась.**

Три честных исхода:

1. **Пользоваться готовым.** Если есть Claude Code/Codex → video-use (любое сырьё → final.mp4), beat-synced-edit (клипы + трек → бит-синхрон), OpenMontage/HyperFrames. Если нет → HyperFrames Studio в браузере, Concat, OpenShorts, CapCut. Для «новогоднего ролика из 3 клипов» наш промпт + CapCut, скорее всего, самый быстрый путь.
2. **Сделать маленькое своё** поверх готовых кусков: русский веб-интерфейс для «телефонных клипов → ролик» (GigaAM + librosa + LLM + ffmpeg или CapCut-черновик). Сначала — проверить на 5 знакомых, готовы ли платить/пользоваться (см. шаг 3 в аудите).
3. **Не делать.** Если цель — «для себя раз в месяц», готовые инструменты уже закрывают задачу.

---

## 5. Что сделать за один вечер (проверка)

| Ситуация | Действие | На что смотреть |
|---|---|---|
| Есть Claude Code / Codex | Поставить **video-use** (или beat-synced-edit) и прогнать свои 3 клипа + трек | Сколько минут вышло, сколько правок руками, понравился ли результат |
| Нет агента | **HyperFrames Studio** в браузере (без установки) или Concat / OpenShorts | Даёт ли то же самое, что наш промпт + CapCut |
| Хочется «готовый CapCut-проект» | pyJianYingDraft / CapCut MCP — только если разбираешься, и с оговоркой про версии CapCut | Работает ли на твоей версии CapCut |

**Стоп-условие:** если готовый инструмент даёт то же, что наш промпт + CapCut, за то же время — своё делать не надо. Если готовые требуют программиста и часа возни, а у тебя — «три видео, хочу за 10 минут» — вот эта разница и есть возможный продукт.

---

## 6. Источники (всё проверено 15.12.2026)

**GitHub API (поиск + метаданные):** цифры звёзд/лицензий/дат — прямые ответы `api.github.com/repos/...` и `search/repositories`.

**Крупнейшие проекты:**
- [heygen-com/hyperframes](https://github.com/heygen-com/hyperframes)
- [OpenMontageInc/OpenMontage](https://github.com/OpenMontageInc/OpenMontage)
- [browser-use/video-use](https://github.com/browser-use/video-use)
- [jub0t/Concat](https://github.com/jub0t/Concat)
- [nexu-io/openmotion](https://github.com/nexu-io/openmotion)
- [kajisho5/ffmpeg-skill](https://github.com/kajisho5/ffmpeg-skill)
- [openfilm/openfilm](https://github.com/openfilm/openfilm)
- [FireRedTeam/FireRed-OpenStoryline](https://github.com/FireRedTeam/FireRed-OpenStoryline)
- [palmier-io/palmier-pro](https://github.com/palmier-io/palmier-pro)
- [0xsline/OpenChatCut](https://github.com/0xsline/OpenChatCut)
- [HKUDS/VideoAgent](https://github.com/HKUDS/VideoAgent)
- [pireel/pireel](https://github.com/pireel/pireel), [JimLiu/baocut](https://github.com/JimLiu/baocut), [veedstudio/open-edit](https://github.com/veedstudio/open-edit), [kurbaitaev/ghost-editor](https://github.com/kurbaitaev/ghost-editor), [metiutek/editorvideo-ai](https://github.com/metiutek/editorvideo-ai)

**Клоны OpusClip:** [mutonby/openshorts](https://github.com/mutonby/openshorts), [mutonby/openshorts — self-hosted](https://www.openshorts.app/self-hosted-ai-clip-maker), [Anil-matcha/AI-Youtube-Shorts-Generator](https://github.com/Anil-matcha/AI-Youtube-Shorts-Generator), [FujiwaraChoki/supoclip](https://github.com/FujiwaraChoki/supoclip), [fralapo/clippyme](https://github.com/fralapo/clippyme), [cspenn/supoclip (вариант)](https://github.com/cspenn/supoclip)

**Бит-синхрон и монтаж под музыку:** [ZiadAbdelkarim/beat-synced-edit](https://github.com/ZiadAbdelkarim/beat-synced-edit), [Merserk/BeatSync-Engine](https://github.com/Merserk/BeatSync-Engine), [mfahsold/montage-ai](https://github.com/mfahsold/montage-ai), [TheMarco/claude-music-video](https://github.com/TheMarco/claude-music-video), [aimusicvideogen-com/music-video-cli](https://github.com/aimusicvideogen-com/music-video-cli), [330312/beat-sync-video-editor](https://github.com/330312/beat-sync-video-editor), [petergyang/video-short](https://github.com/petergyang/video-short), [blixvip/easyedit (в списке)](https://github.com/kbwzy/awesome-ai-video-for-creators)

**CapCut/Resolve-проекты кодом:** [GuanYixuan/pyJianYingDraft](https://github.com/GuanYixuan/pyJianYingDraft), [GuanYixuan/pyCapCut](https://github.com/GuanYixuan/pyCapCut), [Voyager — CapCut MCP (VectCutAPI, capcut-cli)](https://voyager.so/blog/capcut-mcp), [OpenTimelineIO (обзор для агентов)](https://github.com/ismael-joffroy-chandoutis/open-source-cinema/blob/master/Agent-Driven-Editing-2026.md)

**Русскоязычное:** [Kkaprizzz/trans-subtitles](https://github.com/Kkaprizzz/trans-subtitles), [SergeyShk/Speech-to-Text-Russian](https://github.com/SergeyShk/Speech-to-Text-Russian), [tmoroney/auto-subs](https://github.com/tmoroney/auto-subs)

**Кураторский список (обновляется еженедельно):** [kbwzy/awesome-ai-video-for-creators](https://github.com/kbwzy/awesome-ai-video-for-creators) — по нему сверялись категории «Editing automation», «Clipping and shorts», «Captions».
