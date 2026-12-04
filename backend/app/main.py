"""
PROJECT BLACKBOX (ARGUS Investigation OS) — FastAPI 後端主進入點

掛載圖譜／本體推論、GraphRAG 代理與 Graph ML 指標路由，
配置 CORS 並於應用程式生命週期中妥善管理 Neo4j Driver 連線。
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.config import settings
from backend.app.db import Neo4jConnectionManager, close_driver
from backend.app.routers import agent, cypher, graph, ml

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """FastAPI 啟動與關閉生命週期管理：驗證並釋放 Neo4j 連線。"""
    try:
        Neo4jConnectionManager.verify_connectivity()
        logger.info("Neo4j connectivity verified successfully.")
    except Exception as exc:
        logger.warning("Neo4j connectivity check failed on startup: %s", exc)
    yield
    close_driver()


app = FastAPI(
    title="PROJECT BLACKBOX (ARGUS Investigation OS) API",
    description=(
        "Neuro-Symbolic AML Investigation Backend combining OWL 2 DL Ontology Reasoning, "
        "Neo4j Knowledge Graph, Graph ML Metrics, and Gemini GraphRAG."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# 設定 CORS 允許前端 Vite 開發伺服器存取
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 掛載核心業務路由
app.include_router(graph.router)
app.include_router(agent.router)
app.include_router(ml.router)
app.include_router(cypher.router)


@app.get("/health", tags=["System"])
def health_check() -> dict[str, Any]:
    """系統健康檢查端點，確認 API 與 Neo4j 連線狀態。"""
    neo4j_ok = False
    try:
        neo4j_ok = Neo4jConnectionManager.verify_connectivity()
    except Exception:
        neo4j_ok = False

    return {
        "status": "ok" if neo4j_ok else "degraded",
        "service": "PROJECT BLACKBOX (ARGUS Investigation OS)",
        "neo4jConnected": neo4j_ok,
        "chatModel": settings.gemini_chat_model,
        "embeddingModel": settings.gemini_embedding_model,
    }
