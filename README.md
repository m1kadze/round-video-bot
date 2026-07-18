<div align="center">

# 🎬 Round Video Bot

[![Python](https://img.shields.io/badge/python-3.10%2B-blue?style=flat&logo=python&logoColor=white)](https://www.python.org/)
[![aiogram](https://img.shields.io/badge/aiogram-3.30.0-2CA5E0?style=flat&logo=telegram)](https://aiogram.dev/)
[![SQLite](https://img.shields.io/badge/SQLite-aiosqlite-003B57?style=flat&logo=sqlite&logoColor=white)](https://github.com/omnilib/aiosqlite)
[![FFmpeg](https://img.shields.io/badge/FFmpeg-video%20processing-007808?style=flat&logo=ffmpeg&logoColor=white)](https://ffmpeg.org/)

Telegram-бот, который превращает обычные видео в круглые видео-сообщения. После первого результата можно добавить отдельную концовку — бот подготовит оба ролика и склеит их в один кружок.

</div>

---

## Возможности

- создание кружков из видео, видеофайлов и уже готовых video notes;
- центральный crop без растяжения, размер 480×480, кодеки H.264/AAC;
- автоматическое деление роликов длиннее 60 секунд на последовательные кружки;
- добавление второго ролика в качестве концовки;
- inline-кнопки, отмена действий и возврат в меню;
- русский и английский интерфейс с автоматическим определением языка на `/start`;
- локализация через `aiogram[i18n]` и GNU gettext;
- SQLite для предпочтений пользователя и временных заданий;
- автоматическая очистка исходников после истечения TTL;
- запуск через Docker Compose или локально.

---

## Быстрый старт

**Требуется:** Python 3.10–3.14 и FFmpeg для локального запуска. Для Docker FFmpeg уже включён в образ.

```bash
git clone https://github.com/your-username/round-video-bot.git
cd round-video-bot
cp .env.example .env
```

Укажите токен от [@BotFather](https://t.me/BotFather) в `.env`:

```dotenv
BOT_TOKEN=123456789:replace_me
```

```bash
# Docker (рекомендуется)
docker compose up --build -d
docker compose logs -f bot

# или локально
python -m venv .venv
pip install -e ".[dev]"
python main.py
```

Для Windows PowerShell перед локальным запуском активируйте окружение:

```powershell
.venv\Scripts\Activate.ps1
Copy-Item .env.example .env
```

---

## Настройка

| Переменная | Обязательна | По умолчанию | Описание |
| --- | --- | --- | --- |
| `BOT_TOKEN` | ✅ | — | токен бота от @BotFather |
| `DATABASE_PATH` | — | `data/bot.sqlite3` | путь к SQLite-базе |
| `WORKDIR` | — | `data/work` | каталог временных видео |
| `MAX_INPUT_MB` | — | `20` | максимальный размер исходного видео для облачного Bot API |
| `VIDEO_NOTE_SIZE` | — | `480` | сторона кружка в пикселях |
| `JOB_TTL_MINUTES` | — | `60` | время, за которое можно добавить концовку |
| `LOG_LEVEL` | — | `INFO` | уровень логирования |

Облачный Telegram Bot API позволяет боту скачивать файлы до 20 МБ. Для обработки более крупных исходников нужен [локальный Bot API server](https://core.telegram.org/bots/api#using-a-local-bot-api-server), который снимает это ограничение.

---

## Использование

1. Откройте бота и отправьте `/start`.
2. Нажмите **🎬 Создать кружок** или сразу отправьте видео.
3. Получите готовый кружок.
4. Нажмите **➕ Добавить концовку**, если нужно склеить его со вторым видео.

Бот принимает обычные видео, video notes и документы с MIME-типом `video/*`. Ограничение на размер настраивается через `MAX_INPUT_MB`.

### Команды

| Команда | Действие |
| --- | --- |
| `/start` | открыть главное меню и определить язык |
| `/help` | показать краткую справку |
| `/language` | выбрать русский или английский |

---

## Структура проекта

```text
src/round_video_bot/
├── main.py                 # Инициализация зависимостей и запуск polling
├── config.py               # Настройки из .env
├── database.py             # Репозиторий SQLite на aiosqlite
├── i18n.py                 # Middleware для gettext и языка пользователя
├── keyboards.py            # Inline-клавиатуры
├── states.py               # FSM-состояния сценария видео
├── locales/                # Переводы ru/en (.po и .mo)
├── routers/
│   ├── menu.py             # /start, меню, язык и отмена
│   └── video.py            # Получение, обработка и склейка видео
└── services/
    ├── ffmpeg.py           # FFmpeg/FFprobe
    └── files.py            # Очистка временных файлов
```

---

## Локализация

Переводы находятся в `src/round_video_bot/locales`. После изменения `.po`-файлов пересоберите бинарные каталоги:

```bash
pybabel compile --directory src/round_video_bot/locales --domain messages
```

---

## Проверка

```bash
ruff check .
pytest
```

---

## Стек

| Пакет | Назначение |
| --- | --- |
| [aiogram](https://aiogram.dev/) | Telegram Bot API и FSM |
| [aiogram i18n](https://docs.aiogram.dev/en/latest/utils/i18n.html) | gettext-локализация |
| [aiosqlite](https://github.com/omnilib/aiosqlite) | асинхронная работа с SQLite |
| [Pydantic Settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/) | загрузка конфигурации из `.env` |
| [FFmpeg](https://ffmpeg.org/) | нормализация и склейка видео |

Для горизонтального масштабирования замените `MemoryStorage` на Redis, а временные файлы перенесите в общее S3-совместимое хранилище. Роутеры, сервисы и репозитории уже разделены, поэтому бизнес-логику менять не потребуется.
