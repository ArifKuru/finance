from datetime import timedelta

from django.shortcuts import render
# Create your views here.
import json
import numpy as np
import pandas as pd
from rest_framework.response import Response
from rest_framework.decorators import api_view

from crypto.models import CryptoData, Crypto
from currencies.models import Currency, CurrencyData


def apply_indicators_sequentially(df):
    """
    Teknik göstergeleri sırayla uygulayarak df'e ekler.
    Her bir gösterge, df'in son sütunu olarak eklenir.
    """
    df = calculate_fibonacci_retracement(df)
    df = calculate_fibonacci_expansion(df)
    df = calculate_td_sequential(df)
    df = zigzag(df)
    df = calculate_wavetrend(df)
    df = calculate_parabolic_sar(df)
    df = calculate_bollinger_bands(df)
    df = calculate_aroon(df)
    df = calculate_bull_bear_power(df)
    df = calculate_ichimoku(df)
    df = calculate_hma(df)
    df['RSI'] = calculate_rsi(df)
    df = calculate_stochastic_oscillator(df)
    df['CCI_20'] = calculate_cci(df)
    df['ADX_14'] = calculate_adx(df)
    df['Momentum_10'] = calculate_momentum(df)
    df['MACD'], df['MACD_Signal'] = calculate_macd(df)
    df['Williams_%R'] = calculate_williams_r(df)
    df['UO'] = calculate_ultimate_oscillator(df)
    df['R1']= calculate_r1(df)
    df['R2']= calculate_r2(df)
    df['R3']= calculate_r3(df)
    df['R4']= calculate_r4(df)
    df['S1']= calculate_s1(df)
    df['S2']= calculate_s2(df)
    df['S3']= calculate_s3(df)
    df['S4']= calculate_s4(df)
    df=calculate_donchian_channels(df)
    df=calculate_atr(df)
    df = calculate_stoch_rsi(df)
    df = calculate_indicators(df)
    return df

@api_view(['GET'])
def signal_view(request):
    symbol = request.GET.get('symbol')
    minutes = request.GET.get('minutes', '5')  # Varsayılan 5 dakika
    data_type = request.GET.get('type', 'default')  # Yeni parametre: type

    try:
        minutes = int(minutes)
    except ValueError:
        return Response({"error": "Minutes parametresi sayı olmalıdır."}, status=400)

    if not symbol:
        return Response({"error": "Symbol parametresi gereklidir."}, status=400)



    # Veri kaynağını type parametresine göre belirle
    if data_type == 'crypto':
        try:
            currency = Crypto.objects.get(symbol=symbol)
        except Currency.DoesNotExist:
            return Response({"error": "Belirtilen symbol için kayıt bulunamadı."}, status=404)
        data_queryset = CryptoData.objects.filter(crypto=currency).order_by('-timestamp')[:200]
    else:
        try:
            currency = Currency.objects.get(symbol=symbol)
        except Currency.DoesNotExist:
            return Response({"error": "Belirtilen symbol için kayıt bulunamadı."}, status=404)
        data_queryset = CurrencyData.objects.filter(currency=currency).order_by('-timestamp')[:200]

    if not data_queryset:
        return Response({"error": "Bu symbol için yeterli veri yok."}, status=404)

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
    df = pd.DataFrame(data)
    df = df.sort_values(by='Timestamp')

    # Eğer 5 dakika ise filtreleme yok, değilse aralıklı al
    if minutes != 5:
        filtered_rows = [df.iloc[0]]
        last_time = df.iloc[0]['Timestamp']

        for idx in range(1, len(df)):
            current_time = df.iloc[idx]['Timestamp']
            if (current_time - last_time) >= timedelta(minutes=minutes):
                filtered_rows.append(df.iloc[idx])
                last_time = current_time

        df = pd.DataFrame(filtered_rows)

    df = apply_indicators_sequentially(df)
    signals = generate_signals(df)

    return Response({
        "symbol": symbol,
        "minutes": minutes,
        "type": data_type,
        "signals": signals,
    })
