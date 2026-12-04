"""
PROJECT BLACKBOX (ARGUS Investigation OS) — 傳統純文字向量 RAG 對照組服務

嚴格對照設計原則：
1. 僅使用相同的 `gemini-embedding-001` 產生查詢向量。
2. 僅查詢 Neo4j 純文字向量索引 `traditional_rag_chunks_index`（Top-5 相似度文字片段）。
3. 嚴禁執行任何 Cypher 圖譜多跳遍歷、嚴禁讀取任何圖譜邊或本體類別階層。
4. 將 Top-5 純文字片段直接送交相同的 `gemini-2.5-flash` 生成專業英文回答，
   用於公平量化比較「傳統 RAG vs. GraphRAG」於多跳推理與全域統計任務上之結構性落差。
"""

from __future__ import annotations

from typing import Any

from backend.app.config import settings
from backend.app.db import run_read
from backend.app.schemas import AgentChatResponse, RetrievedRegulationItem
from backend.app.services.graphrag_service import embed_query, get_genai_client


def retrieve_traditional_chunks(
    query_vec: list[float], top_k: int = 5
) -> list[dict[str, Any]]:
    """
    僅於純文字向量索引 `traditional_rag_chunks_index` 執行 Top-K 餘弦相似度檢索。
    絕不執行任何圖譜鄰域展開或本體推論。
    """
    cypher = """
    CALL db.index.vector.queryNodes($indexName, $topK, $vec)
    YIELD node, score
    RETURN node.id AS id,
           coalesce(node.sourceType, 'document') AS sourceType,
           coalesce(node.title, node.id) AS title,
           coalesce(node.text, '') AS text,
           score
    ORDER BY score DESC
    """
    return run_read(
        cypher,
        {
            "indexName": settings.traditional_rag_index,
            "topK": top_k,
            "vec": query_vec,
        },
    )


def query_traditional_rag(query: str, top_k: int = 5) -> AgentChatResponse:
    """
    傳統純向量檢索對照組：Top-5 純文字片段 -> Gemini 2.5 Flash 英文回答。
    """
    query_vec = embed_query(query)
    chunks = retrieve_traditional_chunks(query_vec, top_k=top_k)

    chunk_blocks: list[str] = []
    retrieved_items: list[RetrievedRegulationItem] = []
    cited_chunk_ids: list[str] = []

    for idx, ch in enumerate(chunks, start=1):
        chunk_blocks.append(
            f"[Chunk #{idx}] DocID={ch['id']} | Type={ch['sourceType']} | "
            f"Title={ch['title']} (cosine_score={ch['score']:.4f})\n{ch['text']}"
        )
        cited_chunk_ids.append(str(ch["id"]))
        retrieved_items.append(
            RetrievedRegulationItem(
                id=str(ch["id"]),
                code=str(ch["sourceType"]),
                title=str(ch["title"]),
                score=round(float(ch["score"]), 4),
                excerpt=str(ch.get("text", ""))[:240],
            )
        )

    context_text = "\n\n".join(chunk_blocks) if chunk_blocks else "No chunks retrieved."

    prompt = f"""You are an Anti-Money Laundering (AML) compliance analyst answering an investigator's question using ONLY the top-{top_k} retrieved text document chunks below.

INVESTIGATOR QUESTION:
{query}

RETRIEVED TEXT CHUNKS (PURE VECTOR SIMILARITY TOP-{top_k}):
{context_text}

STRICT INSTRUCTIONS:
1. Respond in professional English.
2. Use ONLY facts explicitly stated inside the retrieved text chunks above.
3. Do NOT assume, extrapolate, or invent entities, links, or totals that are not explicitly present in the retrieved text chunks.
4. If the retrieved text chunks are incomplete or fail to connect entities across separate documents, explicitly state what cannot be determined from the retrieved chunks alone.
"""
    client = get_genai_client()
    resp = client.models.generate_content(
        model=settings.gemini_chat_model,
        contents=prompt,
    )
    answer_text = (resp.text or "").strip()

    return AgentChatResponse(
        answer=answer_text,
        citedNodeIds=[],
        citedRegulationIds=cited_chunk_ids,
        retrievedRegulations=retrieved_items,
        status="RESOLVED",
        cypherExecuted=(
            f"CALL db.index.vector.queryNodes('{settings.traditional_rag_index}', {top_k}, $queryVector) "
            "// Traditional Vector RAG Baseline (No Graph Traversal / No Ontology Reasoning)"
        ),
    )
