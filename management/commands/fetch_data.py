import os
import django
import numpy as np
import pandas as pd
import ta


os.environ.setdefault("DJANGO_SETTINGS_MODULE", "financev1.settings")
django.setup()
from currencies.models import CurrencyData, Currency

def calculate_technical_indicators(symbol=None):


    currency = Currency.objects.get(symbol=symbol)

    data_queryset = CurrencyData.objects.filter(currency=currency).order_by('-timestamp')[:401]

    # JSON formatına çevir
    data = [
        {
            "Timestamp": entry.timestamp,
            "Open": float(entry.open),
            "High": float(entry.high),
            "Low": float(entry.low),
            "Close": float(entry.close),
            "Volume": entry.volume,
        }
        for entry in data_queryset
    ]

    # En yeni veri en başta olduğundan önce timestamp'e göre sırala
    data = pd.DataFrame(data)
    data['Timestamp'] = pd.to_datetime(data['Timestamp'])
    data.sort_values(by='Timestamp', inplace=True)
    data.set_index('Timestamp', inplace=True)

    pivot = (data["High"] + data["Low"] + data["Close"]) / 3
    data["R1"] = 2 * pivot - data["Low"]
    data["S1"] = 2 * pivot - data["High"]
    # Simple Moving Averages (SMA)
    data['SMA_10'] = data['Close'].rolling(window=10).mean()
    data['SMA_20'] = data['Close'].rolling(window=20).mean()
    data['SMA_30'] = data['Close'].rolling(window=30).mean()
    data['SMA_50'] = data['Close'].rolling(window=50).mean()
    data['SMA_100'] = data['Close'].rolling(window=100).mean()
    data['SMA_200'] = data['Close'].rolling(window=200).mean()

    # Exponential Moving Averages (EMA)
    data['EMA_10'] = data['Close'].ewm(span=10, adjust=False).mean()
    data['EMA_20'] = data['Close'].ewm(span=20, adjust=False).mean()
    data['EMA_30'] = data['Close'].ewm(span=30, adjust=False).mean()
    data['EMA_50'] = data['Close'].ewm(span=50, adjust=False).mean()
    data['EMA_100'] = data['Close'].ewm(span=100, adjust=False).mean()
    data['EMA_200'] = data['Close'].ewm(span=200, adjust=False).mean()

    # Bollinger Bands
    data['20_SMA'] = data['Close'].rolling(window=20).mean()
    data['stddev'] = data['Close'].rolling(window=20).std()
    data['Upper_Band'] = data['20_SMA'] + (2 * data['stddev'])
    data['Lower_Band'] = data['20_SMA'] - (2 * data['stddev'])
    data['Bollinger_Bandwidth'] = (data['Upper_Band'] - data['Lower_Band']) / data['20_SMA']

    # RSI
    def calculate_rsi(df, column='Close', period=14):
        delta = df[column].diff()
        gain = delta.where(delta > 0, 0)
        loss = -delta.where(delta < 0, 0)
        avg_gain = gain.rolling(window=period, min_periods=1).mean()
        avg_loss = loss.rolling(window=period, min_periods=1).mean()
        rs = avg_gain / (avg_loss + 1e-10)
        rsi = 100 - (100 / (1 + rs))
        return rsi
    data['RSI'] = calculate_rsi(data, period=14)

    # Stochastic Oscillator
    def calculate_stochastic_oscillator(data, column='Close', period=14, smooth=3):
        lowest_low = data['Low'].rolling(window=period).min()
        highest_high = data['High'].rolling(window=period).max()
        data['Stoch_K'] = ((data[column] - lowest_low) / (highest_high - lowest_low + 1e-10)) * 100
        data['Stoch_D'] = data['Stoch_K'].rolling(window=smooth).mean()
        return data
    data = calculate_stochastic_oscillator(data)

    # CCI
    def calculate_cci(data, period=20):
        tp = (data['High'] + data['Low'] + data['Close']) / 3
        sma = tp.rolling(window=period).mean()
        mean_dev = tp.rolling(window=period).apply(lambda x: np.mean(np.abs(x - np.mean(x))), raw=True)
        cci = (tp - sma) / (0.015 * mean_dev + 1e-10)
        return cci
    data['CCI_20'] = calculate_cci(data)

    # ADX
    def calculate_adx(data, period=14):
        high_diff = data["High"].diff()
        low_diff = data["Low"].diff()
        plus_dm = pd.Series(np.where((high_diff > low_diff) & (high_diff > 0), high_diff, 0), index=data.index)
        minus_dm = pd.Series(np.where((low_diff > high_diff) & (low_diff > 0), low_diff, 0), index=data.index)
        tr1 = data["High"] - data["Low"]
        tr2 = np.abs(data["High"] - data["Close"].shift(1))
        tr3 = np.abs(data["Low"] - data["Close"].shift(1))
        tr = np.maximum.reduce([tr1, tr2, tr3])
        atr = pd.Series(tr, index=data.index).rolling(window=period).mean()
        plus_di = 100 * (plus_dm.rolling(window=period).mean() / (atr + 1e-10))
        minus_di = 100 * (minus_dm.rolling(window=period).mean() / (atr + 1e-10))
        dx = 100 * np.abs((plus_di - minus_di) / (plus_di + minus_di + 1e-10))
        adx = dx.rolling(window=period).mean()
        return adx
    data["ADX_14"] = calculate_adx(data)

    # Momentum
    data['Momentum_10'] = data['Close'].diff(periods=10)

    # MACD
    def calculate_macd(data, column='Close', short_window=12, long_window=26, signal_window=9):
        short_ema = data[column].ewm(span=short_window, adjust=False).mean()
        long_ema = data[column].ewm(span=long_window, adjust=False).mean()
        macd = short_ema - long_ema
        signal = macd.ewm(span=signal_window, adjust=False).mean()
        return macd, signal
    data["MACD"], data["MACD_Signal"] = calculate_macd(data)

    # Williams %R
    def calculate_williams_r(data, period=14):
        highest_high = data['High'].rolling(window=period).max()
        lowest_low = data['Low'].rolling(window=period).min()
        williams_r = -100 * (highest_high - data['Close']) / (highest_high - lowest_low + 1e-10)
        return williams_r
    data["Williams_%R"] = calculate_williams_r(data)

    # Ultimate Oscillator
    def calculate_ultimate_oscillator(data, short=7, medium=14, long=28):
        bp = data['Close'] - np.minimum(data['Low'], data['Close'].shift(1))
        tr = np.maximum(data['High'], data['Close'].shift(1)) - np.minimum(data['Low'], data['Close'].shift(1))
        avg_bp_short = bp.rolling(window=short).sum()
        avg_tr_short = tr.rolling(window=short).sum()
        avg_bp_medium = bp.rolling(window=medium).sum()
        avg_tr_medium = tr.rolling(window=medium).sum()
        avg_bp_long = bp.rolling(window=long).sum()
        avg_tr_long = tr.rolling(window=long).sum()
        uo = 100 * ((4 * avg_bp_short / (avg_tr_short + 1e-10)) +
                    (2 * avg_bp_medium / (avg_tr_medium + 1e-10)) +
                    (1 * avg_bp_long / (avg_tr_long + 1e-10))) / 7
        return uo
    data["UO"] = calculate_ultimate_oscillator(data)

    # Stochastic RSI
    def calculate_stoch_rsi(data, period=14, k=3, d=3):
        rsi = calculate_rsi(data, period=period)
        min_rsi = rsi.rolling(window=period).min()
        max_rsi = rsi.rolling(window=period).max()
        stoch_rsi = (rsi - min_rsi) / (max_rsi - min_rsi + 1e-10)
        stoch_rsi_k = stoch_rsi.rolling(window=k).mean()
        stoch_rsi_d = stoch_rsi_k.rolling(window=d).mean()
        data["Stoch_RSI_K"] = stoch_rsi_k
        data["Stoch_RSI_D"] = stoch_rsi_d
        return data
    data = calculate_stoch_rsi(data)

    # Ichimoku Cloud
    def calculate_ichimoku(data, short_window=9, medium_window=26, long_window=52, displacement=26):
        data["Tenkan_Sen"] = (data["High"].rolling(window=short_window).max() + data["Low"].rolling(window=short_window).min()) / 2
        data["Kijun_Sen"] = (data["High"].rolling(window=medium_window).max() + data["Low"].rolling(window=medium_window).min()) / 2
        return data
    data = calculate_ichimoku(data)

    # Hull Moving Average
    def calculate_hma(data, period=9):
        half_length = int(period / 2)
        sqrt_length = int(np.sqrt(period))
        wma_half = data["Close"].rolling(window=half_length).mean()
        wma_full = data["Close"].rolling(window=period).mean()
        hma = ((2 * wma_half) - wma_full).rolling(window=sqrt_length).mean()
        data["HMA"] = hma
        return data
    data = calculate_hma(data)

    # Additional features
    data["log_return"] = np.log(data["Close"] / data["Close"].shift(1))
    data["log_return_lag1"] = data["log_return"].shift(1)
    data["log_return_lag2"] = data["log_return"].shift(2)
    data["log_return_lag3"] = data["log_return"].shift(3)
    data['Cumulative_Log_Return'] = data['log_return'].cumsum()
    data['Exponential_Weighted_Log_Return'] = data['log_return'].ewm(span=10, adjust=False).mean()
    data['Historical_Volatility'] = data['log_return'].rolling(window=10).std()
    data['Drawdown'] = (data['Close'].cummax() - data['Close']) / data['Close'].cummax()
    data['Momentum'] = data['Close'] - data['Close'].shift(14)
    data['ROC'] = (data['Close'] - data['Close'].shift(14)) / data['Close'].shift(14)
    data['Z_Score'] = (data['Close'] - data['Close'].rolling(20).mean()) / data['Close'].rolling(20).std()
    data['Rel_High_Low'] = (data['High'] - data['Low']) / data['Close']
    data['ADX'] = ta.trend.adx(data['High'], data['Low'], data['Close'], window=14)
    data['Donchian_High'] = data['High'].rolling(window=20).max()
    data['Donchian_Low'] = data['Low'].rolling(window=20).min()
    data['VI_Positive'] = ta.trend.vortex_indicator_pos(data['High'], data['Low'], data['Close'], window=14)
    data['VI_Negative'] = ta.trend.vortex_indicator_neg(data['High'], data['Low'], data['Close'], window=14)
    data['HV'] = data['Close'].pct_change().rolling(window=20).std() * (252**0.5)
    data['Rel_Close_Open'] = (data['Close'] - data['Open']) / data['Open']
    data['Hour'] = data.index.hour
    data['DayOfWeek'] = data.index.dayofweek
    data['Is_Weekend'] = (data['DayOfWeek'] >= 5).astype(int)
    data['Month'] = data.index.month
    data['DayOfMonth'] = data.index.day
    data['Quarter'] = data.index.quarter
    data['WeekOfYear'] = data.index.isocalendar().week
    data['Direction'] = (data['Close'].diff() > 0).astype(int)

    return data