def generate_signals(data):
    # Get the latest row (most recent values)
    latest = data.iloc[-1]
    current_price = latest["Close"]
    signals = {}

    # RSI
    rsi_value = latest["RSI"]
    if rsi_value < 30:
        rsi_signal = "Buy"
    elif rsi_value > 70:
        rsi_signal = "Sell"
    else:
        rsi_signal = "Neutral"
    signals["RSI"] = {"value": rsi_value, "signal": rsi_signal}

    # Stochastic Oscillator %K and %D
    stoch_k = latest["Stoch_K"]
    if stoch_k < 20:
        stoch_k_signal = "Buy"
    elif stoch_k > 80:
        stoch_k_signal = "Sell"
    else:
        stoch_k_signal = "Neutral"
    signals["Stochastic_Oscillator_%K"] = {"value": stoch_k, "signal": stoch_k_signal}

    stoch_d = latest["Stoch_D"]
    if stoch_d < 20:
        stoch_d_signal = "Buy"
    elif stoch_d > 80:
        stoch_d_signal = "Sell"
    else:
        stoch_d_signal = "Neutral"
    signals["Stochastic_Oscillator_%D"] = {"value": stoch_d, "signal": stoch_d_signal}

    # CCI (20 period)
    cci_value = latest["CCI_20"]
    if cci_value < -100:
        cci_signal = "Buy"
    elif cci_value > 100:
        cci_signal = "Sell"
    else:
        cci_signal = "Neutral"
    signals["CCI"] = {"value": cci_value, "signal": cci_signal}

    # ADX (plus and minus DI based signal)
    period = 14
    if len(data) >= period + 1:
        recent_data = data.iloc[-(period + 1):]
        high_series = recent_data["High"]
        low_series = recent_data["Low"]
        close_series = recent_data["Close"]
        high_diff = high_series.diff()
        low_diff = low_series.diff()
        plus_dm_series = np.where((high_diff > low_diff) & (high_diff > 0), high_diff, 0)
        minus_dm_series = np.where((low_diff > high_diff) & (low_diff > 0), low_diff, 0)
        tr1 = high_series - low_series
        tr2 = np.abs(high_series - close_series.shift(1))
        tr3 = np.abs(low_series - close_series.shift(1))
        tr = np.maximum(np.maximum(tr1, tr2), tr3)
        atr = pd.Series(tr).rolling(window=period).mean().iloc[-1]
        plus_di_val = 100 * (pd.Series(plus_dm_series).rolling(window=period).mean().iloc[-1] / (atr + 1e-10))
        minus_di_val = 100 * (pd.Series(minus_dm_series).rolling(window=period).mean().iloc[-1] / (atr + 1e-10))
        if plus_di_val > minus_di_val:
            adx_signal = "Buy"
        elif plus_di_val < minus_di_val:
            adx_signal = "Sell"
        else:
            adx_signal = "Neutral"
    else:
        plus_di_val = None
        minus_di_val = None
        adx_signal = "Neutral"
    adx_value = latest["ADX_14"]
    signals["ADX"] = {
        "value": adx_value,
        "signal": adx_signal,
        "plus_di": plus_di_val,
        "minus_di": minus_di_val
    }

    # Momentum (10 period)
    momentum_value = latest["Momentum_10"]
    if momentum_value > 0:
        momentum_signal = "Buy"
    elif momentum_value < 0:
        momentum_signal = "Sell"
    else:
        momentum_signal = "Neutral"
    signals["Momentum"] = {"value": momentum_value, "signal": momentum_signal}

    # MACD and MACD Signal
    macd_value = latest["MACD"]
    macd_signal_value = latest["MACD_Signal"]
    if macd_value > macd_signal_value:
        macd_signal = "Buy"
    elif macd_value < macd_signal_value:
        macd_signal = "Sell"
    else:
        macd_signal = "Neutral"
    signals["MACD"] = {
        "value": macd_value,
        "signal": macd_signal,
        "signal_line": macd_signal_value
    }

    # Williams %R
    williams_value = latest["Williams_%R"]
    if williams_value < -80:
        williams_signal = "Buy"
    elif williams_value > -20:
        williams_signal = "Sell"
    else:
        williams_signal = "Neutral"
    signals["Williams_%R"] = {"value": williams_value, "signal": williams_signal}

    # Ultimate Oscillator (UO)
    uo_value = latest["UO"]
    if uo_value < 30:
        uo_signal = "Buy"
    elif uo_value > 70:
        uo_signal = "Sell"
    else:
        uo_signal = "Neutral"
    signals["Ultimate_Oscillator"] = {"value": uo_value, "signal": uo_signal}

    # Stochastic RSI
    stoch_rsi_k = latest["Stoch_RSI_K"]
    if stoch_rsi_k < 0.2:
        stoch_rsi_k_signal = "Buy"
    elif stoch_rsi_k > 0.8:
        stoch_rsi_k_signal = "Sell"
    else:
        stoch_rsi_k_signal = "Neutral"
    signals["Stochastic_RSI_K"] = {"value": stoch_rsi_k, "signal": stoch_rsi_k_signal}

    stoch_rsi_d = latest["Stoch_RSI_D"]
    if stoch_rsi_d < 0.2:
        stoch_rsi_d_signal = "Buy"
    elif stoch_rsi_d > 0.8:
        stoch_rsi_d_signal = "Sell"
    else:
        stoch_rsi_d_signal = "Neutral"
    signals["Stochastic_RSI_D"] = {"value": stoch_rsi_d, "signal": stoch_rsi_d_signal}

    # Simple Moving Averages (SMA)
    sma_columns = ['SMA_10', 'SMA_20', 'SMA_30', 'SMA_50', 'SMA_100', 'SMA_200']
    for col in sma_columns:
        sma_value = latest[col]
        if current_price > sma_value:
            sma_signal = "Buy"
        elif current_price < sma_value:
            sma_signal = "Sell"
        else:
            sma_signal = "Neutral"
        signals[col] = {"value": sma_value, "signal": sma_signal}

    # Exponential Moving Averages (EMA)
    ema_columns = ['EMA_10', 'EMA_20', 'EMA_30', 'EMA_50', 'EMA_100', 'EMA_200']
    for col in ema_columns:
        ema_value = latest[col]
        if current_price > ema_value:
            ema_signal = "Buy"
        elif current_price < ema_value:
            ema_signal = "Sell"
        else:
            ema_signal = "Neutral"
        signals[col] = {"value": ema_value, "signal": ema_signal}

    # Bollinger Bands (20 SMA, Upper & Lower Bands)
    bb_sma = latest["20_SMA"]
    upper_band = latest["Upper_Band"]
    lower_band = latest["Lower_Band"]
    if current_price < lower_band:
        bb_signal = "Buy"
    elif current_price > upper_band:
        bb_signal = "Sell"
    else:
        bb_signal = "Neutral"
    signals["Bollinger_Bands"] = {
        "20_SMA": bb_sma,
        "Upper_Band": upper_band,
        "Lower_Band": lower_band,
        "signal": bb_signal
    }

    # Hull Moving Average (HMA)
    hma_value = latest["HMA"]
    if current_price > hma_value:
        hma_signal = "Buy"
    elif current_price < hma_value:
        hma_signal = "Sell"
    else:
        hma_signal = "Neutral"
    signals["HMA"] = {"value": hma_value, "signal": hma_signal}

    # Ichimoku Cloud (using Tenkan_Sen and Kijun_Sen)
    tenkan = latest["Tenkan_Sen"]
    kijun = latest["Kijun_Sen"]
    if tenkan > kijun:
        ichimoku_signal = "Buy"
    elif tenkan < kijun:
        ichimoku_signal = "Sell"
    else:
        ichimoku_signal = "Neutral"
    signals["Ichimoku"] = {
        "Tenkan_Sen": tenkan,
        "Kijun_Sen": kijun,
        "Senkou_Span_A": latest["Senkou_Span_A"],
        "Senkou_Span_B": latest["Senkou_Span_B"],
        "signal": ichimoku_signal
    }

    # Bull and Bear Power
    bull_power = latest["Bull_Power"]
    bear_power = latest["Bear_Power"]
    if bull_power > abs(bear_power):
        bbp_signal = "Buy"
    elif abs(bear_power) > bull_power:
        bbp_signal = "Sell"
    else:
        bbp_signal = "Neutral"
    signals["Bull_Bear_Power"] = {
        "Bull_Power": bull_power,
        "Bear_Power": bear_power,
        "signal": bbp_signal
    }

    # Camarilla Pivot Points
    pivot_points = {}
    for level in ["R4", "R3", "R2", "R1"]:
        level_value = latest[level]
        # For resistances: if price is at or above, signal Sell.
        if current_price >= level_value:
            signal_pivot = "Sell"
        else:
            signal_pivot = "Neutral"
        pivot_points[level] = {"value": level_value, "signal": signal_pivot}
    for level in ["S1", "S2", "S3", "S4"]:
        level_value = latest[level]
        # For supports: if price is at or below, signal Buy.
        if current_price <= level_value:
            signal_pivot = "Buy"
        else:
            signal_pivot = "Neutral"
        pivot_points[level] = {"value": level_value, "signal": signal_pivot}
    signals["Camarilla_Pivots"] = pivot_points

    # Fibonacci Retracement Levels
    fib_levels = {}
    for col in ["Fib_0", "Fib_23", "Fib_38", "Fib_50", "Fib_61", "Fib_100"]:
        level_value = latest[col]
        if current_price < level_value:
            signal_fib = "Buy"
        elif current_price > level_value:
            signal_fib = "Sell"
        else:
            signal_fib = "Neutral"
        fib_levels[col] = {"value": level_value, "signal": signal_fib}
    signals["Fibonacci_Retracements"] = fib_levels

    return json.dumps(signals, default=str)

