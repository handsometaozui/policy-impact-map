import json
import os
from datetime import datetime
from pathlib import Path

import aiosqlite

DB_PATH = Path(os.getenv("DB_PATH", "data/policygraph.db"))


async def _ensure_column(db, table: str, col: str, decl: str) -> None:
    async with db.execute(f"PRAGMA table_info({table})") as cur:
        cols = [r[1] for r in await cur.fetchall()]
    if col not in cols:
        await db.execute(f"ALTER TABLE {table} ADD COLUMN {col} {decl}")


async def init_db() -> None:
    DB_PATH.parent.mkdir(exist_ok=True)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS analysis_cache (
                policy_id   TEXT PRIMARY KEY,
                elements_json TEXT NOT NULL,
                graph_json    TEXT NOT NULL,
                report        TEXT NOT NULL,
                created_at    TEXT NOT NULL
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS scraped_policies (
                id           TEXT PRIMARY KEY,
                title        TEXT NOT NULL,
                issuer       TEXT,
                publish_date TEXT,
                url          TEXT UNIQUE,
                full_text    TEXT,
                scraped_at   TEXT NOT NULL
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS companies (
                code          TEXT PRIMARY KEY,
                name          TEXT NOT NULL,
                sw_l1         TEXT DEFAULT '',
                sw_l2         TEXT DEFAULT '',
                market_cap    REAL DEFAULT 0,
                main_business TEXT DEFAULT '',
                updated_at    TEXT
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS analysis_tasks (
                task_id    TEXT PRIMARY KEY,
                text       TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        await _ensure_column(db, "analysis_cache", "chain_json", "TEXT DEFAULT ''")
        await _ensure_column(db, "analysis_cache", "candidates_json", "TEXT DEFAULT ''")
        await _ensure_column(db, "analysis_cache", "domain_tag", "TEXT DEFAULT ''")
        await _ensure_column(db, "scraped_policies", "source", "TEXT DEFAULT 'gov_cn'")
        await _ensure_column(db, "scraped_policies", "domain_tag", "TEXT DEFAULT ''")
        await db.commit()


# ── analysis_cache ────────────────────────────────────────────────────────────

async def get_cached(policy_id: str) -> dict | None:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            """SELECT elements_json, graph_json, report, chain_json, candidates_json, domain_tag
               FROM analysis_cache WHERE policy_id = ?""",
            (policy_id,),
        ) as cursor:
            row = await cursor.fetchone()
            if row:
                return {
                    "elements":   json.loads(row[0]),
                    "graph":      json.loads(row[1]),
                    "report":     row[2],
                    "chain":      json.loads(row[3]) if row[3] else None,
                    "candidates": json.loads(row[4]) if row[4] else None,
                    "domain_tag": row[5] or "",
                }
    return None


async def set_cached(
    policy_id: str, elements_json: str, graph_json: str, report: str,
    chain_json: str = "", candidates_json: str = "", domain_tag: str = "",
) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """INSERT OR REPLACE INTO analysis_cache
               (policy_id, elements_json, graph_json, report,
                chain_json, candidates_json, domain_tag, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (policy_id, elements_json, graph_json, report,
             chain_json, candidates_json, domain_tag, datetime.now().isoformat()),
        )
        await db.commit()


# ── scraped_policies ──────────────────────────────────────────────────────────

async def save_scraped_policy(
    policy_id: str, title: str, issuer: str, publish_date: str,
    url: str, full_text: str, source: str = "gov_cn",
) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """INSERT OR IGNORE INTO scraped_policies
               (id, title, issuer, publish_date, url, full_text, source, scraped_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (policy_id, title, issuer, publish_date, url, full_text, source,
             datetime.now().isoformat()),
        )
        await db.commit()


async def latest_scraped_at() -> str | None:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT MAX(scraped_at) FROM scraped_policies") as cur:
            row = await cur.fetchone()
            return row[0] if row else None


async def get_scraped_full_text(policy_id: str) -> str | None:
    """Return full_text for a scraped policy, or None if not found."""
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT full_text FROM scraped_policies WHERE id = ?",
            (policy_id,),
        ) as cursor:
            row = await cursor.fetchone()
            if row and row[0]:
                return row[0]
    return None


async def list_scraped_policies(
    q: str = "", source: str = "", domain_tag: str = "",
    date_from: str = "", date_to: str = "",
    page: int = 1, page_size: int = 20,
) -> dict:
    """带筛选/搜索/分页的政策列表。返回 {"items": [...], "total": n}。"""
    where: list[str] = ["1=1"]
    params: list = []
    if q:
        where.append("s.title LIKE ?")
        params.append(f"%{q}%")
    if source:
        where.append("s.source = ?")
        params.append(source)
    if domain_tag:
        where.append("s.domain_tag = ?")
        params.append(domain_tag)
    if date_from:
        where.append("s.publish_date >= ?")
        params.append(date_from)
    if date_to:
        where.append("s.publish_date <= ?")
        params.append(date_to)
    cond = " AND ".join(where)

    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            f"SELECT COUNT(*) FROM scraped_policies s WHERE {cond}", params
        ) as cur:
            total = (await cur.fetchone())[0]

        offset = (max(page, 1) - 1) * page_size
        async with db.execute(
            f"""
            SELECT s.id, s.title, s.issuer, s.publish_date, s.url, s.source, s.domain_tag,
                   CASE WHEN a.policy_id IS NOT NULL THEN 'analyzed' ELSE 'pending' END
            FROM scraped_policies s
            LEFT JOIN analysis_cache a ON s.id = a.policy_id
            WHERE {cond}
            ORDER BY s.publish_date DESC, s.scraped_at DESC
            LIMIT ? OFFSET ?
            """,
            [*params, page_size, offset],
        ) as cur:
            items = [
                {"id": r[0], "title": r[1], "issuer": r[2] or "", "date": r[3] or "",
                 "url": r[4] or "", "source": r[5] or "", "domain_tag": r[6] or "",
                 "status": r[7]}
                for r in await cur.fetchall()
            ]
    return {"items": items, "total": total}


async def update_policy_domain_tag(policy_id: str, domain_tag: str) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE scraped_policies SET domain_tag = ? WHERE id = ?",
            (domain_tag, policy_id),
        )
        await db.commit()


