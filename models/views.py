import json
import os

import numpy as np
import pandas as pd
import ta
from django.http import JsonResponse
from django.utils.timezone import now

from currencies.models import CurrencyData, Currency, ModelData
import requests

from django.conf import settings
# Sabit feature listeleri
TFT_features = [
    'Close', 'EMA_10', 'RSI', 'ADX_14', 'ATR', 'hist_vol_30', 'Hour',
    'Z_Score', 'garman_klass_vol', 'Rel_High_Low'
]
ATTENTION_features = ['S1', 'R1', 'High', 'Low', 'HMA', 'EMA_20', 'SMA_50', 'EMA_200']
LSTM_features = ['S1', 'R1', 'High', 'Low', 'HMA', 'EMA_20', 'SMA_50', 'EMA_200']
VOL_features = ['ATR', 'Hour', 'SMA_200', 'HV', 'Historical_Volatility', 'SMA_30', 'SMA_20', 'Kijun_Sen', 'Momentum_14', 'MACD']

tickers = [
    "^DJI", "^FCHI", "^FTSE", "^GDAXI", "^GSPC",  # Indices
    "AAPL", "AMZN", "GOOGL", "JPM", "META", "MSFT", "NVDA", "TSLA", "WMT",  # Stocks
    "BTC-USD", "ETH-USD", "BNB-USD", "SOL-USD", "USDT-USD",  # Cryptocurrencies
    "V"  # Visa Inc.
]
Currencies =[
    'EURUSD',
    'EURCHF',
    'EURGBP',
    'EURJPY',
    'GBPCHF',
    'GBPJPY',
    'GBPUSD',
    'USDCAD',
    'USDCHF',
    'USDJPY',
    'EURAUD',
]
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
    df = df.iloc[min_window:].dropna()
    df.reset_index(drop=True, inplace=True)

    return df

def calculate_technical_indicators(symbol=None):


    currency = Currency.objects.get(symbol=symbol)

    data_queryset = CurrencyData.objects.filter(currency=currency).order_by('-timestamp')[:500]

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
    minutes_per_bar = 5
    bars_per_day = 1440 / minutes_per_bar
    annual_factor = np.sqrt(252 * bars_per_day)  # 5 dakikalık barlar için yıllıklaştırma

    data['log_return'] = np.log(data['Close'] / data['Close'].shift(1))

    # Historical Volatility
    data['hist_vol_30'] = data['log_return'].rolling(window=30).std() * annual_factor

    # Garman-Klass Volatility
    term1 = 0.5 * (np.log(data['High'] / data['Low'])) ** 2
    term2 = (2 * np.log(2) - 1) * (np.log(data['Close'] / data['Open'])) ** 2
    data['garman_klass_vol'] = np.sqrt((term1 - term2).rolling(window=30).mean()) * annual_factor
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
    data['ATR'] = ta.volatility.AverageTrueRange(data['High'], data['Low'], data['Close'],window=14).average_true_range()
    data['Momentum_14'] = data['Close'].diff(14)
    data['Momentum_10'] = data['Close'].diff(10)
    return data

# Volatility features calculation


def load_feature_config(symbol):
    """
    Örnek: symbol = "^DJI" → your_app/feature_configs/^DJI_top_features.json
    """
    filename = f"{symbol}_top_features.json"
    app_dir = os.path.join(settings.BASE_DIR, "models", "feature_configs")
    json_path = os.path.join(app_dir, filename)

    if not os.path.exists(json_path):
        raise FileNotFoundError(f"{json_path} not found")

    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    return data


def save_model_results(payload):
    symbol = payload.get("symbol")
    results = payload.get("results", [])

    currency = Currency.objects.filter(symbol=symbol).first()
    if not currency:
        print(f"{symbol} bulunamadı.")
        return

    for item in results:
        model_name = item.get("model_name")
        response = item.get("response")

        if model_name and response is not None:
            ModelData.objects.create(
                currency=currency,
                model_name=model_name,
                response_json=response,
                created_at=now()
            )


def send_features_view(request, symbol):
    try:
        # Calculate technical indicators
        df = calculate_technical_indicators(symbol)
        if df is None or df.empty:
            return JsonResponse({"error": "No data for symbol"}, status=404)

        # Define model types and their corresponding features
        model_configs = {
            "HISTVOL": VOL_features,
            "GARMANKLASSVOL": VOL_features,
            "PARKINSONVOL": VOL_features,
            "ROGERSATCHELLVOL": VOL_features,
            "TARGETVOL": VOL_features,
            "ENSEMBLE": None,  # Will be loaded from config
            "ATTENTION": ATTENTION_features,
            "TFT": TFT_features,
            "LSTM": LSTM_features
        }

        results = []
        for model_type, features in model_configs.items():
            try:
                # Handle ENSEMBLE separately for config-based features
                if model_type == "ENSEMBLE":
                    config = load_feature_config(symbol)
                    key = f"{symbol}_top_features"
                    if key not in config:
                        results.append({
                            "model_name": f"{symbol}_{model_type}",
                            "error": f"{key} not found in config",
                            "status_code": 400
                        })
                        continue
                    selected_features = config[key]
                else:
                    selected_features = features

                # Validate that selected features exist in DataFrame
                missing_features = [f for f in selected_features if f not in df.columns]
                if missing_features:
                    results.append({
                        "model_name": f"{symbol}_{model_type}",
                        "error": f"Missing features: {missing_features}",
                        "status_code": 400
                    })
                    continue

                # Filter DataFrame for selected features
                filtered_df = df[selected_features].copy()
                filtered_df.reset_index(inplace=True)

                # Prepare safe rows for payload (handle NaNs and infinities)
                safe_rows = []
                for row in filtered_df.to_dict(orient="records"):
                    values_only = []
                    for k in selected_features:
                        v = row.get(k)
                        if pd.isna(v) or (isinstance(v, float) and (np.isnan(v) or np.isinf(v))):
                            values_only.append(None)
                        else:
                            values_only.append(v)
                    safe_rows.append(values_only)

                # Check if there are any valid rows
                if not safe_rows:
                    results.append({
                        "model_name": f"{symbol}_{model_type}",
                        "error": "No valid feature data available after processing",
                        "status_code": 400
                    })
                    continue

                # Determine features to send based on model type
                if model_type in ["ATTENTION", "LSTM", "TFT"]:
                    # Send last 60 rows (or all available if fewer than 60)
                    sequence_length = 60
                    if len(safe_rows) < sequence_length:
                        features_to_send = safe_rows
                    else:
                        features_to_send = safe_rows[-sequence_length:]
                else:
                    # Send only the latest row for other models
                    features_to_send = safe_rows[-1]

                # Prepare and send payload
                payload = {
                    "model_name": f"{symbol}_{model_type}",
                    "features": features_to_send
                }
                response = requests.post("https://finwise.ngrok.io/predict", json=payload)
                result = response.json() if response.status_code == 200 else {
                    "status_code": response.status_code,
                    "error": response.text
                }

                results.append({
                    "model_name": f"{symbol}_{model_type}",
                    "response": result
                })

            except Exception as e:
                results.append({
                    "model_name": f"{symbol}_{model_type}",
                    "error": str(e),
                    "status_code": 500
                })


        save_model_results({
            "symbol": symbol,
            "results": results
        })

        return JsonResponse({
            "symbol": symbol,
            "results": results
        })




    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)