<p>
  <picture>
    <source media="(max-width: 700px) and (prefers-color-scheme: dark)" srcset="./docs/cover-mobile-dark.svg">
    <source media="(max-width: 700px)" srcset="./docs/cover-mobile-light.svg">
    <source media="(prefers-color-scheme: dark)" srcset="./docs/cover-dark.svg">
    <img width="100%" src="./docs/cover-light.svg" alt="Round Video Bot — Кружки из видео для Telegram">
  </picture>
</p>

**Round Video Bot** превращает видео из галереи в кружки Telegram. Бот обрезает кадр по центру без растяжения. Если забыли что-то сказать, пришлите второй ролик — бот добавит его в конец записи.

## Как это работает

1. Откройте чат и отправьте `/start`. Выберите **Создать кружок** или сразу отправьте ролик из галереи, файл с видео или готовый кружок.
2. Получите результат. Длинную запись бот разделит на части до минуты и отправит их по порядку.
3. Нажмите **Добавить концовку** под последним кружком и пришлите второе видео. Бот заново отправит всю запись с концовкой.

> К выступлению на 50 секунд добавили 20 секунд с ответом на вопрос. Бот пришлёт два кружка длиной **60 и 10 секунд**. Если остаток короче трёх секунд, бот его пропустит.

При первом запуске бот выбирает язык по настройкам Telegram. Команда `/language` переключает интерфейс между русским и английским, а `/help` открывает справку.

## Запуск

```bash
git clone https://github.com/m1kadze/round-video-bot.git
cd round-video-bot
cp .env.example .env
```

В файле `.env` укажите токен от [@BotFather](https://t.me/BotFather) в переменной `BOT_TOKEN`. Остальные значения из [образца](.env.example) можно оставить без изменений.

### Docker Compose

Образ уже содержит Python, FFmpeg и FFprobe.

```bash
docker compose up -d --build
docker compose logs -f bot
```

[Compose](docker-compose.yml) хранит базу и рабочие файлы в томе `bot-data`. Для контейнера он задаёт пути `/app/data/bot.sqlite3` и `/app/data/work` независимо от значений в `.env`.

### Локально

Установите Python 3.11–3.14 и [FFmpeg](https://ffmpeg.org/download.html) с поддержкой `libx264`. Убедитесь, что команды `ffmpeg` и `ffprobe` доступны в терминале.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
python main.py
```

В Windows PowerShell замените команду `source` на `.\.venv\Scripts\Activate.ps1`.

## Настройки

| Переменная | По умолчанию | Назначение |
| --- | --- | --- |
| `BOT_TOKEN` | Обязательна | Токен Telegram-бота |
| `MAX_INPUT_MB` | `20` | Лимит размера каждого входного файла в МБ. Максимум 20 МБ |
| `VIDEO_NOTE_SIZE` | `480` | Сторона квадратного кадра в пикселях |
| `JOB_TTL_MINUTES` | `60` | Сколько минут доступно добавление концовки |
| `DATABASE_PATH` | `data/bot.sqlite3` | База SQLite с языками пользователей и заданиями |
| `WORKDIR` | `data/work` | Каталог временных видео |
| `LOG_LEVEL` | `INFO` | Уровень логирования |

Бот удаляет оригинал после обработки и временно сохраняет подготовленный ролик для склейки. После успешного добавления концовки он удаляет и эту копию. Раз в 10 минут бот проверяет, у каких заданий истёк срок хранения, и очищает их файлы.

## Разработка

[Обработчики aiogram](src/round_video_bot/routers) отвечают за меню и приём файлов. [Видеосервис](src/round_video_bot/services/ffmpeg.py) готовит MP4 с H.264 и AAC при 30 кадрах/с. К видео без звука он добавляет дорожку с тишиной, чтобы склейка работала и с озвученными роликами. [Слой хранения](src/round_video_bot/database.py) работает с SQLite через aiosqlite.

Для проверки кода установите зависимости разработки в активное окружение.

```bash
python -m pip install -e ".[dev]"
ruff format --check .
ruff check .
```

После изменения [переводов](src/round_video_bot/locales) соберите каталоги gettext.

```bash
pybabel compile --directory src/round_video_bot/locales --domain messages
```

[Лицензия MIT](LICENSE)
