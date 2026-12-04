#!/usr/bin/env python3
"""
PROJECT BLACKBOX (ARGUS Investigation OS) — 知識庫向量化與 Neo4j 向量索引建立腳本

功能說明：
1. 讀取 `.env` 連線本機 Neo4j 與 Google Gemini Embedding API (`gemini-embedding-001`)。
2. 動態呼叫 Embedding API 偵測真實向量維度，避免寫死維度導致 Neo4j 索引錯誤。
3. 解析 `data/knowledge_base/fatf_regulations.md` 寫入 `:RegulationChunk` 節點，
   並建立 GraphRAG 專用向量索引 `fatf_regulation_index`。
4. 讀取 `data/knowledge_base/case_documents.json`（並合併 FATF 法規條文）寫入
   `:TraditionalChunk` 節點，並建立傳統 RAG 對照組向量索引 `traditional_rag_chunks_index`。
5. 等待兩座索引狀態轉為 `ONLINE` 後，自動以測試語句執行相似度檢索驗證。
"""

from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from google import genai
from neo4j import GraphDatabase

# 專案路徑常數
PROJECT_ROOT = Path(__file__).resolve().parent.parent
KB_DIR = PROJECT_ROOT / "data" / "knowledge_base"
FATF_MD_PATH = KB_DIR / "fatf_regulations.md"
CASE_DOCS_PATH = KB_DIR / "case_documents.json"

# 向量索引契約名稱（對應 docs/DATA_CONTRACT.md）
FATF_INDEX_NAME = "fatf_regulation_index"
TRADITIONAL_INDEX_NAME = "traditional_rag_chunks_index"
TEST_QUERY = "shell company in offshore secrecy haven"


def load_config() -> dict[str, str]:
    """載入 .env 環境變數並驗證必要連線資訊。"""
    load_dotenv(PROJECT_ROOT / ".env")
    config = {
        "neo4j_uri": os.getenv("NEO4J_URI", "neo4j://127.0.0.1:7687"),
        "neo4j_user": os.getenv("NEO4J_USER", "neo4j"),
        "neo4j_password": os.getenv("NEO4J_PASSWORD", ""),
        "neo4j_database": os.getenv("NEO4J_DATABASE", "neo4j"),
        "gemini_api_key": os.getenv("GEMINI_API_KEY", ""),
        "embedding_model": os.getenv("GEMINI_EMBEDDING_MODEL", "gemini-embedding-001"),
    }
    if not config["neo4j_password"]:
        raise RuntimeError("環境變數 NEO4J_PASSWORD 未設定，請檢查 .env 檔案。")
    if not config["gemini_api_key"]:
        raise RuntimeError("環境變數 GEMINI_API_KEY 未設定，請檢查 .env 檔案。")
    return config


def parse_fatf_regulations(md_path: Path) -> list[dict[str, str]]:
    """
    以 Markdown 二級標題 (`## `) 為單位切塊解析 FATF 反洗錢紅旗法規文件。
    每筆切片回傳 `id`, `code`, `title`, `text`。
    """
    raw_text = md_path.read_text(encoding="utf-8")
    # 以 "## " 切分各條紅旗法規區塊
    sections = re.split(r"(?m)^##\s+", raw_text)
    chunks: list[dict[str, str]] = []

    for section in sections[1:]:
        cleaned = section.strip()
        # 移除區塊末尾分隔線
        cleaned = re.sub(r"\n---\s*$", "", cleaned).strip()
        lines = cleaned.splitlines()
        if not lines:
            continue
        header = lines[0].strip()
        body = "\n".join(lines[1:]).strip()

        # 擷取條文編號（例如 Indicator R-14.1）與標題
        match = re.match(r"^(Indicator\s+R-[\d.]+)\s*[:：]\s*(.+)$", header)
        if match:
            code = match.group(1).strip()
            title = match.group(2).strip()
            id_suffix = re.sub(r"[^A-Za-z0-9]+", "_", code).strip("_").upper()
            chunk_id = f"REG_{id_suffix}"
        else:
            code = f"Indicator-{len(chunks) + 1}"
            title = header
            chunk_id = f"REG_{len(chunks) + 1}"

        full_text = f"{code}: {title}\n\n{body}"
        chunks.append(
            {
                "id": chunk_id,
                "code": code,
                "title": title,
                "text": full_text,
            }
        )

    if not chunks:
        raise ValueError(f"無法從 {md_path} 解析任何法規條文切片，請檢查標題格式。")
    return chunks