def combo_signal_rsi_macd_stochrsi(signals):
    rsi = signals["RSI"]["signal"]
    macd = signals["MACD"]["signal"]
    stoch_rsi = signals["Stochastic_RSI_K"]["signal"]

    buy_count = sum([s == "Buy" for s in [rsi, macd, stoch_rsi]])
    sell_count = sum([s == "Sell" for s in [rsi, macd, stoch_rsi]])

    if buy_count >= 2:
        return "Buy"
    elif sell_count >= 2:
        return "Sell"
    else:
        return "Neutral"

def combo_signal_adx_bb_momentum(signals):
    adx = signals["ADX"]["signal"]
    bb = signals["Bollinger_Bands"]["signal"]
    momentum = signals["Momentum"]["signal"]

    buy_count = sum([s == "Buy" for s in [adx, bb, momentum]])
    sell_count = sum([s == "Sell" for s in [adx, bb, momentum]])

    if buy_count >= 2:
        return "Buy"
    elif sell_count >= 2:
        return "Sell"
    else:
        return "Neutral"



def combo_signal_ichimoku_hma_cci(signals):
    ichi = signals["Ichimoku"]["signal"]
    hma = signals["HMA"]["signal"]
    cci = signals["CCI"]["signal"]

    buy_count = sum([s == "Buy" for s in [ichi, hma, cci]])
    sell_count = sum([s == "Sell" for s in [ichi, hma, cci]])

    if buy_count >= 2:
        return "Buy"
    elif sell_count >= 2:
        return "Sell"
    else:
        return "Neutral"
