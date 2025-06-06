from django.core.management.base import BaseCommand
import yfinance as yf
import json
from pathlib import Path

class Command(BaseCommand):
    help = 'Fetch EURUSD data and dump to JSON'

    def handle(self, *args, **options):
        data = yf.download("EURUSD=X", interval="1h", period="7d").reset_index()
        data['time'] = data['Datetime'].dt.strftime('%Y-%m-%dT%H:%M:%S')
        records = []
        for row in data.itertuples():
            records.append({
                'time': row.time,
                'open': row.Open,
                'high': row.High,
                'low': row.Low,
                'close': row.Close
            })
        out_path = Path('chart/static/chart/chart_data.json')
        out_path.write_text(json.dumps(records))
        self.stdout.write(self.style.SUCCESS('chart_data.json oluşturuldu'))
