FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN apt-get update \
    && apt-get install --no-install-recommends -y ffmpeg tini \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md main.py ./
COPY src ./src
RUN pip install --upgrade pip && pip install .

RUN mkdir -p /app/data/work

ENTRYPOINT ["tini", "--"]
CMD ["python", "main.py"]
