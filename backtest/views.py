from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json
import traceback
import pandas as pd


from .strategy import build_custom_strategy
from django.http import HttpResponse
from .utils import render_strategy_module
import os
import importlib.util
import uuid
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.core.files.storage import default_storage
from backtesting import Backtest
import pandas as pd
import yfinance as yf
from .strategy import build_custom_strategy

import os
import uuid
import traceback
import importlib.util

from django.shortcuts import render
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile

import pandas as pd
import yfinance as yf
from backtesting import Backtest

from .strategy import build_custom_strategy
from .utils import render_strategy_module


def home(request):
    return render(request, "backtest.html")

@csrf_exempt
def run_backtest(request):
    if request.method != "POST":
        return JsonResponse({
            "error":  "Yalnızca POST kabul edilir",
            "stats":  None,
            "trades": 0
        }, status=405)

    try:
        body         = json.loads(request.body)
        symbol       = body.get("symbol", "EURUSD=X")    # frontend’den seçilen varlık
        strategy_def = body["strategy"]
        interval     = body.get("interval", "1d")        # "1d", "1h" veya "1m"

        # interval'e uygun çekme periyodu
        if interval == "1d":
            period = "20y"
        elif interval == "1h":
            period = "730d"
        elif interval == "1m":
            period = "7d"
        else:
            period = "1y"

        # Veri çek
        df = yf.download(
            tickers     = symbol,
            period      = period,
            interval    = interval,
            auto_adjust = True,   # uyarıyı kapatmak için
            progress    = False
        )

        # DataFrame boşsa hata
        if df.empty:
            return JsonResponse({
                "error":  "Veri çekilemedi veya dönen DataFrame boş.",
                "stats":  None,
                "trades": 0
            }, status=400)

        # Eğer MultiIndex columns varsa düzleştir
        if df.columns.nlevels > 1:
            df.columns = df.columns.droplevel(0)

        # Sütunları tam olarak yeniden adlandır
        df.columns = ["Open", "High", "Low", "Close", "Volume"]

        # Zaman index'i datetime olsun
        df.index = pd.to_datetime(df.index)

        # Sadece OHLCV al, boş satırları at
        df = df[["Open", "High", "Low", "Close", "Volume"]].dropna()

        # Strateji oluştur ve backtest çalıştır
        CustomStrategy = build_custom_strategy(strategy_def)
        bt = Backtest(df, CustomStrategy, cash=10_000, commission=0.001)
        stats = bt.run()

        # Nan/inf → string, diğerleri → float
        full_stats = {
            k: float(v) if isinstance(v, (int, float)) and not pd.isna(v) else str(v)
            for k, v in stats.items()
            if not k.startswith("_")
        }
        trades_count = stats["_trades"].shape[0]

        # Başarılı dönüş
        return JsonResponse({
            "error":  None,
            "stats":  full_stats,
            "trades": trades_count
        })

    except Exception as e:
        # Konsola tam traceback'i bas
        traceback.print_exc()

        # Hata durumunda da aynı schema'yı döndür
        return JsonResponse({
            "error":  str(e),
            "stats":  None,
            "trades": 0
        }, status=400)
    def run_backtest(request):
        if request.method != "POST":
            return JsonResponse({
                "error":  "Yalnızca POST kabul edilir",
                "stats":  None,
                "trades": 0
            }, status=405)

    try:
        body         = json.loads(request.body)
        symbol       = body.get("symbol", "EURUSD=X")    # frontend’den seçilen varlık
        strategy_def = body["strategy"]
        interval     = body.get("interval", "1d")        # "1d", "1h" veya "1m"

        # interval'e uygun çekme periyodu
        if interval == "1d":
            period = "20y"
        elif interval == "1h":
            period = "730d"
        elif interval == "1m":
            period = "7d"
        else:
            period = "1y"

        # Veri çek
        df = yf.download(
            tickers     = symbol,
            period      = period,
            interval    = interval,
            auto_adjust = True,   # uyarıyı kapatmak için
            progress    = False
        )

        # DataFrame boşsa hata
        if df.empty:
            return JsonResponse({
                "error":  "Veri çekilemedi veya dönen DataFrame boş.",
                "stats":  None,
                "trades": 0
            }, status=400)

        # Eğer MultiIndex columns varsa düzleştir
        if df.columns.nlevels > 1:
            df.columns = df.columns.droplevel(0)

        # Sütunları tam olarak yeniden adlandır
        df.columns = ["Open", "High", "Low", "Close", "Volume"]

        # Zaman index'i datetime olsun
        df.index = pd.to_datetime(df.index)

        # Sadece OHLCV al, boş satırları at
        df = df[["Open", "High", "Low", "Close", "Volume"]].dropna()

        # Strateji oluştur ve backtest çalıştır
        CustomStrategy = build_custom_strategy(strategy_def)
        bt = Backtest(df, CustomStrategy, cash=10_000, commission=0.001)
        stats = bt.run()

        # Nan/inf → string, diğerleri → float
        full_stats = {
            k: float(v) if isinstance(v, (int, float)) and not pd.isna(v) else str(v)
            for k, v in stats.items()
            if not k.startswith("_")
        }
        trades_count = stats["_trades"].shape[0]

        # Başarılı dönüş
        return JsonResponse({
            "error":  None,
            "stats":  full_stats,
            "trades": trades_count
        })

    except Exception as e:
        # Konsola tam traceback'i bas
        traceback.print_exc()

        # Hata durumunda da aynı schema'yı döndür
        return JsonResponse({
            "error":  str(e),
            "stats":  None,
            "trades": 0
        }, status=400)
