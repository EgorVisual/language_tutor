#!/usr/bin/env sh
#set -e
cd app
alembic upgrade head
poetry run python main.py
