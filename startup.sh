# shellcheck disable=SC2164
cd app
alembic upgrade head
poetry run python main.py