@csrf_exempt
def export_strategy(request):
    """
    Frontend’den gelen { strategy, symbol, interval } bilgilerini
    kullanarak bir .py modülü oluşturur ve attachment olarak döner.
    """
    if request.method != "POST":
        return JsonResponse({"error": "Yalnızca POST kabul edilir"}, status=405)

    try:
        body        = json.loads(request.body)
        strategy_def= body.get("strategy", {})
        # route’dan da alabiliriz, ama util içinde gömdük
        module_code = render_strategy_module(strategy_def,
                                             symbol=body.get("symbol", "EURUSD=X"),
                                             interval=body.get("interval", "1d"))

        resp = HttpResponse(module_code, content_type="text/x-python")
        resp['Content-Disposition'] = 'attachment; filename="custom_strategy.py"'
        return resp

    except Exception as e:
        traceback.print_exc()
        return JsonResponse({"error": str(e)}, status=400)
@csrf_exempt
def upload_and_run(request):
    if request.method != "POST":
        return JsonResponse({
            "error": "Yalnızca POST kabul edilir",
            "stats": None,
            "trades": 0,
            "strategy": None,
        }, status=405)

    try:
        # 1) POST formData’dan istediklerimizi alıyoruz
        symbol   = request.POST.get("symbol", "EURUSD=X")
        interval = request.POST.get("interval", "1d")
        uploaded = request.FILES.get("file")
        if not uploaded:
            raise ValueError("Strateji dosyası bulunamadı (file alanı).")

        # 2) Geçici, güvenli bir dosya adı ile kaydet
        tmp_dir  = "temp_strategies"
        os.makedirs(os.path.join(default_storage.location, tmp_dir), exist_ok=True)
        filename = f"{uuid.uuid4().hex}_{uploaded.name}"
        rel_path = os.path.join(tmp_dir, filename)
        saved_path = default_storage.save(rel_path, ContentFile(uploaded.read()))
        full_path  = default_storage.path(saved_path)

        # 3) Dinamik olarak import et
        spec   = importlib.util.spec_from_file_location("user_mod", full_path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        # 4) strategy_def ve CustomStrategy’i çek
        if not hasattr(module, "strategy_def"):
            raise ValueError("Yüklenen dosyada `strategy_def` bulunamadı.")
        strategy_def = module.strategy_def

        if not hasattr(module, "CustomStrategy"):
            # fallback: build_custom_strategy ile
            CustomStrategy = build_custom_strategy(strategy_def)
        else:
            CustomStrategy = module.CustomStrategy

        # 5) Veri çek & backtest
        if interval == "1d":
            period = "20y"
        elif interval == "1h":
            period = "730d"
        elif interval == "1m":
            period = "7d"
        else:
            period = "1y"

        df = yf.download(
            tickers     = symbol,
            period      = period,
            interval    = interval,
            auto_adjust = True,
            progress    = False
        )
        if df.empty:
            raise ValueError("Veri çekilemedi veya dönen DataFrame boş.")

        if df.columns.nlevels > 1:
            df.columns = df.columns.droplevel(0)
        df.columns = ["Open", "High", "Low", "Close", "Volume"]
        df.index   = pd.to_datetime(df.index)
        df = df[["Open", "High", "Low", "Close", "Volume"]].dropna()

        bt    = Backtest(df, CustomStrategy, cash=10_000, commission=0.001)
        stats = bt.run()

        # JSON’a uygunlaştır
        full_stats = {
            k: float(v) if isinstance(v, (int, float)) and not pd.isna(v) else str(v)
            for k, v in stats.items() if not k.startswith("_")
        }
        trades_count = stats["_trades"].shape[0]

        # Geçici dosyayı sil
        default_storage.delete(saved_path)

        return JsonResponse({
            "error":    None,
            "stats":    full_stats,
            "trades":   trades_count,
            "strategy": strategy_def,       # frontend için dönüyoruz
        })

    except Exception as e:
        traceback.print_exc()
        # temizle varsa temp dosya
        try: default_storage.delete(rel_path)
        except: pass
        return JsonResponse({
            "error":    str(e),
            "stats":    None,
            "trades":   0,
            "strategy": None,
        }, status=400)