import os
from datetime import date

import numpy as np
import pandas as pd
from dotenv import load_dotenv
from evds import evdsAPI
from supabase import create_client

load_dotenv()

#EVDS anahtarini .env'den okuyoruz, yoksa acik bir hata mesajiyla durduruyoruz
api_key = os.environ.get("EVDS_API_KEY")
if not api_key:
    raise SystemExit(
        "EVDS_API_KEY bulunamadı. Proje kökünde bir .env dosyası oluşturup "
        "içine EVDS_API_KEY=... satırını ekleyin (bkz. .env.example)."
    )

#supabase_service_key kullaniyoruz (anon degil) cunku bu script veri YAZIYOR,
#service_key ise sadece burada, tarayiciya hic gitmiyor
supabase_url = os.environ.get("SUPABASE_URL")
supabase_service_key = os.environ.get("SUPABASE_SERVICE_KEY")
if not supabase_url or not supabase_service_key:
    raise SystemExit(
        "SUPABASE_URL veya SUPABASE_SERVICE_KEY bulunamadı. .env dosyanızı kontrol edin "
        "(bkz. .env.example)."
    )

evds = evdsAPI(api_key)
supabase = create_client(supabase_url, supabase_service_key)

def fetch_and_store_fixed_series():
    #panelden ("EVDS Verileri" sayfasindaki "Tümünü Getir" butonu) veya
    #terminalden (python3 evds_data.py) cagrilabilen asil fonksiyon.
    #Sabit seti (USD/EUR gunluk, altin/TUFE/ITO aylik) EVDS'ten cekip Supabase'e yazar.

    #her calistirildiginda bugune kadar olan veriyi ceksin diye tarihi sabit yazmiyoruz
    enddate = date.today().strftime("%d-%m-%Y")

    #günlük usd ve euro---
    daily_series = [
        'TP.DK.USD.A.YTL',   # USD alıs
        'TP.DK.USD.S.YTL',   # USD satıs
        'TP.DK.EUR.A.YTL',   # EUR alıs
        'TP.DK.EUR.S.YTL',   # EUR satıs
    ]

    daily_df = evds.get_data(
        daily_series,
        startdate="01-01-2024",
        enddate=enddate,
        frequency=1
    ) #her gunun kurunu alması icin frekans 1

    # altın, tüfe, ito verileri aylık
    monthly_series = [
        'TP.MK.KUL.YTL',        # kulce altın (tl/gram)
        'TP.TUKFIY2025.GENEL',  # TÜFE genel endeks
        'TP.FG.IST1.23',        # İTO genel endeks
    ]

    monthly_df = evds.get_data(
        monthly_series,
        startdate="01-01-2024",
        enddate=enddate,
        frequency=5
    )

    # sutun adları duzenleme (Supabase tablo kolon adlarıyla eslessin diye)
    daily_df = daily_df.rename(columns={
        'TP_DK_USD_A_YTL': 'usd_alis',
        'TP_DK_USD_S_YTL': 'usd_satis',
        'TP_DK_EUR_A_YTL': 'eur_alis',
        'TP_DK_EUR_S_YTL': 'eur_satis',
    })

    monthly_df = monthly_df.rename(columns={
        'TP_MK_KUL_YTL': 'altin',
        'TP_TUKFIY2025_GENEL': 'tufe',
        'TP_FG_IST1_23': 'ito',
    })

    # gunluk veriyi Supabase'e yazma
    daily_df = daily_df.dropna(subset=['usd_alis', 'usd_satis', 'eur_alis', 'eur_satis'], how='all')  #hafta sonu gibi tamamen bos satirlari at
    daily_df['tarih'] = pd.to_datetime(daily_df['Tarih'], dayfirst=True).dt.strftime('%Y-%m-%d')  #Supabase'in "date" kolonu icin GG-AA-YYYY yerine YYYY-AA-GG formatina cevir
    daily_df = daily_df[['tarih', 'usd_alis', 'usd_satis', 'eur_alis', 'eur_satis']]  #sadece Supabase tablosundaki kolonlari birak
    daily_df = daily_df.replace({np.nan: None})  #pandas'in NaN'ini JSON'un anladigi None'a cevir
    daily_records = daily_df.to_dict(orient='records')  #DataFrame'i, her satiri bir sozluk olan bir listeye cevir
    supabase.table('kur_gunluk').upsert(daily_records).execute()  #upsert: varsa uzerine yaz, yoksa ekle

    # aylik veriyi Supabase'e yazma
    # dikkat: how='all' kullaniyoruz cunku bazi aylarda sadece altin gecikmis
    # olabiliyor, tufe/ito o ay icin zaten mevcut olabilir - subset=['altin'] ile
    # dropna yapsaydik o aya ait gercek tufe/ito verisini de kaybederdik
    monthly_df = monthly_df.dropna(subset=['altin', 'tufe', 'ito'], how='all')
    monthly_df = monthly_df.rename(columns={'Tarih': 'donem'})
    monthly_df = monthly_df[['donem', 'altin', 'tufe', 'ito']]
    monthly_df = monthly_df.replace({np.nan: None})
    monthly_records = monthly_df.to_dict(orient='records')
    supabase.table('gosterge_aylik').upsert(monthly_records).execute()

    return {"gunluk_kayit": len(daily_records), "aylik_kayit": len(monthly_records)}

if __name__ == "__main__":
    sonuc = fetch_and_store_fixed_series()
    print(f"{sonuc['gunluk_kayit']} günlük kayıt ve {sonuc['aylik_kayit']} aylık kayıt Supabase'e yazıldı.")
