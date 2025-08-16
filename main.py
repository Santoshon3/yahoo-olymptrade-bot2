import yfinance as yf
import pandas as pd
from fastapi import FastAPI
import requests
import os

BOT_TOKEN = os.getenv("BOT_TOKEN", "your-telegram-token")
CHAT_ID = os.getenv("CHAT_ID", "your-chat-id")
SYMBOL = "EURUSD=X"

app = FastAPI()

def send_signal(message: str):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {"chat_id": CHAT_ID, "text": message}
    requests.post(url, data=payload)

@app.get("/")
def root():
    return {"status": "Bot is running"}

@app.get("/check")
def check_signal():
    try:
        data = yf.download(SYMBOL, period="5m", interval="1m")
        if data.empty:
            return {"error": "No market data"}
        data['EMA'] = data['Close'].ewm(span=10, adjust=False).mean()
        delta = data['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        RS = gain / loss
        data['RSI'] = 100 - (100 / (1 + RS))

        latest = data.iloc[-1]
        if latest['RSI'] < 30 and latest['Close'] > latest['EMA']:
            msg = f"📈 BUY Signal for {SYMBOL} — Price: {latest['Close']}"
            send_signal(msg)
            return {"signal": msg}
        elif latest['RSI'] > 70 and latest['Close'] < latest['EMA']:
            msg = f"📉 SELL Signal for {SYMBOL} — Price: {latest['Close']}"
            send_signal(msg)
            return {"signal": msg}
        else:
            return {"signal": "No trade signal right now"}
    except Exception as e:
        return {"error": str(e)}
