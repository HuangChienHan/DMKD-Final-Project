"""
PROJECT BLACKBOX (ARGUS Investigation OS) — 後端環境設定模組

使用 python-dotenv 載入專案根目錄 `.env`，集中提供 Neo4j 與 Google Gemini 設定。
嚴格遵循 docs/DATA_CONTRACT.md 定義之向量索引名稱與模型規格。
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

# 專案根目錄路徑（backend/app/config.py -> 上溯三層）
PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent.parent
ENV_PATH: Path = PROJECT_ROOT / ".env"

# 載入根目錄 .env 設定檔（不覆蓋已存在的系統環境變數）
load_dotenv(dotenv_path=ENV_PATH, override=False)

# --- 專案關鍵檔案與索引契約常數 ---
RESET_CYPHER_PATH: Path = PROJECT_ROOT / "data" / "cypher" / "02_reset_demo_state.cypher"
FATF_REGULATION_INDEX: str = "fatf_regulation_index"
TRADITIONAL_RAG_INDEX: str = "traditional_rag_chunks_index"
CASE_TAG: str = "PROJECT_BLACKBOX"
EXPECTED_EMBEDDING_DIM: int = 3072

# --- 模組層級環境變數（方便直接匯入使用） ---
NEO4J_URI: str = os.getenv("NEO4J_URI", "neo4j://127.0.0.1:7687")
NEO4J_USER: str = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD: str = os.getenv("NEO4J_PASSWORD", "")
NEO4J_DATABASE: str = os.getenv("NEO4J_DATABASE", "neo4j")

GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
GEMINI_CHAT_MODEL: str = os.getenv("GEMINI_CHAT_MODEL", "gemini-2.5-flash")
GEMINI_EMBEDDING_MODEL: str = os.getenv("GEMINI_EMBEDDING_MODEL", "gemini-embedding-001")


@dataclass(frozen=True)
class Settings:
    """不可變之應用程式設定物件。"""

    neo4j_uri: str = NEO4J_URI
    neo4j_user: str = NEO4J_USER
    neo4j_password: str = NEO4J_PASSWORD
    neo4j_database: str = NEO4J_DATABASE
    gemini_api_key: str = GEMINI_API_KEY
    gemini_chat_model: str = GEMINI_CHAT_MODEL
    gemini_embedding_model: str = GEMINI_EMBEDDING_MODEL
    fatf_regulation_index: str = FATF_REGULATION_INDEX
    traditional_rag_index: str = TRADITIONAL_RAG_INDEX
    case_tag: str = CASE_TAG
    reset_cypher_path: Path = RESET_CYPHER_PATH


settings = Settings()
