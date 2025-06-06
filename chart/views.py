# chart/views.py

from django.shortcuts import render
from django.http import JsonResponse
import yfinance as yf
import pandas as pd
import traceback
# chart/views.py

from django.shortcuts import render
from django.http import JsonResponse
import yfinance as yf
import pandas as pd
import traceback

def index(request):
    return render(request, 'chart/index.html')



def index(request):
    return render(request, 'chart/index.html')

def chart_data(request):
    symbol   = request.GET.get('symbol', 'EURUSD=X')
    interval = request.GET.get('interval', '1h')
    period   = request.GET.get('period', '100d')

    try:
        # 1) Veriyi çek
        df = yf.download(
            tickers     = symbol,
            period      = period,
            interval    = interval,
            auto_adjust = True,
            progress    = False,
        )

        # 2) Eğer MultiIndex columns varsa ilk seviyeyi kaldır
        if hasattr(df.columns, 'nlevels') and df.columns.nlevels > 1:
            df.columns = df.columns.droplevel(0)

        # 3) Tam olarak 5 sütun bekliyoruz; sütun sayısını kontrol et
        if len(df.columns) < 5:
            raise ValueError(f"Beklenen 5 sütun var ama sadece {len(df.columns)} tane: {list(df.columns)}")

        # 4) İlk 5 sütuna odaklan ve yeniden adlandır
        df = df.iloc[:, :5]
        df.columns = ["Open", "High", "Low", "Close", "Volume"]

        # 5) Zaman index’ini datetime’a çevir ve boş satırları at
        df.index = pd.to_datetime(df.index)
        df = df.dropna(subset=["Open","High","Low","Close"])

        # 6) JSON için veriyi hazırlayalım
        out = []
        for idx, row in df.iterrows():
            out.append({
                "time":  idx.strftime('%Y-%m-%dT%H:%M:%S'),
                "open":  float(row.Open),
                "high":  float(row.High),
                "low":   float(row.Low),
                "close": float(row.Close),
            })

        return JsonResponse(out, safe=False)

    except Exception as e:
        # Hata detayını hem konsola basalım hem de client’a dönelim
        traceback.print_exc()
        return JsonResponse({"error": str(e)}, status=500)

