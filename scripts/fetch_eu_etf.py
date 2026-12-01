#!/usr/bin/env python3
"""
抓取 SPDR MSCI Europe 系列 ETF 資料
來源：justetf.com ETF 詳情頁面
"""

import json
import time
import requests
from datetime import datetime, timezone

EU_ETFS = [
    {"sym": "STU",  "isin": "IE00B3VVMM84", "name": "SPDR MSCI Europe Utilities",          "sector": "公用事業"},
    {"sym": "STS",  "isin": "IE00B3VTML14", "name": "SPDR MSCI Europe Cons Staples",        "sector": "必需消費"},
    {"sym": "STZ",  "isin": "IE00B5BMR087", "name": "SPDR MSCI Europe Financials",          "sector": "金融"},
    {"sym": "STP",  "isin": "IE00B3S5MF58", "name": "SPDR MSCI Europe Materials",           "sector": "原物料"},
    {"sym": "STK",  "isin": "IE00B3S5ME42", "name": "SPDR MSCI Europe Technology",          "sector": "科技"},
    {"sym": "STW",  "isin": "IE00B3S5MD35", "name": "SPDR MSCI Europe Health Care",         "sector": "醫療保健"},
    {"sym": "STN",  "isin": "IE00B3S5MB11", "name": "SPDR MSCI Europe Energy",              "sector": "能源"},
    {"sym": "STR",  "isin": "IE00B3S5MG65", "name": "SPDR MSCI Europe Real Estate",         "sector": "房地產"},
    {"sym": "STQ",  "isin": "IE00B3S5MH72", "name": "SPDR MSCI Europe Cons Discretionary",  "sector": "非必需消費"},
    {"sym": "STT",  "isin": "IE00B3S5MC28", "name": "SPDR MSCI Europe Industrials",         "sector": "工業"},
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://www.justetf.com/en/",
}

def fetch_etf_chart(isin: str) -> dict:
    """透過 justetf.com chart API 取得 ETF 歷史資料"""
    # 嘗試多個 API endpoint
    urls = [
        f"https://www.justetf.com/api/etfs/{isin}/performance-chart?currency=EUR&locale=en",
        f"https://www.justetf.com/servlet/api/etf/chart?isin={isin}&currency=EUR&locale=en",
    ]
    for url in urls:
        try:
            resp = requests.get(url, headers=HEADERS, timeout=15)
            print(f"  {isin} → {url} → HTTP {resp.status_code}")
            if resp.status_code == 200:
                data = resp.json()
                series = data.get("series", [])
                if len(series) >= 2:
                    return series
        except Exception as e:
            print(f"  Error: {e}")
    return []


def fetch_etf_quote(isin: str) -> dict:
    """透過 justetf.com 搜尋 API 取得即時報價"""
    url = f"https://www.justetf.com/api/etfs?isin={isin}&locale=en&currency=EUR"
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        print(f"  quote {isin} → HTTP {resp.status_code}")
        if resp.status_code == 200:
            data = resp.json()
            etfs = data.get("etfs", [])
            if etfs:
                etf = etfs[0]
                return {
                    "price":     etf.get("lastPrice", 0),
                    "change":    etf.get("lastPriceChange", 0),
                    "changePct": etf.get("lastPriceChangePercent", 0),
                }
    except Exception as e:
        print(f"  Error: {e}")
    return {}


def fetch_all():
    results = []
    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    for etf in EU_ETFS:
        sym  = etf["sym"]
        isin = etf["isin"]
        print(f"\nFetching {sym} ({isin})...")

        # 先抓圖表歷史
        series = fetch_etf_chart(isin)
        time.sleep(0.5)
        # 再抓即時報價
        quote = fetch_etf_quote(isin)
        time.sleep(0.5)

        entry = {
            "sym":    sym,
            "name":   etf["name"],
            "sector": etf["sector"],
            "isin":   isin,
        }

        if series and len(series) >= 2:
            last_val  = series[-1].get("value", 0) or 0
            prev_val  = series[-2].get("value", 0) or 0
            history   = [round(s.get("value", 0) or 0, 2) for s in series[-22:]]

            # 優先用即時報價，沒有就用圖表最後一筆
            price     = quote.get("price") or last_val
            change    = quote.get("change") or round(last_val - prev_val, 2)
            change_pct = quote.get("changePct") or (round((last_val - prev_val) / prev_val * 100, 2) if prev_val else 0)

            entry.update({
                "price":     round(float(price), 2),
                "change":    round(float(change), 2),
                "changePct": round(float(change_pct), 2),
                "history":   history,
                "source":    "justetf",
            })
            print(f"  ✓ {sym}: {price} EUR ({change_pct}%)")
        elif quote.get("price"):
            entry.update({
                "price":     round(float(quote["price"]), 2),
                "change":    round(float(quote.get("change", 0)), 2),
                "changePct": round(float(quote.get("changePct", 0)), 2),
                "history":   [],
                "source":    "justetf-quote",
            })
            print(f"  ✓ {sym}: {quote['price']} EUR (quote only)")
        else:
            entry["error"] = "no data"
            print(f"  ✗ {sym}: no data")

        results.append(entry)

    output = {
        "updatedAt": now_utc,
        "data": results
    }

    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    success = sum(1 for r in results if "price" in r and r.get("price", 0) > 0)
    print(f"\n✅ data.json 更新完成，{success}/{len(results)} 支有資料，時間：{now_utc}")


if __name__ == "__main__":
    fetch_all()
