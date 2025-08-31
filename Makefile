define PRINT_HELP_PYSCRIPT
import re, sys

for line in sys.stdin:
  match = re.match(r'^([a-zA-Z_-]+):.*?## (.*)$$', line)
  if match:
    target, help = match.groups()
    print("%-30s %s" % (target, help))
endef
export PRINT_HELP_PYSCRIPT

ifneq (,$(wildcard ./.env))
    include .env
    export
endif

check-path:
ifndef CODE
	$(error Укажите переменную CODE)
endif

help: ## Список команд
	python3 -c "$$PRINT_HELP_PYSCRIPT" < $(MAKEFILE_LIST)

clean_artifacts: ## Удалить артефакты
	rm -fr logs/
	find . -name '.coverage' -exec rm -fr {} +
	find . -name '__pycache__' -exec rm -fr {} +
	find . -name 'coverage' -exec rm -fr {} +
	find . -name '.mypy_cache' -exec rm -fr {} +
	find . -name '.pytest_cache' -exec rm -fr {} +

remove_venv: ## Удалить виртуальное окружение
	rm -rf `poetry env info -p`

activate_venv: ## Создать / активировать виртуальное окружение
	poetry shell

install_requirements: ## Установить зависимости
	poetry install --without dev

install_requirements_dev: ## Установить зависимости и dev-зависимости
	poetry install

install_pre_commit: ## Установить pre-commit
	poetry run pre-commit install

setup: ## Настроить проект
	make install_requirements

setup_dev: ## Настроить проект для разработки
	make install_requirements_dev && make install_pre_commit

run: ## Запустить проект
	poetry run python run.py

build-dev: ## Собрать проект в режиме разработки
	docker compose --env-file ./infrastructure/environments/.env -f infrastructure/docker_composes/docker-compose.yml build

run-dev: ## Запустить проект в режиме разработки
	docker compose --env-file ./infrastructure/environments/.env -f infrastructure/docker_composes/docker-compose.yml up -d --build

stop-dev: ## Остановить проект в режиме разработки
	docker compose --env-file ./infrastructure/environments/.env -f infrastructure/docker_composes/docker-compose.yml down