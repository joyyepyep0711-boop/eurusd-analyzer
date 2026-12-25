from flask import Flask, jsonify, render_template_string
import os
import requests
import pandas as pd

app = Flask(__name__)

API_KEY = os.getenv("TWELVE_DATA_API_KEY")

HTML = """
<!DOCTYPE html>
<html>
<head>
<title>EUR/USD Analyzer</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
body{background:#101827;color:white;font-family:Arial;text-align:center;padding:25px}
.card{background:#1e293b;padding:25px;border-radius:15px;margin-top:25px}
button{padding:15px 25px;background:#2563eb;color:white;border:0;border-radius:8px}
</style>
</head>
<body>
<h2>EUR/USD LIVE ANALYZER</h2>
<div class="card">
<h1 id="price">--</h1>
<h2 id="signal">BELUM DIANALISIS</h2>
<p id="detail">Tekan tombol untuk mulai</p>
<button onclick="analyze()">ANALISIS SEKARANG</button>
</div>
<script>
async function analyze(){
document.getElementById('signal').innerText='MENGANALISIS...';
try{
let r=await fetch('/analisis');
let d=await r.json();
document.getElementById('price').innerText=d.price;
document.getElementById('signal').innerText=d.signal;
document.getElementById('detail').innerText=d.detail;
}catch(e){
document.getElementById('signal').innerText='ERROR';
}
}
</script>
</body>
</html>
"""

@app.route("/")
def home():
    return render_template_string(HTML)

@app.route("/analisis")
def analisis():
    if not API_KEY:
        return jsonify({"signal":"ERROR","detail":"API KEY belum dipasang","price":"--"})

    try:
        url = "https://api.twelvedata.com/time_series"
        params = {
            "symbol":"EUR/USD",
            "interval":"1min",
            "outputsize":100,
            "apikey":API_KEY
        }
        data = requests.get(url,params=params,timeout=15).json()

        if "values" not in data:
            return jsonify({"signal":"ERROR","detail":str(data),"price":"--"})

        df = pd.DataFrame(data["values"])
        df["close"] = pd.to_numeric(df["close"])
        df["ema50"] = df["close"].ewm(span=50).mean()
        df["ema200"] = df["close"].ewm(span=200).mean()

        price = df["close"].iloc[0]
        ema50 = df["ema50"].iloc[0]
        ema200 = df["ema200"].iloc[0]

        if ema50 > ema200 and price > ema50:
            signal = "UP"
        elif ema50 < ema200 and price < ema50:
            signal = "DOWN"
        else:
            signal = "NO TRADE"

        return jsonify({
            "price":str(price),
            "signal":signal,
            "detail":f"EMA50: {ema50:.5f} | EMA200: {ema200:.5f}"
        })
    except Exception as e:
        return jsonify({"price":"--","signal":"ERROR","detail":str(e)})

if __name__ == "__main__":
    app.run(host="0.0.0.0",port=10000)
