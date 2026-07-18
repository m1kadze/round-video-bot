# Round Video Bot — инструкции для агентов

## Проект

Telegram-бот на Python, который превращает видео в Telegram video notes и умеет добавлять к ним концовку. Основной стек: aiogram, aiosqlite, aiogram i18n и FFmpeg.

## Структура

- `src/round_video_bot/routers/` — обработчики Telegram-событий;
- `src/round_video_bot/services/` — FFmpeg и файловые операции;
- `src/round_video_bot/database.py` — доступ к SQLite;
- `src/round_video_bot/locales/` — gettext-переводы;
- `tests/` — тесты.

## Правила разработки

- Используйте Python 3.10–3.14 и сохраняйте асинхронный стиль.
- Не добавляйте синхронные операции в обработчики сообщений.
- Не храните токены, пользовательские видео или SQLite-базу в Git.
- Все тексты интерфейса добавляйте в оба каталога `locales/*/LC_MESSAGES/messages.po`.
- После изменения `.po` выполните:

  ```bash
  pybabel compile --directory src/round_video_bot/locales --domain messages
  ```

- Временные видео должны находиться только в `WORKDIR`, иметь UUID-имя и удаляться после использования или по TTL.
- Перед склейкой нормализуйте каждый ролик через `FFmpegService`; не дублируйте команды FFmpeg в роутерах.
- Видео длиннее 60 секунд отправляйте через `FFmpegService.split_video_note_parts`, а не одним video note.
- Комментарии пишите только там, где логика неочевидна.

## Проверка перед завершением

```bash
ruff format .
ruff check .
pytest
```

Основная точка входа — `python main.py` из корня репозитория.

FFmpeg и Docker могут отсутствовать на машине разработки. Не подменяйте их моками в production-коде: проверяйте обработку ошибок и оставляйте Dockerfile источником установки FFmpeg.