def load_case_documents(json_path: Path) -> list[dict[str, str]]:
    """讀取傳統 RAG 對照組純文字案件文件清單。"""
    data = json.loads(json_path.read_text(encoding="utf-8"))
    if not isinstance(data, list) or not data:
        raise ValueError(f"{json_path} 必須為非空 JSON 陣列。")
    return data


def embed_texts(client: genai.Client, model: str, texts: list[str]) -> list[list[float]]:
    """呼叫 google-genai Embedding API 批次取得浮點數向量。"""
    embeddings: list[list[float]] = []
    # 逐批呼叫（每批最多 16 筆）以確保穩定性與配額控管
    batch_size = 16
    for start in range(0, len(texts), batch_size):
        batch = texts[start : start + batch_size]
        resp = client.models.embed_content(model=model, contents=batch)
        for item in resp.embeddings:
            embeddings.append([float(v) for v in item.values])
    return embeddings


def wait_for_indexes_online(session, index_names: list[str], timeout_sec: int = 60) -> None:
    """輪詢 Neo4j 向量索引狀態，直到指定索引全部變為 ONLINE。"""
    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        rows = session.run(
            """
            SHOW VECTOR INDEXES
            YIELD name, state, populationPercent
            WHERE name IN $names
            RETURN name, state, populationPercent
            """,
            names=index_names,
        ).data()

        status_map = {r["name"]: (r["state"], r["populationPercent"]) for r in rows}
        all_online = all(
            name in status_map and status_map[name][0] == "ONLINE"
            for name in index_names
        )
        if all_online:
            for name in index_names:
                state, pct = status_map[name]
                print(f"  [ONLINE] {name} (populationPercent={pct}%)")
            return
        time.sleep(1.0)

    raise TimeoutError(f"等待 Neo4j 向量索引上線逾時（>{timeout_sec}s）：{index_names}")


