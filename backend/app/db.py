"""
PROJECT BLACKBOX (ARGUS Investigation OS) — Neo4j 資料庫連線層

提供執行緒安全之 Neo4j Driver 單例連線管理與輔助查詢函式，
並於 FastAPI 生命週期啟動與關閉時妥善驗證與釋放連線資源。
"""

from __future__ import annotations

import logging
import re
from pathlib import Path
from threading import Lock
from typing import Any

from neo4j import Driver, GraphDatabase

from backend.app.config import settings

logger = logging.getLogger(__name__)


class Neo4jConnectionManager:
    """Neo4j Driver 單例連線管理器。"""

    _driver: Driver | None = None
    _lock: Lock = Lock()

    @classmethod
    def get_driver(cls) -> Driver:
        """取得或延遲初始化 Neo4j Driver 單例。"""
        if cls._driver is None:
            with cls._lock:
                if cls._driver is None:
                    if not settings.neo4j_password:
                        raise RuntimeError(
                            "NEO4J_PASSWORD is not configured. Please check your root .env file."
                        )
                    cls._driver = GraphDatabase.driver(
                        settings.neo4j_uri,
                        auth=(settings.neo4j_user, settings.neo4j_password),
                    )
                    logger.info("Initialized Neo4j driver for %s", settings.neo4j_uri)
        return cls._driver

    @classmethod
    def verify_connectivity(cls) -> bool:
        """驗證本機 Neo4j 資料庫連線狀態。"""
        driver = cls.get_driver()
        driver.verify_connectivity()
        return True

    @classmethod
    def close(cls) -> None:
        """安全關閉 Neo4j Driver 並釋放連線池。"""
        with cls._lock:
            if cls._driver is not None:
                cls._driver.close()
                cls._driver = None
                logger.info("Closed Neo4j driver connection pool.")


def get_driver() -> Driver:
    """取得全域 Neo4j Driver 單例。"""
    return Neo4jConnectionManager.get_driver()


def close_driver() -> None:
    """關閉全域 Neo4j Driver 單例。"""
    Neo4jConnectionManager.close()


def run_read(
    cypher: str,
    params: dict[str, Any] | None = None,
    database: str | None = None,
) -> list[dict[str, Any]]:
    """執行唯讀 Cypher 查詢並回傳字典清單。"""
    driver = get_driver()
    db_name = database or settings.neo4j_database
    with driver.session(database=db_name) as session:
        result = session.run(cypher, params or {})
        return result.data()


def run_write(
    cypher: str,
    params: dict[str, Any] | None = None,
    database: str | None = None,
) -> list[dict[str, Any]]:
    """執行寫入／變更 Cypher 敘述並回傳結果字典清單。"""
    driver = get_driver()
    db_name = database or settings.neo4j_database
    with driver.session(database=db_name) as session:
        result = session.run(cypher, params or {})
        return result.data()


def execute_cypher_file(file_path: Path, database: str | None = None) -> int:
    """
    讀取並逐句執行 `.cypher` 檔案（支援 `//` 單行註解與分號分隔多句）。
    回傳實際執行的敘述筆數。
    """
    if not file_path.exists():
        raise FileNotFoundError(f"Cypher file not found: {file_path}")

    raw_text = file_path.read_text(encoding="utf-8")
    # 移除每一行的 `//` 單行註解
    lines_without_comments = [
        re.sub(r"//.*$", "", line) for line in raw_text.splitlines()
    ]
    cleaned_script = "\n".join(lines_without_comments)

    # 依分號切分獨立 Cypher 敘述並過濾空白句
    statements = [stmt.strip() for stmt in cleaned_script.split(";") if stmt.strip()]

    driver = get_driver()
    db_name = database or settings.neo4j_database
    executed = 0
    with driver.session(database=db_name) as session:
        for stmt in statements:
            session.run(stmt).consume()
            executed += 1

    return executed
