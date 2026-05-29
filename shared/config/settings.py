from functools import lru_cache
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Service URLs
    preprocessing_url: str = "http://localhost:8001"
    indexing_url: str = "http://localhost:8002"
    retrieval_url: str = "http://localhost:8003"
    ranking_url: str = "http://localhost:8004"
    query_refinement_url: str = "http://localhost:8005"

    # Data paths
    data_dir: str = "./data"
    datasets_dir: str = "./data/datasets"
    indexes_dir: str = "./data/indexes"

    # Supported datasets
    supported_datasets: list[str] = ["robust04", "trec-news"]

    # Default retrieval params
    default_top_k: int = 10
    default_bm25_k1: float = 1.5
    default_bm25_b: float = 0.75

    # Embedding model
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache
def get_settings() -> Settings:
    return Settings()