# Example usage:
# signals_json = generate_signals(data)
# print(signals_json)


def calculate_fibonacci_retracement(data, column='Close', period=100):
    rolling_high = data[column].rolling(window=period).max()
    rolling_low = data[column].rolling(window=period).min()
    levels = [0, 0.236, 0.382, 0.5, 0.618, 1]

    for level in levels:
        data[f"Fib_{int(level*100)}"] = rolling_high - (rolling_high - rolling_low) * level

    return data

def calculate_fibonacci_expansion(data, column='Close', period=100):
    rolling_high = data[column].rolling(window=period).max()
    rolling_low = data[column].rolling(window=period).min()
    levels = [1.272, 1.618, 2.618]

    for level in levels:
        data[f"Fib_Ext_{int(level*1000)}"] = rolling_high + (rolling_high - rolling_low) * level

    return data

def calculate_td_sequential(data):
    data['TD_Sequential'] = 0
    count = 0
    trend = None

    for i in range(1, len(data)):
        if data['Close'].iloc[i] > data['Close'].iloc[i - 4]:  # 4-bar comparison
            count = count + 1 if trend == 'up' else 1
            trend = 'up'
        elif data['Close'].iloc[i] < data['Close'].iloc[i - 4]:
            count = count - 1 if trend == 'down' else -1
            trend = 'down'
        else:
            count = 0
            trend = None

        data.loc[data.index[i], 'TD_Sequential'] = count

    return data

def zigzag(data, percent=2.5):
    peak = [0] * len(data)
    trend = None
    last_high = data['High'].iloc[0]
    last_low = data['Low'].iloc[0]

    for i in range(1, len(data)):
        high, low = data['High'].iloc[i], data['Low'].iloc[i]

        if trend == 'up' and (low < last_high * (1 - percent / 100)):
            peak[i] = -1
            last_low = low
            trend = 'down'
        elif trend == 'down' and (high > last_low * (1 + percent / 100)):
            peak[i] = 1
            last_high = high
            trend = 'up'
        elif trend is None:
            trend = 'up' if high > last_high else 'down'

    data['ZigZag'] = peak
    return data


