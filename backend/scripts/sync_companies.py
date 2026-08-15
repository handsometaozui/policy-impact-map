"""sync_companies.py — akshare 同步全量 A 股公司入本地 SQLite。

用法：python scripts/sync_companies.py
频率：每周手动或定时跑一次即可（行业分类基本不变）。
"""
from __future__ import annotations

import asyncio
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def make_full_code(code: str) -> str:
    """6 位代码 → 带交易所后缀。60/68/9 开头沪市；4/8/92 开头北交所；其余深市。"""
    if code.startswith(("60", "68", "9")) and not code.startswith("92"):
        return code + ".SH"
    if code.startswith(("4", "8", "92")):
        return code + ".BJ"
    return code + ".SZ"


CLIST_URL = "https://push2.eastmoney.com/api/qt/clist/get"
FS_ALL_A = "m:0 t:6,m:0 t:80,m:1 t:2,m:1 t:23,m:0 t:81 s:2048"


def fetch_spot() -> list[dict]:
    """直连东财 push2 主站拉全 A 股。

    akshare 的 stock_zh_a_spot_em 走 82.push2 等分站在本机网络被断连；
    主站同一 clist 接口可用。字段 f12=代码 f14=名称 f20=总市值（元）。
    """
    import time

    import requests

    out: list[dict] = []
    pn = 1
    total: int | None = None
    while True:
        last_err: Exception | str | None = None
        data = None
        for attempt in range(4):
            try:
                r = requests.get(
                    CLIST_URL,
                    params={"pn": pn, "pz": 200, "po": 1, "np": 1, "fltt": 2, "invt": 2,
                            "fid": "f20", "fs": FS_ALL_A, "fields": "f12,f14,f20"},
                    headers={"User-Agent": "Mozilla/5.0"}, timeout=20,
                )
                r.raise_for_status()
                data = r.json().get("data")
                # 偶发返回空 diff（限流），未到 total 前视为失败重试
                if data and data.get("diff"):
                    break
                last_err = "empty diff"
            except requests.RequestException as e:  # 东财主站偶发 RemoteDisconnected
                last_err = e
            wait = 5 * (attempt + 1)
            print(f"[sync] 第 {pn} 页获取失败（尝试 {attempt + 1}/4），{wait}s 后重试: {last_err}")
            time.sleep(wait)
        else:
            raise RuntimeError(f"第 {pn} 页连续失败: {last_err}")
        out.extend(data["diff"])
        total = data["total"]
        # 服务端可能把 pz 压到 100，按已取条数判断结束而非 pn*pz
        if len(out) >= total:
            break
        pn += 1
    seen: set[str] = set()
    uniq = [r for r in out if r.get("f12") and not (r["f12"] in seen or seen.add(r["f12"]))]
    print(f"[sync] 实际拉取 {len(uniq)}/{total}（去重前 {len(out)}）")
    return uniq


def fetch_rows() -> list[dict]:
    import akshare as ak

    print("[sync] 拉取 A 股实时列表（代码/名称/总市值）…")
    spot = fetch_spot()
    print(f"[sync] 共 {len(spot)} 只")

    print("[sync] 拉取东方财富行业板块列表…")
    import time

    boards = None
    for attempt in range(3):
        try:
            boards = ak.stock_board_industry_name_em()
            break
        except Exception as e:
            wait = 30 * (attempt + 1)
            print(f"[sync] 板块列表获取失败（尝试 {attempt + 1}/3），{wait}s 后重试: {e}")
            time.sleep(wait)
    if boards is None:
        raise RuntimeError("行业板块列表连续失败，稍后重试")
    code2ind: dict[str, str] = {}
    names = list(boards["板块名称"])
    for i, ind_name in enumerate(names, 1):
        try:
            cons = ak.stock_board_industry_cons_em(symbol=ind_name)
        except Exception as e:
            print(f"[sync] 行业 {ind_name} 成分获取失败，跳过: {e}")
            continue
        for c in cons["代码"]:
            code2ind[str(c)] = ind_name
        print(f"[sync] ({i}/{len(names)}) {ind_name}: {len(cons)} 家")

    now = datetime.now().isoformat()
    rows: list[dict] = []
    for r in spot:
        code = str(r.get("f12") or "")
        name = str(r.get("f14") or "")
        if not code or not name:
            continue
        cap = r.get("f20")
        try:
            cap_yi = round(float(cap) / 1e8, 2)
        except (TypeError, ValueError):  # 停牌等返回 "-"
            cap_yi = 0.0
        rows.append({
            "code": make_full_code(code),
            "name": name,
            "sw_l1": code2ind.get(code, ""),
            "sw_l2": "",
            "market_cap": cap_yi,
            "main_business": "",
            "updated_at": now,
        })
    return rows


async def main() -> None:
    from app.infra.db import init_db, upsert_companies

    await init_db()
    rows = fetch_rows()
    n = await upsert_companies(rows)
    with_ind = sum(1 for r in rows if r["sw_l1"])
    print(f"[sync] 完成：入库 {n} 家，其中 {with_ind} 家有行业分类")


if __name__ == "__main__":
    asyncio.run(main())
