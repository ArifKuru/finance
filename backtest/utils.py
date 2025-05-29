# backtest/utils.py
import textwrap

def render_strategy_module(strategy_def, symbol="EURUSD=X", interval="1d"):
    """
    strategy_def sözlüğünden tam bir Python modülü kaynağı üretir.
    Oluşan kodu kullanıcıya indirtmek için kullanılır.
    """
    module = f'''
"""
Otomatik üretilmiş CustomStrategy modülü
SYMBOL   = {symbol!r}
INTERVAL = {interval!r}
"""
from backtesting import Strategy
import ta
import pandas as pd

# Frontend’den gelen tanım (gerçek bir dict literal)
strategy_def = {strategy_def!r}

class CustomStrategy(Strategy):
    def init(self):
        self.trade_bar_count = 0
        self.max_window = 0
        # Warm-up için en uzun pencereyi bul
        for ind in strategy_def.get("indicators", []):
            if ind.startswith(("ema","sma","adx","cci","dpo","roc")):
                try:
                    w = int(ind.lstrip('abcdefghijklmnopqrstuvwxyz'))
                except ValueError:
                    w = 0
                self.max_window = max(self.max_window, w)
            elif ind in ("rsi","atr","mfi14","stoch_k","stoch_d"):
                self.max_window = max(self.max_window, 14)

    def next(self):
        # Warm-up: yeterli bar yoksa bekle
        if len(self.data.Close) < self.max_window:
            return

        # Zaman filtresi
        dt      = self.data.index[-1]
        hour    = dt.hour
        weekday = dt.weekday()
        tf      = strategy_def.get("time_filter", {{}})
        ah      = tf.get("hours", list(range(24)))
        wd      = tf.get("weekdays", list(range(7)))
        if hour not in ah or weekday not in wd:
            return

        # Fiyat verilerini al
        close = pd.Series(self.data.Close)
        high  = pd.Series(self.data.High)
        low   = pd.Series(self.data.Low)
        local = {{
            "close": float(close.iloc[-1]),
            "open":  float(self.data.Open[-1]),
            "high":  float(self.data.High[-1]),
            "low":   float(self.data.Low[-1]),
        }}

        # Göstergeleri TA kütüphanesiyle hesapla
        for ind in strategy_def.get("indicators", []):
            try:
                if ind.startswith("ema"):
                    p = int(ind[3:])
                    val = ta.trend.ema_indicator(close, p).iloc[-1]
                elif ind.startswith("sma"):
                    p = int(ind[3:])
                    val = ta.trend.sma_indicator(close, p).iloc[-1]
                elif ind.startswith("adx"):
                    p = int(ind[3:])
                    val = ta.trend.adx(high, low, close, p).iloc[-1]
                elif ind.startswith("cci"):
                    p = int(ind[3:])
                    val = ta.trend.cci(high, low, close, p).iloc[-1]
                elif ind.startswith("roc"):
                    p = int(ind[3:])
                    val = ta.momentum.roc(close, p).iloc[-1]
                elif ind == "rsi":
                    val = ta.momentum.rsi(close, window=14).iloc[-1]
                elif ind == "atr":
                    val = ta.volatility.average_true_range(high, low, close, window=14).iloc[-1]
                elif ind == "bollinger_mavg":
                    val = ta.volatility.bollinger_mavg(close, window=20).iloc[-1]
                elif ind == "bollinger_hband":
                    val = ta.volatility.bollinger_hband(close, window=20).iloc[-1]
                elif ind == "bollinger_lband":
                    val = ta.volatility.bollinger_lband(close, window=20).iloc[-1]
                elif ind == "ema50":
                    val = ta.trend.ema_indicator(close, 50).iloc[-1]
                elif ind == "sma50":
                    val = ta.trend.sma_indicator(close, 50).iloc[-1]
                elif ind == "stoch_k":
                    val = ta.momentum.stoch(high, low, close, window=14).iloc[-1]
                elif ind == "stoch_d":
                    val = ta.momentum.stoch_signal(high, low, close, window=14).iloc[-1]
                elif ind == "mfi14":
                    val = ta.volume.money_flow_index(high, low, close, self.data.Volume, window=14).iloc[-1]
                else:
                    continue

                if pd.notna(val):
                    local[ind] = float(val)
            except Exception:
                pass

        # Al/Sat kararları
        if self.position:
            if eval(strategy_def["sell_rule"], {{}}, local):
                self.position.close()
        else:
            if eval(strategy_def["buy_rule"], {{}}, local):
                price  = local["close"]
                sl_pct = strategy_def.get("sl_pct", 0)
                tp_pct = strategy_def.get("tp_pct", 0)
                sl = price * (1 - sl_pct) if sl_pct else None
                tp = price * (1 + tp_pct) if tp_pct else None
                self.buy(sl=sl, tp=tp)
'''
    return textwrap.dedent(module)
