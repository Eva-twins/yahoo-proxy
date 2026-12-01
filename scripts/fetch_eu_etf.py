#!/usr/bin/env python3
"""
抓取 SPDR MSCI Europe 系列 ETF 資料
來源：justetf.com（免費，無需帳號）
"""

import json
import time
import requests
from datetime import datetime, timezone

# 10 支歐洲 SPDR ETF（Euronext Paris 上市）
EU_ETFS = [
    {"sym": "STU",  "isin": "IE00B3VVMM84", "name": "SPDR MSCI Europe Utilities",          "sector": "公用事業"},
    {"sym": "STS",  "isin": "IE00B3VTML14", "name": "SPDR MSCI Europe Cons Staples",        "sector": "必需消費"},
    {"sym": "STZ",  "isin": "IE00B3VTML14", "name": "SPDR MSCI Europe Financials",          "sector": "金融"},
    {"sym": "STP",  "isin": "IE00B3S5MF58", "name": "SPDR MSCI Europe Materials",           "sector": "原物料"},
    {"sym": "STK",  "isin": "IE00B3S5ME42", "name": "SPDR MSCI Europe Technology",          "sector": "科技"},
    {"sym": "STW",  "isin": "IE00B3S5MD35", "name": "SPDR MSCI Europe Health Care",         "sector": "醫療保健"},
    {"sym": "STN",  "isin": "IE00B3S5MB11", "name": "SPDR MSCI Europe Energy",              "sector": "能源"},
    {"sym": "STR",  "isin": "IE00B3S5MG65", "name": "SPDR MSCI Europe Real Estate",         "sector": "房地產"},
    {"sym": "STQ",  "isin": "IE00B3S5MH72", "name": "SPDR MSCI Europe Cons Discretionary",  "sector": "非必需消費"},
    {"sym": "STT",  "isin": "IE00B3S5MC28", "name": "SPDR MSCI Europe Industrials",         "sector": "工業"},
]

ISIN_MAP = {
    "IE00B3VVMM84": "STU",
    "IE00B3VTML14": "STS",
    "IE00B5BMR087": "STZ",
    "IE00B3S5MF58": "STP",
    "IE00B3S5ME42": "STK",
    "IE00B3S5MD35": "STW",
    "IE00B3S5MB11": "STN",
    "IE00B3S5MG65": "STR",
    "IE00B3S5MH72": "STQ",
    "IE00B3S5MC28": "STT",
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://www.justetf.com/",
}

# 正確 ISIN 對照表（依 justetf.com）
CORRECT_ISINS = {
    "STU": "IE00B3VVMM84",
    "STS": "IE00B3VTML14",
    "STZ": "IE00B5BMR087",
    "STP": "IE00B3S5MF58",
    "STK": "IE00B3S5ME42",
    "STW": "IE00B3S5MD35",
    "STN": "IE00B3S5MB11",
    "STR": "IE00B3S5MG65",
    "STQ": "IE00B3S5MH72",
    "STT": "IE00B3S5MC28",
}

def fetch_etf_by_isin(isin: str) -> dict:
    """透過 justetf.com API 取得單支 ETF 資料"""
    url = f"https://www.justetf.com/api/etfs/{isin}/performance-chart?currency=EUR&valDate=&id={isin}&locale=en"
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        if resp.status_code == 200:
            data = resp.json()
            # 取最近兩筆計算漲跌
            series = data.get("series", [])
            if len(series) >= 2:
                last  = series[-1]
                prev  = series[-2]
                price = round(last.get("value", 0), 2)
                prev_price = round(prev.get("value", 0), 2)
                change = round(price - prev_price, 2)
                change_pct = round(change / prev_price * 100, 2) if prev_price else 0
                # 取最近 22 個交易日（約 1 個月）的歷史
                history = [round(s.get("value", 0), 2) for s in series[-22:] if s.get("value")]
                return {
                    "price": price,
                    "change": change,
                    "changePct": change_pct,
                    "history": history,
                    "source": "justetf"
                }
    except Exception as e:
        print(f"  Error for {isin}: {e}")
    return {}


def fetch_all():
    results = []
    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    for etf in EU_ETFS:
        sym  = etf["sym"]
        isin = CORRECT_ISINS.get(sym, etf["isin"])
        print(f"Fetching {sym} ({isin})...")
        data = fetch_etf_by_isin(isin)

        entry = {
            "sym":    sym,
            "name":   etf["name"],
            "sector": etf["sector"],
            "isin":   isin,
        }
        if data:
            entry.update(data)
            print(f"  {sym}: {data.get('price')} EUR ({data.get('changePct')}%)")
        else:
            entry["error"] = "no data"
            print(f"  {sym}: no data")

        results.append(entry)
        time.sleep(0.8)  # 避免過快請求

    output = {
        "updatedAt": now_utc,
        "data": results
    }

    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"\n✅ data.json 已更新，共 {len(results)} 支 ETF，時間：{now_utc}")


if __name__ == "__main__":
    fetch_all()
