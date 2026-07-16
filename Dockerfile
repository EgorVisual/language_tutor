FROM python:3.12-bookworm AS base
RUN apt update && apt install -y libpq-dev gcc ffmpeg
RUN pip install -U pip poetry==2.1.4
RUN poetry config virtualenvs.create false
WORKDIR /app
COPY poetry.lock pyproject.toml ./

FROM base AS dev
RUN poetry install
COPY . .
ENTRYPOINT ["sh", "/app/startup.sh"]