# ── companies ─────────────────────────────────────────────────────────────────

async def upsert_companies(rows: list[dict]) -> int:
    """批量插入/更新公司；sw_l1/sw_l2/main_business 为空时保留旧值。返回处理行数。"""
    if not rows:
        return 0
    async with aiosqlite.connect(DB_PATH) as db:
        await db.executemany(
            """INSERT INTO companies
               (code, name, sw_l1, sw_l2, market_cap, main_business, updated_at)
               VALUES (:code, :name, :sw_l1, :sw_l2, :market_cap, :main_business, :updated_at)
               ON CONFLICT(code) DO UPDATE SET
                 name       = excluded.name,
                 sw_l1      = CASE WHEN excluded.sw_l1 != ''
                                   THEN excluded.sw_l1 ELSE companies.sw_l1 END,
                 sw_l2      = CASE WHEN excluded.sw_l2 != ''
                                   THEN excluded.sw_l2 ELSE companies.sw_l2 END,
                 market_cap = excluded.market_cap,
                 main_business = CASE WHEN excluded.main_business != ''
                                      THEN excluded.main_business
                                      ELSE companies.main_business END,
                 updated_at = excluded.updated_at""",
            rows,
        )
        await db.commit()
    return len(rows)


async def search_companies(
    sw_hints: list[str] | None = None,
    keywords: list[str] | None = None,
    limit: int = 8,
    exclude: list[str] | None = None,
) -> list[dict]:
    """候选公司检索：关键词（更具体）优先，行业提示兜底补满，市值降序。"""
    sw_hints = sw_hints or []
    keywords = keywords or []
    excluded = set(exclude or [])
    results: dict[str, dict] = {}

    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row

        async def _collect(where: str, params: list) -> None:
            if len(results) >= limit:
                return
            sql = (
                "SELECT code, name, sw_l1, sw_l2, market_cap, main_business "
                f"FROM companies WHERE {where} ORDER BY market_cap DESC LIMIT ?"
            )
            async with db.execute(sql, [*params, limit * 2]) as cur:
                for row in await cur.fetchall():
                    if row["code"] in excluded or row["code"] in results:
                        continue
                    results[row["code"]] = dict(row)
                    if len(results) >= limit:
                        break

        # 1) 关键词优先：公司简称里的短词（如「锂」）比行业板块更能锁定标的
        for kw in keywords:
            kw = kw.strip()
            if kw:
                await _collect(
                    "name LIKE ? OR main_business LIKE ? OR sw_l2 LIKE ?",
                    [f"%{kw}%", f"%{kw}%", f"%{kw}%"],
                )

        # 2) 行业提示兜底：「一级-二级」拆词，匹配 sw_l1/sw_l2
        for hint in sw_hints:
            for part in hint.replace("—", "-").split("-"):
                part = part.strip()
                if part:
                    await _collect("sw_l1 LIKE ? OR sw_l2 LIKE ?",
                                   [f"%{part}%", f"%{part}%"])

    return list(results.values())[:limit]


async def list_industries() -> list[str]:
    """公司库行业词表，注入 chain prompt 约束 sw_hint 口径。"""
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT DISTINCT sw_l1 FROM companies WHERE sw_l1 != '' ORDER BY sw_l1"
        ) as cur:
            return [r[0] for r in await cur.fetchall()]


async def find_companies_by_name(q: str, limit: int = 10) -> list[dict]:
    """前端自动补全：按名称/代码模糊搜索。"""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            """SELECT code, name, sw_l1, sw_l2, market_cap FROM companies
               WHERE name LIKE ? OR code LIKE ?
               ORDER BY market_cap DESC LIMIT ?""",
            (f"%{q}%", f"%{q}%", limit),
        ) as cur:
            return [dict(r) for r in await cur.fetchall()]


# ── analysis_tasks ────────────────────────────────────────────────────────────

async def create_task(task_id: str, text: str) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR REPLACE INTO analysis_tasks (task_id, text, created_at) VALUES (?, ?, ?)",
            (task_id, text, datetime.now().isoformat()),
        )
        await db.commit()


async def get_task_text(task_id: str) -> str | None:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT text FROM analysis_tasks WHERE task_id = ?", (task_id,)
        ) as cur:
            row = await cur.fetchone()
            return row[0] if row else None


async def delete_task(task_id: str) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM analysis_tasks WHERE task_id = ?", (task_id,))
        await db.commit()


async def get_stats() -> dict:
    async with aiosqlite.connect(DB_PATH) as db:
        async def _count(sql: str) -> int:
            async with db.execute(sql) as cur:
                return (await cur.fetchone())[0]

        return {
            "companies": await _count("SELECT COUNT(*) FROM companies"),
            "policies":  await _count("SELECT COUNT(*) FROM scraped_policies"),
            "analyzed":  await _count("SELECT COUNT(*) FROM analysis_cache"),
        }
