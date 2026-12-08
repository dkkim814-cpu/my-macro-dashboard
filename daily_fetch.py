Python
import os
import json
import datetime
import urllib.request
import yfinance as yf

FRED_KEY = os.environ.get("FRED_API_KEY", "")
ECOS_KEY = os.environ.get("ECOS_API_KEY", "")

def fetch_fred_latest(series_id):
    if not FRED_KEY:
        return None
    url = f"https://api.stlouisfed.org/fred/series/observations?series_id={series_id}&api_key={FRED_KEY}&file_type=json&sort_order=desc&limit=13"
    try:
        with urllib.request.urlopen(url, timeout=15) as res:
            data = json.loads(res.read().decode("utf-8"))
            obs = [o for o in data.get("observations", []) if o.get("value") != "."]
            return obs
    except Exception as e:
        print(f"FRED error ({series_id}): {e}")
        return None

def fetch_ecos_latest(stat_code, cycle, start_date, end_date, item_code1):
    if not ECOS_KEY:
        return None
    url = f"https://ecos.bok.or.kr/api/StatisticSearch/{ECOS_KEY}/json/kr/1/20/{stat_code}/{cycle}/{start_date}/{end_date}/{item_code1}"
    try:
        with urllib.request.urlopen(url, timeout=15) as res:
            data = json.loads(res.read().decode("utf-8"))
            rows = data.get("StatisticSearch", {}).get("row", [])
            return rows
    except Exception as e:
        print(f"ECOS error ({stat_code}): {e}")
        return None

def fetch_market_prices():
    tickers = ["QQQM", "QQEW", "VOO", "RSP", "SCHD", "XLV", "XLE", "XLF", "OWL", "BX", "GS", "JPM"]
    result = {}
    for t in tickers:
        try:
            hist = yf.Ticker(t).history(period="6mo")
            if not hist.empty:
                latest = float(hist["Close"].iloc[-1])
                month_ago = float(hist["Close"].iloc[-22]) if len(hist) >= 22 else float(hist["Close"].iloc[0])
                three_mo = float(hist["Close"].iloc[0])
                result[t] = {
                    "price": round(latest, 2),
                    "change_1m_pct": round((latest / month_ago - 1) * 100, 2),
                    "change_6m_pct": round((latest / three_mo - 1) * 100, 2)
                }
        except Exception as e:
            print(f"Ticker error ({t}): {e}")
    return result

def main():
    today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9)))
    ym_end = today.strftime("%Y%m")
    ym_start = (today - datetime.timedelta(days=400)).strftime("%Y%m")
    ymd_end = today.strftime("%Y%m%d")
    ymd_start = (today - datetime.timedelta(days=30)).strftime("%Y%m%d")

    output = {
        "updated_at_kst": today.strftime("%Y-%m-%d %H:%M:%S KST"),
        "fred": {
            "US_M2": fetch_fred_latest("M2SL"),
            "HY_SPREAD": fetch_fred_latest("BAMLH0A0HYM2"),
            "OECD_CLI_KOR": fetch_fred_latest("KORLOLITOAASTSAM"),
            "OECD_CLI_USA": fetch_fred_latest("USALOLITOAASTSAM"),
        },
        "ecos": {
            "KR_M2": fetch_ecos_latest("101Y003", "M", ym_start, ym_end, "BBHS00"),
            "NEWS_SENTIMENT": fetch_ecos_latest("521Y001", "D", ymd_start, ymd_end, "A001"),
            "USD_KRW": fetch_ecos_latest("731Y001", "D", ymd_start, ymd_end, "0000001"),
        },
        "markets": fetch_market_prices()
    }

    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    print("Successfully updated data.json")

if __name__ == "__main__":
    main()