def calculate_wavetrend(data, period=10, ema_period=3):
    ap = (data['High'] + data['Low'] + data['Close']) / 3
    esa = ap.ewm(span=period, adjust=False).mean()
    d = (ap - esa).abs().ewm(span=period, adjust=False).mean()
    ci = (ap - esa) / (0.015 * d)
    data['WaveTrend'] = ci.ewm(span=ema_period, adjust=False).mean()  # EMA filtresi eklendi
    return data

def calculate_parabolic_sar(data, step=0.02, max_step=0.2):
    if len(data) == 0:
        return data

    psar = data["High"].iloc[0]  # İlk değeri High olarak başlat
    ep = data["High"].iloc[0]  # Extreme Point
    af = step  # Acceleration Factor
    psar_list = [psar]  # İlk değeri listeye ekle

    for i in range(1, len(data)):
        psar = psar + af * (ep - psar)  # PSAR Güncelleme

        if data["Close"].iloc[i] > psar:  # Eğer fiyat yukarıdaysa
            if data["High"].iloc[i] > ep:
                ep = data["High"].iloc[i]
                af = min(af + step, max_step)
        else:  # Eğer fiyat aşağıdaysa
            if data["Low"].iloc[i] < ep:
                ep = data["Low"].iloc[i]
                af = min(af + step, max_step)

        psar_list.append(psar)  # Güncellenmiş değeri listeye ekle

    data["PSAR"] = psar_list
    return data


def calculate_bollinger_bands(data, period=20):
    data["Middle_Band"] = data["Close"].rolling(window=period).mean()
    data["StdDev"] = data["Close"].rolling(window=period).std()
    data["Upper_Band"] = data["Middle_Band"] + (2 * data["StdDev"])
    data["Lower_Band"] = data["Middle_Band"] - (2 * data["StdDev"])
    return data

def calculate_aroon(data, period=25):
    data["Aroon_Up"] = ((period - data["High"].rolling(window=period).apply(lambda x: x.argmax())) / period) * 100
    data["Aroon_Down"] = ((period - data["Low"].rolling(window=period).apply(lambda x: x.argmin())) / period) * 100
    return data

def calculate_bull_bear_power(data, ema_period=13):
    ema = data["Close"].ewm(span=ema_period, adjust=False).mean()
    data["Bull_Power"] = data["High"] - ema
    data["Bear_Power"] = data["Low"] - ema
    return data

def calculate_ichimoku(data, short_window=9, medium_window=26, long_window=52, displacement=26):
    # Tenkan-Sen (Dönüş Çizgisi)
    data["Tenkan_Sen"] = (data["High"].rolling(window=short_window).max() + data["Low"].rolling(window=short_window).min()) / 2

    # Kijun-Sen (Standart Çizgi)
    data["Kijun_Sen"] = (data["High"].rolling(window=medium_window).max() + data["Low"].rolling(window=medium_window).min()) / 2

    # Senkou Span A (Önceki Span A)
    data["Senkou_Span_A"] = ((data["Tenkan_Sen"] + data["Kijun_Sen"]) / 2).shift(displacement)

    # Senkou Span B (Önceki Span B)
    data["Senkou_Span_B"] = ((data["High"].rolling(window=long_window).max() + data["Low"].rolling(window=long_window).min()) / 2).shift(displacement)

    return data

def calculate_hma(data, period=9):
    half_length = int(period / 2)
    sqrt_length = int(np.sqrt(period))

    wma_half = data["Close"].rolling(window=half_length).mean()
    wma_full = data["Close"].rolling(window=period).mean()
    hma = ((2 * wma_half) - wma_full).rolling(window=sqrt_length).mean()

    data["HMA"] = hma
    return data

def calculate_rsi(df, column='Close', period=14):
    delta = df[column].diff()
    gain = delta.where(delta > 0, 0)
    loss = -delta.where(delta < 0, 0)

    avg_gain = gain.rolling(window=period, min_periods=1).mean()
    avg_loss = loss.rolling(window=period, min_periods=1).mean()

    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    return rsi

# Stokastik Osilatör %K ve %D
def calculate_stochastic_oscillator(data, column='Close', period=14, smooth=3):
    lowest_low = data['Low'].rolling(window=period).min()
    highest_high = data['High'].rolling(window=period).max()
    data['Stoch_K'] = ((data[column] - lowest_low) / (highest_high - lowest_low + 1e-10)) * 100
    data['Stoch_D'] = data['Stoch_K'].rolling(window=smooth).mean()
    return data

