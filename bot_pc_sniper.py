import ccxt
import pandas as pd
import numpy as np
import requests
import time
from datetime import datetime
from sklearn.linear_model import LogisticRegression

TOKEN = '8248531446:AAEYKosgdy0wZJK54l956w68yPsUZ5DDMFE'
CHAT_ID = '7799049168'

TIMEFRAME = "5m"
MAX_COINS = 50
MAX_OPERACIONES = 10

operaciones = []

def telegram(msg):
    try:
        url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
        requests.get(url, params={"chat_id": CHAT_ID, "text": msg})
    except:
        pass

exchange = ccxt.binance({"enableRateLimit": True})

print("Cargando mercado...")
markets = exchange.load_markets()

COINS = []
for s in markets:
    if "/USDT" in s and markets[s]["active"]:
        COINS.append(s)

COINS = COINS[:MAX_COINS]

print("Monedas cargadas:", len(COINS))

modelo = LogisticRegression(max_iter=1000)
X = np.random.rand(300,3)
y = np.random.randint(0,2,300)
modelo.fit(X,y)

def rsi(df, n=14):
    delta = df["close"].diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.rolling(n).mean()
    avg_loss = loss.rolling(n).mean()
    rs = avg_gain / avg_loss
    return 100 - (100/(1+rs))

def adx_fake(df, n=14):
    return (df["high"] - df["low"]).rolling(n).mean()

def analizar(symbol):
    try:
        ohlcv = exchange.fetch_ohlcv(symbol, TIMEFRAME, limit=120)
        df = pd.DataFrame(
            ohlcv,
            columns=["time","open","high","low","close","volume"]
        )
        df["rsi"] = rsi(df)
        df["adx"] = adx_fake(df)
        df.dropna(inplace=True)

        if len(df) < 50:
            return None

        r = df["rsi"].iloc[-1]
        a = df["adx"].iloc[-1]
        v = df["volume"].iloc[-1]
        p = df["close"].iloc[-1]

        prob = modelo.predict_proba([[r,a,v]])[0][1]
        score = int(prob * 100)

        return {
            "symbol": symbol,
            "score": score,
            "price": p
        }
    except:
        return None

print("🚀 BOT MULTI SNIPER ENCENDIDO")
telegram("🚀 BOT MULTI SNIPER PRENDIDO")

while True:

    print("\nEscaneando mercado", datetime.now())

    # ===== CONTROLAR OPERACIONES ABIERTAS =====
    for op in operaciones[:]:
        try:
            ticker = exchange.fetch_ticker(op["symbol"])
            precio = ticker["last"]

            ganancia = (precio - op["entrada"]) / op["entrada"] * 100
            print(op["symbol"], "Resultado:", round(ganancia,2), "%")

            if ganancia >= 1 and op["be"] == False:
                op["sl"] = op["entrada"]
                op["be"] = True
                telegram(f"🔒 BREAK EVEN {op['symbol']}")

            if precio >= op["tp"]:
                telegram(f"✅ GANANCIA {op['symbol']} {ganancia:.2f}%")
                operaciones.remove(op)

            elif precio <= op["sl"]:
                telegram(f"❌ PERDIDA {op['symbol']} {ganancia:.2f}%")
                operaciones.remove(op)

        except:
            pass

    # ===== BUSCAR NUEVAS SEÑALES =====
    if len(operaciones) < MAX_OPERACIONES:

        señales = []

        for coin in COINS:
            data = analizar(coin)
            if data and data["score"] > 90:
                señales.append(data)

        señales = sorted(señales, key=lambda x: x["score"], reverse=True)

        for s in señales:

            if len(operaciones) >= MAX_OPERACIONES:
                break

            ya = False
            for op in operaciones:
                if op["symbol"] == s["symbol"]:
                    ya = True

            if ya:
                continue

            entry = s["price"]

            nueva = {
                "symbol": s["symbol"],
                "entrada": entry,
                "tp": entry * 1.02,
                "sl": entry * 0.98,
                "be": False
            }

            operaciones.append(nueva)

            msg = f"""
🚨 NUEVA OPERACION

Par: {s['symbol']}
Entrada: {entry:.4f}
TP: {nueva['tp']:.4f}
SL: {nueva['sl']:.4f}
Score IA: {s['score']}

Hora: {datetime.now()}
"""
            print(msg)
            telegram(msg)

    time.sleep(20)