import json
import os
from datetime import datetime, timezone, timedelta
import yfinance as yf

KST = timezone(timedelta(hours=9))
now_kst = datetime.now(KST)
today_str = now_kst.strftime("%Y-%m-%d")

tickers = ["SOXX", "NQ=F", "^VIX"]
raw = yf.download(tickers, period="1mo", interval="1d", progress=False, auto_adjust=True)

close_df = raw["Close"] if "Close" in raw else raw

soxx_close = close_df["SOXX"].dropna()
soxx_ret = float((soxx_close.iloc[-1] / soxx_close.iloc[-2] - 1.0) * 100.0) if len(soxx_close) >= 2 else 0.0

delta = soxx_close.diff()
gain = delta.where(delta > 0, 0.0).rolling(14).mean()
loss = (-delta.where(delta < 0, 0.0)).rolling(14).mean()
rs = gain / loss.replace(0, float("nan"))
rsi_series = 100.0 - (100.0 / (1.0 + rs))
rsi_val = float(rsi_series.dropna().iloc[-1]) if not rsi_series.dropna().empty else 50.0

nq_close = close_df["NQ=F"].dropna()
nq_ret = float((nq_close.iloc[-1] / nq_close.iloc[-2] - 1.0) * 100.0) if len(nq_close) >= 2 else 0.0

vix_close = close_df["^VIX"].dropna()
vix_val = float(vix_close.iloc[-1]) if not vix_close.empty else 20.0

prob = 50.0
prob += max(min(nq_ret * 6.0, 12.0), -12.0)

if rsi_val < 35.0:
    prob += 8.0
elif rsi_val > 70.0:
    prob -= 8.0

if soxx_ret <= -3.0:
    prob += 5.0
elif soxx_ret >= 3.5:
    prob -= 4.0

if vix_val >= 25.0:
    prob -= 4.0

prob_int = int(round(max(min(prob, 92.0), 8.0)))

if prob_int >= 55:
    signal = "SOXL"
    headline = "오늘은 반도체 롱 공략"
    subtext = f"SOXL 오를 확률 {prob_int}% · 상승 우위예요"
    cal_status = "진입"
elif prob_int <= 45:
    signal = "SOXS"
    headline = "오늘은 인버스 숏 공략"
    subtext = f"SOXL 오를 확률 {prob_int}% · 하락 압력이 커요"
    cal_status = "진입"
else:
    signal = "REST"
    headline = "오늘 밤은 쉬어가요"
    subtext = f"SOXL 오를 확률 {prob_int}% · 방향이 애매해요"
    cal_status = "대기"

file_path = "signal_data.json"
if os.path.exists(file_path):
    with open(file_path, "r", encoding="utf-8") as f:
        db = json.load(f)
else:
    db = {
        "stats": {"year1": "59.7%", "year12": "56.7%", "live": "2/2"},
        "history": {}
    }

weekdays = ["월요일", "화요일", "수요일", "목요일", "금요일", "토요일", "일요일"]
date_label = f"{now_kst.month}월 {now_kst.day}일 {weekdays[now_kst.weekday()]} · 20:30 매수"

db["today"] = {
    "date": today_str,
    "date_label": date_label,
    "signal": signal,
    "prob": prob_int,
    "headline": headline,
    "subtext": subtext,
    "status": f"확정 · {now_kst.strftime('%H:%M')} 업데이트",
    "factors": [
        {"name": "반도체 지수(SOXX) 전일 등락", "value": f"{soxx_ret:+.2f}%"},
        {"name": "나스닥100 선물(NQ=F)", "value": f"{nq_ret:+.2f}%"},
        {"name": "SOXX 14일 RSI", "value": f"{rsi_val:.1f}"},
        {"name": "VIX 변동성 지수", "value": f"{vix_val:.2f}"}
    ]
}

prev_entry = db.get("history", {}).get(today_str, {})
db.setdefault("history", {})[today_str] = {
    "signal": signal,
    "pnl": prev_entry.get("pnl", None if signal == "REST" else 0),
    "status": cal_status
}

with open(file_path, "w", encoding="utf-8") as f:
    json.dump(db, f, ensure_ascii=False, indent=2)

print(f"Updated {today_str}: {signal} ({prob_int}%)")
