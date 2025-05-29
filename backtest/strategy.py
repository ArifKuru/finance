from backtesting import Strategy
import ta
import pandas as pd

def build_custom_strategy(strategy_def):
    """
    Dinamik olarak frontend'den gelen strategy_def sözlüğüne göre
    göstergeleri yeniden hesaplayıp buy/sell kurallarını eval()
    ile çalıştıran özel Strategy sınıfı üretir.
    """

    class CustomStrategy(Strategy):
        def init(self):
            # Pozisyon süresi sayacı
            self.trade_bar_count = 0

            # Warm-up için en büyük look-back window'u bul
            self.max_window = 0
            for ind in strategy_def.get("indicators", []):
                if ind.startswith(("ema", "sma", "adx", "cci", "dpo", "roc")):
                    try:
                        w = int(ind.lstrip('abcdefghijklmnopqrstuvwxyz'))
                    except ValueError:
                        w = 0
                    self.max_window = max(self.max_window, w)
                elif ind in ("rsi", "atr", "mfi14"):
                    self.max_window = max(self.max_window, 14)
                elif ind in ("stoch_k", "stoch_d"):
                    self.max_window = max(self.max_window, 14)

        def next(self):
            # Warm-up: yeterli bar gelene kadar dön
            if len(self.data.Close) < self.max_window:
                return

            # Zaman filtresi: frontend'den gelen izinli saatler/günler
            dt = self.data.index[-1]
            hour = dt.hour
            weekday = dt.weekday()
            tf = strategy_def.get("time_filter", {})
            allowed_hours = tf.get("hours", list(range(24)))
            allowed_days  = tf.get("weekdays", list(range(7)))
            if hour not in allowed_hours or weekday not in allowed_days:
                return

            # Base fiyat verileri
            close_arr = pd.Series(self.data.Close)
            high_arr  = pd.Series(self.data.High)
            low_arr   = pd.Series(self.data.Low)

            local_vars = {
                "close": float(close_arr.iloc[-1]),
                "open":  float(self.data.Open[-1]),
                "high":  float(self.data.High[-1]),
                "low":   float(self.data.Low[-1]),
            }

            # Tüm göstergeleri ta kütüphanesiyle yeniden hesapla
            for ind in strategy_def.get("indicators", []):
                try:
                    if ind.startswith("ema"):
                        p = int(ind[3:])
                        val = ta.trend.ema_indicator(close_arr, p).iloc[-1]

                    elif ind.startswith("sma"):
                        p = int(ind[3:])
                        val = ta.trend.sma_indicator(close_arr, p).iloc[-1]

                    elif ind.startswith("adx"):
                        p = int(ind[3:])
                        val = ta.trend.adx(high_arr, low_arr, close_arr, p).iloc[-1]

                    elif ind.startswith("cci"):
                        p = int(ind[3:])
                        val = ta.trend.cci(high_arr, low_arr, close_arr, p).iloc[-1]

                    elif ind.startswith("dpo"):
                        p = int(ind[3:])
                        val = ta.trend.dpo(close_arr, p).iloc[-1]

                    elif ind.startswith("roc"):
                        p = int(ind[3:])
                        val = ta.momentum.roc(close_arr, p).iloc[-1]

                    elif ind == "macd":
                        macd = ta.trend.macd(close_arr).iloc[-1]
                        sig  = ta.trend.macd_signal(close_arr).iloc[-1]
                        local_vars["macd"] = float(macd)
                        local_vars["macd_signal"] = float(sig)
                        continue

                    elif ind == "rsi":
                        val = ta.momentum.rsi(close_arr, window=14).iloc[-1]

                    elif ind == "atr":
                        val = ta.volatility.average_true_range(
                            high_arr, low_arr, close_arr, window=14
                        ).iloc[-1]

                    elif ind == "bollinger_mavg":
                        val = ta.volatility.bollinger_mavg(close_arr, window=20).iloc[-1]

                    elif ind == "bollinger_hband":
                        val = ta.volatility.bollinger_hband(close_arr, window=20).iloc[-1]

                    elif ind == "bollinger_lband":
                        val = ta.volatility.bollinger_lband(close_arr, window=20).iloc[-1]

                    # —— Yeni eklenen göstergeler —— #
                    elif ind == "ema50":
                        val = ta.trend.ema_indicator(close_arr, window=50).iloc[-1]

                    elif ind == "sma50":
                        val = ta.trend.sma_indicator(close_arr, window=50).iloc[-1]

                    elif ind == "stoch_k":
                        stoch = ta.momentum.stoch(high_arr, low_arr, close_arr, window=14)
                        val = stoch.iloc[-1]

                    elif ind == "stoch_d":
                        stoch_d = ta.momentum.stoch_signal(high_arr, low_arr, close_arr, window=14)
                        val = stoch_d.iloc[-1]

                    elif ind == "mfi14":
                        val = ta.volume.money_flow_index(
                            high_arr, low_arr, close_arr, self.data.Volume, window=14
                        ).iloc[-1]

                    else:
                        continue

                    if pd.notna(val):
                        local_vars[ind] = float(val)

                except Exception as e:
                    print(f"❌ Gösterge '{ind}' hesaplama hatası: {e}")

            # AL/SAT kararları
            try:
                if self.position:
                    self.trade_bar_count += 1
                    max_dur = strategy_def.get("trade_duration_limit", 0)
                    if max_dur and self.trade_bar_count > max_dur:
                        self.position.close()
                        return
                    if eval(strategy_def["sell_rule"], {}, local_vars):
                        self.position.close()
                else:
                    if eval(strategy_def["buy_rule"], {}, local_vars):
                        self.trade_bar_count = 0
                        price  = local_vars["close"]
                        sl_pct = strategy_def.get("sl_pct", 0)
                        tp_pct = strategy_def.get("tp_pct", 0)
                        sl = price * (1 - sl_pct) if sl_pct else None
                        tp = price * (1 + tp_pct) if tp_pct else None
                        self.buy(sl=sl, tp=tp)
            except Exception as e:
                print(
                    f"⚠️ Strateji hatası: {e}\n"
                    f" Buy Rule: {strategy_def['buy_rule']}\n"
                    f" Sell Rule: {strategy_def['sell_rule']}"
                )

    return CustomStrategy
