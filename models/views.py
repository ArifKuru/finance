import numpy as np
import pandas as pd
import tensorflow as tf
from tensorflow.keras.models import load_model
from tensorflow.keras import backend as K
from tensorflow.keras.layers import Layer
from sklearn.preprocessing import MinMaxScaler
from rest_framework.response import Response
from rest_framework.decorators import api_view

from currencies.models import Currency, CurrencyData
from indicators.views import apply_indicators_sequentially

# Attention Layer Tanımı
class AttentionLayer(Layer):
    def _init_(self, **kwargs):
        super(AttentionLayer, self)._init_(**kwargs)

    def build(self, input_shape):
        self.W = self.add_weight(name="att_weight",
                                 shape=(input_shape[-1], 1),
                                 initializer="glorot_uniform",
                                 trainable=True)
        self.b = self.add_weight(name="att_bias",
                                 shape=(input_shape[1], 1),
                                 initializer="zeros",
                                 trainable=True)
        super(AttentionLayer, self).build(input_shape)

    def call(self, x):
        e = K.tanh(K.dot(x, self.W) + self.b)
        e = K.squeeze(e, axis=-1)
        a = K.softmax(e)
        a = K.expand_dims(a, axis=-1)
        weighted_input = x * a
        output = K.sum(weighted_input, axis=1)
        return output

# Modeli yüklerken özel katmanı belirtmelisin
MODEL_PATH = "models/models/model_attention_eurusd_5T.h5"

custom_objects = {"AttentionLayer": AttentionLayer}  # Özel katmanları TensorFlow’a tanıt
model = load_model(MODEL_PATH, custom_objects=custom_objects, compile=False)

# Giriş verisini ölçeklendirme için scaler
scaler_X = MinMaxScaler(feature_range=(0, 1))
scaler_y = MinMaxScaler(feature_range=(0, 1))

def preprocess_input_data(df):
    """
    Gelen veriyi ölçeklendirip, LSTM modeline uygun hale getirir.

    """
    features = [
        "R1", "S1", "R2", "S2", "Low", "High", "R4", "S4", "HMA", "EMA_10",
        "PSAR", "Tenkan_Sen", "Lower_Donchian", "Upper_Donchian", "EMA_20",
        "EMA_50", "SMA_50", "EMA_200", "ATR", "MACD"
    ]
    data_scaled = scaler_X.transform(df[features])  # Veriyi ölçekle
    return np.array(data_scaled).reshape(1, df.shape[0], df.shape[1])  # Modelin beklediği şekle getir

def make_prediction(input_data):
    """
    Modelin tahmin yapması için fonksiyon.
    """
    processed_data = preprocess_input_data(input_data)
    prediction_scaled = model.predict(processed_data)
    prediction = scaler_y.inverse_transform(prediction_scaled)  # Orijinal değere dönüştür
    return prediction[0][0]  # Tek bir değer döndür


@api_view(['GET'])  # <-- Bunu eklediğine emin ol
def predict_view(request):
    symbol = request.GET.get('symbol')  # URL'den gelen symbol parametresini al
    if not symbol:
        return Response({"error": "Symbol parametresi gereklidir."}, status=400)

    try:
        currency = Currency.objects.get(symbol=symbol)  # Currency modelinden ilgili kaydı bul
    except Currency.DoesNotExist:
        return Response({"error": "Belirtilen symbol için kayıt bulunamadı."}, status=404)

        # En yeni 100 CurrencyData verisini çek
    currency_data = CurrencyData.objects.filter(currency=currency).order_by('-timestamp')[:200]

    if not currency_data:
        return Response({"error": "Bu symbol için yeterli veri yok."}, status=404)

    # JSON formatına çevirmek için gerekli alanları al
    data = [
        {
            "Timestamp": entry.timestamp,
            "Open": float(entry.open),
            "High": float(entry.high),
            "Low": float(entry.low),
            "Close": float(entry.close),
            "Volume": entry.volume,
        }
        for entry in currency_data
    ]
    df = pd.DataFrame(data)

    df = apply_indicators_sequentially(df)
    # generate_signals fonksiyonunu çağır

    result=make_prediction(df)
