#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PROJECT BLACKBOX (ARGUS Investigation OS) — 環境與外部服務連線驗證腳本
功能說明：
1. 載入專案根目錄之 .env 檔案，檢查所有必填環境變數是否已正確設定（非空白且非預設範本字串）。
2. 連線至本機 Neo4j 資料庫，驗證資料庫連通性、統計各節點標籤數量（如 FinCEN 背景資料 Filing / Entity / Country），並檢查 APOC 外掛版本。
3. 使用 google-genai SDK 初始化客戶端，發送極簡測試請求驗證 GEMINI_API_KEY、對話模型與 Embedding 模型可用性。
4. 輸出結構化診斷報告，若有任何檢查失敗則提供具體排查建議並以非零狀態碼退出。
"""

import os
import sys
from pathlib import Path

# 嘗試載入第三方套件，若尚未安裝則給予明確提示
try:
    from dotenv import load_dotenv
    from neo4j import GraphDatabase
    from neo4j.exceptions import AuthError, ServiceUnavailable
    from google import genai
except ImportError as exc:
    print("[FAIL] 缺少必要的 Python 相依套件：", exc)
    print("排查建議：請先啟動 .venv 虛擬環境，並執行 `pip install -r backend/requirements.txt`。")
    sys.exit(1)


# 專案根目錄與 .env 路徑定位
PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENV_FILE_PATH = PROJECT_ROOT / ".env"

# 必填環境變數與預設佔位值對照表
REQUIRED_ENV_VARS = {
    "NEO4J_URI": None,
    "NEO4J_USER": None,
    "NEO4J_PASSWORD": "your_neo4j_password_here",
    "NEO4J_DATABASE": None,
    "GEMINI_API_KEY": "your_gemini_api_key_here",
    "GEMINI_CHAT_MODEL": None,
    "GEMINI_EMBEDDING_MODEL": None,
}


def print_banner(title: str) -> None:
    """印出區塊標題分隔線"""
    print("\n" + "=" * 72)
    print(f" {title}")
    print("=" * 72)


def check_env_variables() -> tuple[bool, dict[str, str]]:
    """步驟 1：檢查 .env 檔案是否存在及必填變數是否有效"""
    print_banner("Step 1/3: Checking Environment Variables (.env)")

    if not ENV_FILE_PATH.exists():
        print(f"[FAIL] 找不到環境設定檔：{ENV_FILE_PATH}")
        print("排查建議：請執行 `cp .env.example .env`，並在 .env 中填入真實的 Neo4j 密碼與 Gemini API Key。")
        return False, {}

    # 載入 .env（覆寫系統既有同名變數以確保讀取專案設定）
    load_dotenv(dotenv_path=ENV_FILE_PATH, override=True)

    config: dict[str, str] = {}
    missing_or_placeholder: list[str] = []

    for var_name, placeholder in REQUIRED_ENV_VARS.items():
        val = os.getenv(var_name, "").strip()
        if not val:
            missing_or_placeholder.append(f"{var_name} (未設定或為空值)")
        elif placeholder and val == placeholder:
            missing_or_placeholder.append(f"{var_name} (仍為預設範本值 '{placeholder}')")
        else:
            config[var_name] = val

    if missing_or_placeholder:
        print("[FAIL] 以下環境變數尚未完成設定：")
        for item in missing_or_placeholder:
            print(f"  - {item}")
        print("排查建議：請編輯專案根目錄下的 `.env` 檔案，填入正確的連線密碼與 API 金鑰。")
        return False, config

    print(f"[OK] 成功載入 {ENV_FILE_PATH}")
    print(f"  - NEO4J_URI              : {config['NEO4J_URI']}")
    print(f"  - NEO4J_USER             : {config['NEO4J_USER']}")
    print(f"  - NEO4J_DATABASE         : {config['NEO4J_DATABASE']}")
    print(f"  - GEMINI_CHAT_MODEL      : {config['GEMINI_CHAT_MODEL']}")
    print(f"  - GEMINI_EMBEDDING_MODEL : {config['GEMINI_EMBEDDING_MODEL']}")
    masked_key = config["GEMINI_API_KEY"][:6] + "..." + config["GEMINI_API_KEY"][-4:] if len(config["GEMINI_API_KEY"]) > 10 else "***"
    print(f"  - GEMINI_API_KEY         : {masked_key}")
    return True, config


def check_neo4j_connection(config: dict[str, str]) -> bool:
    """步驟 2：檢查 Neo4j 資料庫連通性、節點標籤統計與 APOC 外掛"""
    print_banner("Step 2/3: Verifying Neo4j Connectivity, Node Labels & APOC Plugin")

    uri = config["NEO4J_URI"]
    user = config["NEO4J_USER"]
    password = config["NEO4J_PASSWORD"]
    database = config["NEO4J_DATABASE"]

    driver = None
    try:
        driver = GraphDatabase.driver(uri, auth=(user, password))
        # 2.1 驗證資料庫基礎連通性
        driver.verify_connectivity()
        print(f"[OK] Neo4j 連線成功 ({uri}, database='{database}')")

        with driver.session(database=database) as session:
            # 2.2 統計各節點標籤數量
            label_query = """
            CALL db.labels() YIELD label
            CALL (label) {
                MATCH (n)
                WHERE label IN labels(n)
                RETURN count(n) AS count
            }
            RETURN label, count
            ORDER BY count DESC, label ASC
            """
            try:
                records = list(session.run(label_query))
            except Exception:
                # 相容舊版 Cypher 子查詢語法作為備援
                fallback_query = """
                MATCH (n)
                UNWIND labels(n) AS label
                RETURN label, count(*) AS count
                ORDER BY count DESC, label ASC
                """
                records = list(session.run(fallback_query))

            if not records:
                print("[INFO] 目前資料庫尚無任何節點（0 nodes）。")
                print("       提示：若尚未匯入 FinCEN 背景資料（預期包含 Filing、Entity、Country），可於後續資料建置階段匯入。")
            else:
                print("[OK] 目前資料庫節點標籤統計：")
                found_labels = set()
                for rec in records:
                    lbl = rec["label"]
                    cnt = rec["count"]
                    found_labels.add(lbl)
                    print(f"  - :{lbl:<24} -> {cnt:,} nodes")

                expected_bg = {"Filing", "Entity", "Country"}
                present_bg = expected_bg.intersection(found_labels)
                if present_bg:
                    print(f"  [INFO] 已偵測到 FinCEN 背景標籤：{', '.join(sorted(present_bg))}")

            # 2.3 驗證 APOC 外掛是否正常運作
            try:
                apoc_rec = session.run("RETURN apoc.version() AS version").single()
                apoc_version = apoc_rec["version"] if apoc_rec else "Unknown"
                print(f"[OK] APOC 外掛運作正常 (apoc.version() = {apoc_version})")
            except Exception as apoc_err:
                print(f"[FAIL] 無法執行 `RETURN apoc.version()`：{apoc_err}")
                print("排查建議：")
                print("  1. 請在 Neo4j Desktop 或 Docker 容器中確認已安裝 APOC 外掛（Plugins -> APOC -> Install）。")
                print("  2. 檢查 `neo4j.conf` 是否包含 `dbms.security.procedures.unrestricted=apoc.*` 並重新啟動資料庫。")
                return False

        return True

    except AuthError as auth_err:
        print(f"[FAIL] Neo4j 身分驗證失敗：{auth_err}")
        print("排查建議：請確認 `.env` 中的 `NEO4J_USER` 與 `NEO4J_PASSWORD` 是否與本機 Neo4j 資料庫一致。")
        return False
    except ServiceUnavailable as svc_err:
        print(f"[FAIL] 無法連線至 Neo4j 服務 ({uri})：{svc_err}")
        print("排查建議：請確認 Neo4j Desktop DBMS 或 Docker 容器已啟動，且 Bolt 連接埠（預設 7687）處於監聽狀態。")
        return False
    except Exception as err:
        print(f"[FAIL] Neo4j 檢查發生未預期錯誤：{err}")
        print("排查建議：請確認 `.env` 中的 `NEO4J_DATABASE` 名稱是否存在於您的 Neo4j 實例中（預設通常為 `neo4j`）。")
        return False
    finally:
        if driver is not None:
            driver.close()


def check_gemini_api(config: dict[str, str]) -> bool:
    """步驟 3：驗證 Google Gemini API 金鑰與指定模型可用性"""
    print_banner("Step 3/3: Verifying Google Gemini API & Models (google-genai)")

    api_key = config["GEMINI_API_KEY"]
    chat_model = config["GEMINI_CHAT_MODEL"]
    embedding_model = config["GEMINI_EMBEDDING_MODEL"]

    try:
        # 初始化 google-genai 客戶端
        client = genai.Client(api_key=api_key)

        # 3.1 測試對話生成模型
        response = client.models.generate_content(
            model=chat_model,
            contents="Reply with exact text: ARGUS_ONLINE",
        )
        reply_text = (response.text or "").strip()
        print(f"[OK] Gemini 對話模型 ({chat_model}) 回應成功：'{reply_text}'")

        # 3.2 測試向量嵌入模型
        emb_response = client.models.embed_content(
            model=embedding_model,
            contents="FATF Recommendation 24 beneficial ownership transparency",
        )
        dim = len(emb_response.embeddings[0].values) if emb_response.embeddings else 0
        print(f"[OK] Gemini Embedding 模型 ({embedding_model}) 向量化成功（維度 = {dim}）")

        return True

    except Exception as err:
        print(f"[FAIL] Google Gemini API 驗證失敗：{err}")
        print("排查建議：")
        print("  1. 請確認 `.env` 中的 `GEMINI_API_KEY` 是否正確且未過期（可至 Google AI Studio 檢查）。")
        print(f"  2. 請確認您的網路環境可連線至 Google Generative Language API，且模型名稱 `{chat_model}` / `{embedding_model}` 拼寫正確。")
        return False


def main() -> None:
    """主執行流程"""
    print("=" * 72)
    print(" PROJECT BLACKBOX (ARGUS Investigation OS) — Environment Verifier")
    print("=" * 72)

    env_ok, config = check_env_variables()
    if not env_ok:
        print("\n[SUMMARY] [FAIL] 環境變數檢查未通過，已略過後續連線測試。")
        sys.exit(1)

    neo4j_ok = check_neo4j_connection(config)
    gemini_ok = check_gemini_api(config)

    print_banner("Verification Summary")
    print(f"  1. Environment Variables (.env) : {'[PASS]' if env_ok else '[FAIL]'}")
    print(f"  2. Neo4j + APOC Connectivity    : {'[PASS]' if neo4j_ok else '[FAIL]'}")
    print(f"  3. Google Gemini API & Models   : {'[PASS]' if gemini_ok else '[FAIL]'}")

    if env_ok and neo4j_ok and gemini_ok:
        print("\n[PASS] 所有環境與外部服務連線驗證皆已通過！系統已準備好進入 Phase 1 開發。")
        sys.exit(0)
    else:
        print("\n[FAIL] 部分驗證項目未通過，請依照上方排查建議修正後再次執行 `python scripts/verify_env.py`。")
        sys.exit(1)


if __name__ == "__main__":
    main()