# CCI (Emtia Kanal Endeksi)
def calculate_cci(data, period=20):
    tp = (data['High'] + data['Low'] + data['Close']) / 3
    sma = tp.rolling(window=period).mean()
    mean_dev = tp.rolling(window=period).apply(lambda x: np.mean(np.abs(x - np.mean(x))), raw=True)
    cci = (tp - sma) / (0.015 * mean_dev)
    return cci

def calculate_adx(data, period=14):
    # MultiIndex olup olmadığını kontrol et ve sütunları düzelt
    if isinstance(data.columns, pd.MultiIndex):
        data.columns = data.columns.droplevel(0)

    high = data["High"]
    low = data["Low"]
    close = data["Close"]

    high_diff = high.diff()
    low_diff = low.diff()

    plus_dm = pd.Series(np.where((high_diff > low_diff) & (high_diff > 0), high_diff, 0), index=data.index)
    minus_dm = pd.Series(np.where((low_diff > high_diff) & (low_diff > 0), low_diff, 0), index=data.index)

    tr1 = high - low
    tr2 = np.abs(high - close.shift(1))
    tr3 = np.abs(low - close.shift(1))
    tr = np.maximum.reduce([tr1, tr2, tr3])

    atr = pd.Series(tr, index=data.index).rolling(window=period).mean()
    plus_di = 100 * (plus_dm.rolling(window=period).mean() / (atr + 1e-10))
    minus_di = 100 * (minus_dm.rolling(window=period).mean() / (atr + 1e-10))

    dx = 100 * np.abs((plus_di - minus_di) / (plus_di + minus_di + 1e-10))
    adx = dx.rolling(window=period).mean()

    return adx

# Momentum
def calculate_momentum(data, column='Close', period=10):
    return data[column].diff(periods=period)

# MACD ve MACD Sinyal Çizgisi
def calculate_macd(data, column='Close', short_window=12, long_window=26, signal_window=9):
    short_ema = data[column].ewm(span=short_window, adjust=False).mean()
    long_ema = data[column].ewm(span=long_window, adjust=False).mean()
    macd = short_ema - long_ema
    signal = macd.ewm(span=signal_window, adjust=False).mean()
    return macd, signal

# Williams Yüzde Aralığı (Williams %R)
def calculate_williams_r(data, period=14):
    highest_high = data['High'].rolling(window=period).max()
    lowest_low = data['Low'].rolling(window=period).min()
    williams_r = -100 * (highest_high - data['Close']) / (highest_high - lowest_low + 1e-10)
    return williams_r

# Nihai Osilatör (Ultimate Oscillator)
def calculate_ultimate_oscillator(data, short=7, medium=14, long=28):
    bp = data['Close'] - np.minimum(data['Low'], data['Close'].shift(1))
    tr = np.maximum(data['High'], data['Close'].shift(1)) - np.minimum(data['Low'], data['Close'].shift(1))

    avg_bp_short = bp.rolling(window=short).sum()
    avg_tr_short = tr.rolling(window=short).sum()

    avg_bp_medium = bp.rolling(window=medium).sum()
    avg_tr_medium = tr.rolling(window=medium).sum()

    avg_bp_long = bp.rolling(window=long).sum()
    avg_tr_long = tr.rolling(window=long).sum()

    uo = 100 * ((4 * avg_bp_short / avg_tr_short) +
                (2 * avg_bp_medium / avg_tr_medium) +
                (1 * avg_bp_long / avg_tr_long)) / 7
    return uo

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


def calculate_indicators(data: pd.DataFrame) -> pd.DataFrame:
    """
    Verilen DataFrame üzerinde teknik analiz indikatörlerini hesaplar.
    - SMA (10, 20, 30, 50, 100, 200)
    - EMA (10, 20, 30, 50, 100, 200)
    - Bollinger Bantları (20 günlük SMA ve 2 Standart Sapma)
    Parametre:
    - data (pd.DataFrame): 'Close' sütunu içeren fiyat verileri

    Dönüş:
    - pd.DataFrame: Yeni hesaplanmış indikatörleri içeren DataFrame
    """
    if 'Close' not in data:
        raise ValueError("DataFrame'in 'Close' sütunu olmalıdır.")

    # Basit Hareketli Ortalamalar (SMA)
    for period in [10, 20, 30, 50, 100, 200]:
        data[f'SMA_{period}'] = data['Close'].rolling(window=period).mean()

    # Üstel Hareketli Ortalamalar (EMA)
    for period in [10, 20, 30, 50, 100, 200]:
        data[f'EMA_{period}'] = data['Close'].ewm(span=period, adjust=False).mean()

    # Bollinger Bands (20 SMA ve 2 Standart Sapma)
    data['20_SMA'] = data['Close'].rolling(window=20).mean()
    data['stddev'] = data['Close'].rolling(window=20).std()
    data['Upper_Band'] = data['20_SMA'] + (2 * data['stddev'])
    data['Lower_Band'] = data['20_SMA'] - (2 * data['stddev'])

    return data
