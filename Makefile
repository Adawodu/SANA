.PHONY: dev api ui install migrate

install:
	python3 -m venv .venv
	.venv/bin/pip install -e ".[dev]"
	cd ui && npm install

api:
	.venv/bin/uvicorn sana.api.app:app --reload --host 0.0.0.0 --port 8000

ui:
	cd ui && npm run dev

dev:
	@echo "Run in two terminals:"
	@echo "  make api    # starts backend on :8000"
	@echo "  make ui     # starts frontend on :5173"

migrate:
	.venv/bin/alembic revision --autogenerate -m "$(msg)"
	.venv/bin/alembic upgrade head

test:
	.venv/bin/pytest tests/ -v
