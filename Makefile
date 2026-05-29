.PHONY: help install install-spacy test lint docker-build docker-up docker-down index-datasets run-gateway run-preprocessing run-indexing run-retrieval run-ranking run-query-refinement run-frontend

help:
	@echo "Information Retrieval System 2026 — Available commands:"
	@echo ""
	@echo "  Setup"
	@echo "    make install          Install all Python dependencies"
	@echo "    make install-spacy    Download spaCy English model"
	@echo ""
	@echo "  Development (local, no Docker)"
	@echo "    make run-all          Start all services locally"
	@echo "    make run-gateway      Start API Gateway only (:8000)"
	@echo "    make run-preprocessing  Start Preprocessing only (:8001)"
	@echo "    make run-indexing     Start Indexing only (:8002)"
	@echo "    make run-retrieval    Start Retrieval only (:8003)"
	@echo "    make run-ranking      Start Ranking only (:8004)"
	@echo "    make run-query-refinement  Start Query Refinement only (:8005)"
	@echo "    make run-frontend     Start Streamlit frontend (:8501)"
	@echo ""
	@echo "  Docker"
	@echo "    make docker-build     Build all Docker images"
	@echo "    make docker-up        Start all containers"
	@echo "    make docker-down      Stop all containers"
	@echo ""
	@echo "  Data"
	@echo "    make index-datasets   Download and index Robust04 + TREC-News"
	@echo ""
	@echo "  Quality"
	@echo "    make test             Run all tests"
	@echo "    make lint             Run ruff linter"

install:
	pip install -r requirements.txt

install-spacy:
	python -m spacy download en_core_web_sm
	python -m nltk.downloader punkt stopwords wordnet omw-1.4

test:
	pytest tests/ -v

lint:
	ruff check services/ shared/ tests/ frontend/

docker-build:
	docker-compose build

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

index-datasets:
	python data/download_datasets.py

run-all:
	python run_local.py

run-gateway:
	cd services/gateway && uvicorn main:app --host 0.0.0.0 --port 8000 --reload

run-preprocessing:
	cd services/preprocessing && uvicorn main:app --host 0.0.0.0 --port 8001 --reload

run-indexing:
	cd services/indexing && uvicorn main:app --host 0.0.0.0 --port 8002 --reload

run-retrieval:
	cd services/retrieval && uvicorn main:app --host 0.0.0.0 --port 8003 --reload

run-ranking:
	cd services/ranking && uvicorn main:app --host 0.0.0.0 --port 8004 --reload

run-query-refinement:
	cd services/query_refinement && uvicorn main:app --host 0.0.0.0 --port 8005 --reload

run-frontend:
	cd frontend && streamlit run app.py --server.port 8501