def calculate_r1(data):
    return data["Close"] + (data["High"] - data["Low"]) * 0.275

def calculate_r2(data):
    return data["Close"] + (data["High"] - data["Low"]) * 0.55

def calculate_r3(data):
    return data["Close"] + (data["High"] - data["Low"]) * 1.0

def calculate_r4(data):
    return data["Close"] + (data["High"] - data["Low"]) * 1.1

# Destek Seviyeleri (Support Levels)
def calculate_s1(data):
    return data["Close"] - (data["High"] - data["Low"]) * 0.275

def calculate_s2(data):
    return data["Close"] - (data["High"] - data["Low"]) * 0.55

def calculate_s3(data):
    return data["Close"] - (data["High"] - data["Low"]) * 1.0

def calculate_s4(data):
    return data["Close"] - (data["High"] - data["Low"]) * 1.1

def calculate_donchian_channels(data, period=20):
    data["Upper_Donchian"] = data["High"].rolling(window=period).max()
    data["Lower_Donchian"] = data["Low"].rolling(window=period).min()
    data["Middle_Donchian"] = (data["Upper_Donchian"] + data["Lower_Donchian"]) / 2
    return data

def calculate_atr(data, period=14):
    data['H-L'] = data['High'] - data['Low']
    data['H-PC'] = abs(data['High'] - data['Close'].shift(1))
    data['L-PC'] = abs(data['Low'] - data['Close'].shift(1))
    data['TR'] = data[['H-L', 'H-PC', 'L-PC']].max(axis=1)
    data['ATR'] = data['TR'].rolling(window=period).mean()
    return data

def breakout_volatility_signal(data):
    data["Signal"] = "Neutral"

    # Breakout detection: Close price breaks above Donchian Upper Band
    data["Breakout"] = "Weak"
    data.loc[data["Close"] > data["Upper_Donchian"], "Breakout"] = "Strong"

    # Trend Strength: ADX > 25
    data["Trend"] = "Weak"
    data.loc[data["ADX_14"] > 25, "Trend"] = "Strong"

    # Volatility Strength: ATR > rolling mean
    atr_mean = data["ATR"].rolling(window=20).mean()
    data["Volatility"] = "Low"
    data.loc[data["ATR"] > atr_mean, "Volatility"] = "High"

    # Buy Signal: All conditions met
    data.loc[
        (data["Breakout"] == "Strong") &
        (data["Trend"] == "Strong") &
        (data["Volatility"] == "High"),
        "Signal"
    ] = "Buy"

    return data

def bill_williams_signal(data):
    data["Signal"] = "Neutral"

    # Buy: Alligator is bullish, fractal breakout above, UO is strong
    data.loc[
        (data["Senkou_Span_A"] > data["Senkou_Span_B"]) &
        (data["Fractals"] > data["Close"]) &
        (data["UO"] > 50),
        "Signal"
    ] = "Buy"

    # Sell: Alligator is bearish, fractal breakdown, UO is weak
    data.loc[
        (data["Senkou_Span_A"] < data["Senkou_Span_B"]) &
        (data["Fractals"] < data["Close"]) &
        (data["UO"] < 50),
        "Signal"
    ] = "Sell"

    return data


def pivot_macd_heikin_signal(data):
    data["Signal"] = "Neutral"

    # Buy: Price above pivot + MACD crossover upwards
    data.loc[
        (data["Close"] > data["Pivot"]) &
        (data["MACD"] > data["MACD_Signal"]),
        "Signal"
    ] = "Buy"

    # Sell: Price below S1 + MACD crossover downwards
    data.loc[
        (data["Close"] < data["S1"]) &
        (data["MACD"] < data["MACD_Signal"]),
        "Signal"
    ] = "Sell"

    return data