# Volatility features calculation
def compute_volatility_features_minute(df, prediction_window=15, annualize=True, minutes_per_bar=5):
    df = df.copy()
    df['log_return'] = np.log(df['Close'] / df['Close'].shift(1))
    bars_per_day = 1440 / minutes_per_bar
    annual_factor = np.sqrt(252 * bars_per_day)
    ewma_lambda = 0.94

    volatility_calculations = {
        'hist_vol_30': lambda df: df['log_return'].rolling(window=30).std(),
        'parkinson_vol': lambda df: np.sqrt(((np.log(df['High'] / df['Low'])) ** 2).rolling(30).mean() / (4 * np.log(2))),
        'garman_klass_vol': lambda df: np.sqrt(((0.5 * (np.log(df['High'] / df['Low'])) ** 2 -
                                                 (2 * np.log(2) - 1) * (np.log(df['Close'] / df['Open'])) ** 2).rolling(30).mean())),
        'rogers_satchell_vol': lambda df: np.sqrt(((np.log(df['High'] / df['Close']) * np.log(df['High'] / df['Open']) +
                                                    np.log(df['Low'] / df['Close']) * np.log(df['Low'] / df['Open'])).rolling(30).mean())),
    }

    for name, func in volatility_calculations.items():
        df[name] = func(df) * annual_factor

    df['ewma_var'] = df['log_return'].pow(2).ewm(alpha=1 - ewma_lambda, adjust=False).mean()
    df['ewma_vol'] = np.sqrt(df['ewma_var']) * annual_factor

    future_features = ['hist_vol_30', 'parkinson_vol', 'garman_klass_vol', 'rogers_satchell_vol', 'ewma_vol']
    for col in future_features:
        df['future_' + col] = df[col].shift(-prediction_window)

    rolling_sumsq = df['log_return'].pow(2).rolling(window=prediction_window).sum()
    df['future_vol'] = np.sqrt(rolling_sumsq)
    if annualize:
        scale = np.sqrt(252 * bars_per_day / prediction_window)
        df['future_vol'] *= scale

    df['target_vol'] = df['future_vol'].shift(-prediction_window)
    min_window = max(30, prediction_window)

    return df.iloc[min_window:].dropna()



def run():
    symbol = "EURUSD"  # Buraya analiz etmek istediğin sembolü gir
    df = calculate_technical_indicators(symbol=symbol)

    if isinstance(df, pd.DataFrame):
        # Volatilite özelliklerini hesapla
        enriched_df = compute_volatility_features_minute(df)

        print(f"\n🔍 {symbol} için teknik analiz çıktısı:\n")
        print(enriched_df.head(10))  # İstersen 10 satıra kadar artırabilirsin
        print("\n✅ Analiz başarıyla tamamlandı.\n")
    else:
        print("Hata oluştu:", df)


if __name__ == "__main__":
        pd.set_option('display.max_columns', None)  # Tüm kolonları göster
        pd.set_option('display.width', 2000)  # Yatay kaymayı önle

        df = calculate_technical_indicators("EURUSD")
        if df is not None:
            print(df.tail(10))  # Son 10 satırı yazdır
