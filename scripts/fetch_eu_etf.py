#!/usr/bin/env python3
"""
抓取 SPDR MSCI Europe 系列 ETF 資料
來源：Yahoo Finance（德國 XETRA 上市代碼）
"""

import json
import time
import requests
from datetime import datetime, timezone

# 10 支歐洲 SPDR ETF — 使用 Yahoo Finance 的 XETRA 代碼（.DE 後綴）
EU_ETFS = [
    {"sym": "STU",  "yahoo": "SPYU.DE", "name": "SPDR MSCI Europe Utilities",          "sector": "公用事業"},
    {"sym": "STS",  "yahoo": "SPXS.DE", "name": "SPDR MSCI Europe Cons Staples",        "sector": "必需消費"},
    {"sym": "STZ",  "yahoo": "SPXF.DE", "name": "SPDR MSCI Europe Financials",          "sector": "金融"},
    {"sym": "STP",  "yahoo": "SPXM.DE", "name": "SPDR MSCI Europe Materials",           "sector": "原物料"},
    {"sym": "STK",  "yahoo": "SPYK.DE", "name": "SPDR MSCI Europe Technology",          "sector": "科技"},
    {"sym": "STW",  "yahoo": "SPXH.DE", "name": "SPDR MSCI Europe Health Care",         "sector": "醫療保健"},
    {"sym": "STN",  "yahoo": "SPXE.DE", "name": "SPDR MSCI Europe Energy",              "sector": "能源"},
    {"sym": "STR",  "yahoo": "SPXR.DE", "name": "SPDR MSCI Europe Real Estate",         "sector": "房地產"},
    {"sym": "STQ",  "yahoo": "SPXD.DE", "name": "SPDR MSCI Europe Cons Discretionary",  "sector": "非必需消費"},
    {"sym": "STT",  "yahoo": "SPXI.DE", "name": "SPDR MSCI Europe Industrials",         "sector": "工業"},
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "*/*",
    "Referer": "https://finance.yahoo.com",
    "Origin":  "https://finance.yahoo.com",
}

def fetch_yahoo(ticker: str) -> dict:
    url = f"https://query2.finance.yahoo.com/v8/finance/chart/{ticker}?interval=1d&range=1mo"
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        print(f"  {ticker} → HTTP {resp.status_code}")
        if resp.status_code != 200:
            return {}
        j = resp.json()
        r = j.get("chart", {}).get("result", [None])[0]
        if not r:
            return {}
        meta   = r.get("meta", {})
        closes = r.get("indicators", {}).get("quote", [{}])[0].get("close", [])
        price  = meta.get("regularMarketPrice")
        prev   = meta.get("chartPreviousClose") or meta.get("previousClose")
        if not price or not prev:
            return {}
        change     = round(price - prev, 2)
        change_pct = round(change / prev * 100, 2)
        history    = [round(v, 2) for v in closes if v is not None]
        return {
            "price":     round(price, 2),
            "change":    change,
            "changePct": change_pct,
            "history":   history,
        }
    except Exception as e:
        print(f"  Error: {e}")
        return {}


def fetch_all():
    results = []
    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    for etf in EU_ETFS:
        sym    = etf["sym"]
        ticker = etf["yahoo"]
        print(f"\nFetching {sym} ({ticker})...")

        data = fetch_yahoo(ticker)
        entry = {
            "sym":    sym,
            "name":   etf["name"],
            "sector": etf["sector"],
            "yahoo":  ticker,
        }
        if data:
            entry.update(data)
            entry["source"] = "yahoo-xetra"
            print(f"  ✓ {sym}: {data['price']} EUR ({data['changePct']}%)")
        else:
            entry["error"] = "no data"
            print(f"  ✗ {sym}: no data")

        results.append(entry)
        time.sleep(0.5)

    output = {"updatedAt": now_utc, "data": results}
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    success = sum(1 for r in results if r.get("price", 0) > 0)
    print(f"\n✅ data.json 更新完成，{success}/{len(results)} 支有資料，時間：{now_utc}")


if __name__ == "__main__":
    fetch_all()