def main() -> None:
    print("=" * 78)
    print("  PROJECT BLACKBOX — Knowledge Base Vector Ingestion Pipeline")
    print("=" * 78)

    cfg = load_config()
    genai_client = genai.Client(api_key=cfg["gemini_api_key"])
    embedding_model = cfg["embedding_model"]

    # 1. 解析知識庫文件
    reg_chunks = parse_fatf_regulations(FATF_MD_PATH)
    case_docs = load_case_documents(CASE_DOCS_PATH)
    print(f"[1/5] 已解析 FATF 法規條文：{len(reg_chunks)} 筆；案件對照文件：{len(case_docs)} 筆")

    # 2. 動態偵測 Embedding 真實維度
    probe_text = reg_chunks[0]["text"]
    probe_vec = embed_texts(genai_client, embedding_model, [probe_text])[0]
    dim = len(probe_vec)
    print(f"[2/5] 動態偵測 Embedding 模型 `{embedding_model}` 真實維度：dim = {dim}")

    # 3. 產生 GraphRAG 法規切片與傳統 RAG 對照組切片向量
    reg_texts = [c["text"] for c in reg_chunks]
    reg_vectors = [probe_vec] + (
        embed_texts(genai_client, embedding_model, reg_texts[1:])
        if len(reg_texts) > 1
        else []
    )
    for chunk, vec in zip(reg_chunks, reg_vectors):
        chunk["embedding"] = vec

    # 組合傳統 RAG 對照組語料（案件純文字文件 + FATF 法規條文）
    trad_chunks: list[dict[str, Any]] = []
    for doc in case_docs:
        combined_text = f"{doc['title']}\n\n{doc['content']}"
        trad_chunks.append(
            {
                "id": doc["doc_id"],
                "sourceType": doc["source_type"],
                "title": doc["title"],
                "text": combined_text,
            }
        )

    case_vectors = embed_texts(
        genai_client, embedding_model, [c["text"] for c in trad_chunks]
    )
    for chunk, vec in zip(trad_chunks, case_vectors):
        chunk["embedding"] = vec

    # 合併 FATF 法規條文至傳統 RAG 對照組（重複利用已算好之向量，節省 API 次數）
    for reg in reg_chunks:
        trad_chunks.append(
            {
                "id": f"TRAD_{reg['id']}",
                "sourceType": "fatf_regulation",
                "title": f"{reg['code']}: {reg['title']}",
                "text": reg["text"],
                "embedding": reg["embedding"],
            }
        )

    print(
        f"[3/5] 向量計算完成：RegulationChunk={len(reg_chunks)} 筆，"
        f"TraditionalChunk={len(trad_chunks)} 筆"
    )

    # 4. 寫入 Neo4j 並建立兩座向量索引
    driver = GraphDatabase.driver(
        cfg["neo4j_uri"], auth=(cfg["neo4j_user"], cfg["neo4j_password"])
    )
    driver.verify_connectivity()

    try:
        with driver.session(database=cfg["neo4j_database"]) as session:
            # 建立唯一性約束確保冪等寫入
            session.run(
                "CREATE CONSTRAINT regulation_chunk_id IF NOT EXISTS "
                "FOR (n:RegulationChunk) REQUIRE n.id IS UNIQUE"
            )
            session.run(
                "CREATE CONSTRAINT traditional_chunk_id IF NOT EXISTS "
                "FOR (n:TraditionalChunk) REQUIRE n.id IS UNIQUE"
            )

            # 清理舊版同標籤節點（避免重跑殘留過時切片）
            session.run("MATCH (n:RegulationChunk) DETACH DELETE n")
            session.run("MATCH (n:TraditionalChunk) DETACH DELETE n")

            # 寫入 :RegulationChunk
            session.run(
                """
                UNWIND $rows AS row
                MERGE (n:RegulationChunk {id: row.id})
                SET n.code = row.code,
                    n.title = row.title,
                    n.text = row.text,
                    n.embedding = row.embedding,
                    n.caseTag = "PROJECT_BLACKBOX"
                """,
                rows=reg_chunks,
            )

            # 寫入 :TraditionalChunk
            session.run(
                """
                UNWIND $rows AS row
                MERGE (n:TraditionalChunk {id: row.id})
                SET n.sourceType = row.sourceType,
                    n.title = row.title,
                    n.text = row.text,
                    n.embedding = row.embedding,
                    n.caseTag = "PROJECT_BLACKBOX"
                """,
                rows=trad_chunks,
            )

            # 重建兩座向量索引以確保維度與動態偵測值完全一致
            session.run(f"DROP INDEX {FATF_INDEX_NAME} IF EXISTS")
            session.run(f"DROP INDEX {TRADITIONAL_INDEX_NAME} IF EXISTS")

            session.run(
                f"""
                CREATE VECTOR INDEX {FATF_INDEX_NAME} IF NOT EXISTS
                FOR (n:RegulationChunk) ON (n.embedding)
                OPTIONS {{
                    indexConfig: {{
                        `vector.dimensions`: {dim},
                        `vector.similarity_function`: 'cosine'
                    }}
                }}
                """
            )

            session.run(
                f"""
                CREATE VECTOR INDEX {TRADITIONAL_INDEX_NAME} IF NOT EXISTS
                FOR (n:TraditionalChunk) ON (n.embedding)
                OPTIONS {{
                    indexConfig: {{
                        `vector.dimensions`: {dim},
                        `vector.similarity_function`: 'cosine'
                    }}
                }}
                """
            )

            print("[4/5] 已寫入節點並建立向量索引，等待索引進入 ONLINE 狀態...")
            wait_for_indexes_online(session, [FATF_INDEX_NAME, TRADITIONAL_INDEX_NAME])

            # 5. 自動驗證查詢
            print(f'[5/5] 執行自動驗證查詢："{TEST_QUERY}"')
            query_vec = embed_texts(genai_client, embedding_model, [TEST_QUERY])[0]

            for idx_name in (FATF_INDEX_NAME, TRADITIONAL_INDEX_NAME):
                results = session.run(
                    """
                    CALL db.index.vector.queryNodes($indexName, 3, $vec)
                    YIELD node, score
                    RETURN node.id AS id, node.title AS title, score
                    ORDER BY score DESC
                    """,
                    indexName=idx_name,
                    vec=query_vec,
                ).data()
                print(f"\n  >>> Index: {idx_name} (Top-3 Results)")
                for rank, row in enumerate(results, start=1):
                    print(f"      #{rank} [{row['score']:.4f}] {row['id']} — {row['title']}")

            # 確認最終寫入節點筆數
            counts = session.run(
                """
                MATCH (r:RegulationChunk)
                WITH count(r) AS regCount
                MATCH (t:TraditionalChunk)
                RETURN regCount, count(t) AS tradCount
                """
            ).single()
            print("\n" + "-" * 78)
            print(
                f"驗證完成！dim={dim}, RegulationChunk={counts['regCount']}, "
                f"TraditionalChunk={counts['tradCount']}"
            )
            print("=" * 78)
    finally:
        driver.close()


if __name__ == "__main__":
    main()
