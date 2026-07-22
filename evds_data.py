import os
from datetime import date

from dotenv import load_dotenv
from evds import evdsAPI
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font

load_dotenv()

api_key = os.environ.get("EVDS_API_KEY")
if not api_key:
    raise SystemExit(
        "EVDS_API_KEY bulunamadı. Proje kökünde bir .env dosyası oluşturup "
        "içine EVDS_API_KEY=... satırını ekleyin (bkz. .env.example)."
    )

evds = evdsAPI(api_key)

enddate = date.today().strftime("%d-%m-%Y")

#günlük usd ve euro---
gunluk_seriler = [
    'TP.DK.USD.A.YTL',   # USD alıs
    'TP.DK.USD.S.YTL',   # USD satıs
    'TP.DK.EUR.A.YTL',   # EUR alıs
    'TP.DK.EUR.S.YTL',   # EUR satıs
]

df_gunluk = evds.get_data(
    gunluk_seriler,
    startdate="01-01-2024",
    enddate=enddate,
    frequency=1
) #her gunun kurunu alması icin frekans 1

# altın, tüfe, ito verileri aylık
aylik_seriler = [
    'TP.MK.KUL.YTL',        # kulce altın (tl/gram)
    'TP.TUKFIY2025.GENEL',  # TÜFE genel endeks
    'TP.FG.IST1.23',        # İTO genel endeks
]

df_aylik = evds.get_data(
    aylik_seriler,
    startdate="01-01-2024",
    enddate=enddate,
    frequency=5
)

# sutun adları duzenleme
df_gunluk = df_gunluk.rename(columns={
    'TP_DK_USD_A_YTL': 'USD Alış',
    'TP_DK_USD_S_YTL': 'USD Satış',
    'TP_DK_EUR_A_YTL': 'EUR Alış',
    'TP_DK_EUR_S_YTL': 'EUR Satış',
})

df_aylik = df_aylik.rename(columns={
    'TP_MK_KUL_YTL': 'Külçe Altın (TL/Gram)',
    'TP_TUKFIY2025_GENEL': 'TÜFE Genel Endeks',
    'TP_FG_IST1_23': 'İTO Genel Endeks',
})

script_dir = os.path.dirname(os.path.abspath(__file__))
excel_yolu = os.path.join(script_dir, "evds_verileri.xlsx")

with pd.ExcelWriter(excel_yolu, engine='openpyxl') as writer:
    df_gunluk.to_excel(writer, sheet_name='Kur (Günlük)', index=False)
    df_aylik.to_excel(writer, sheet_name='Altın ve Enflasyon (Aylık)', index=False)

# baslık kalın, sutun genislikleri ayarlı olması icin
wb = load_workbook(excel_yolu)

for ws in wb.worksheets:
    for hucre in ws[1]:
        hucre.font = Font(bold=True)

    for sutun in ws.columns:
        en_uzun = max(len(str(hucre.value)) for hucre in sutun)
        sutun_harfi = sutun[0].column_letter
        ws.column_dimensions[sutun_harfi].width = en_uzun + 2

wb.save(excel_yolu)
