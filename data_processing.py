import os

import pandas as pd

script_dir = os.path.dirname(os.path.abspath(__file__))
excel_path = os.path.join(script_dir, "evds_verileri.xlsx")

def percent_change(old,new):
    if pd.isna(old):
        return None
    if pd.isna(new):
        return None
    if old == 0: #zero division error olmasın diye
        return None
    return (new-old)/old*100

def weekly_change(df, column, days_back=7):
    df = df.dropna(subset=[column]) #hafta sonu gibi boş satırları temizliyor
    df = df.reset_index(drop=True) #indexleri düzeltiyoruz boş satırları sildikten sonra

    latest_row = df.iloc[-1] #temiz tablonun son satırı, en güncel veri
    latest_date = pd.to_datetime(latest_row["Tarih"], dayfirst=True) #stringten tarih verisine çeviriyo

    target_date = latest_date - pd.Timedelta(days=days_back) #en son tarihten 7 gün geriye git

    dates = pd.to_datetime(df["Tarih"], dayfirst=True) #tüm kolonu datetimea cevir
    earlier_rows = df[dates<=target_date] #geçen haftadan bu yana dolar %x arttı diyehbilmek için geçmiş haftanın verisini arıyoruz
    #bulamazsak (hafta snu gibi durumlarda) en yakın tarihe gidip ordan cekiyoruz

    if earlier_rows.empty: #veri setinin başındaysak yani yeterli veri yoksa none dondur diyoruz
        return None

    previous_row = earlier_rows.iloc[-1] #hedef tarihe en yakın olan satır
    previous_date = pd.to_datetime(previous_row["Tarih"], dayfirst=True) #datetime formatına cevirdik.

    change = percent_change(previous_row[column], latest_row[column])

    return{ #dict olusturuyoruz
        "column" : column,
        "latest_date" : latest_date.strftime("%d-%m-%Y"), #yazdırabilmek icin stringe ceviriyoruz
        "latest_value" : round(float(latest_row[column]), 4), 
        "previous_date" : previous_date.strftime("%d-%m-%Y"),
        "previous_value" : round(float(previous_row[column]), 4), #kur verilerini 4 basamaga yuvarşıyoruz
        "change_percent" : round(change, 2) if change is not None else None, #eger change doluysa yuvarla, değilse none kalsın
    }

def monthly_change(df, column):
    df = df.dropna(subset=[column])
    df = df.reset_index(drop=True)

    if len(df) < 2: #aylık hesaplama yaptıgımız icin en az 2 aylık veri olması gerektiginden boyle bir sınır konuldu
        return None
    
    latest_row = df.iloc[-1]
    previous_row = df.iloc[-2]

    change = percent_change(previous_row[column], latest_row[column])

    return {
        "column" : column,
        "latest_period" : latest_row["Tarih"],
        "latest_value" : round(float(latest_row[column]), 2),
        "previous_period" : previous_row["Tarih"],
        "previous_value" : round(float(previous_row[column]), 2),
        "change_percent" : round(change, 2) if change is not None else None,
    }


def weekly_summary():
    excel_file = pd.ExcelFile(excel_path)
    daily_df = excel_file.parse("Kur (Günlük)") #parse fonk belirtilen sheeti alıp dataframe cevirir
    monthly_df = excel_file.parse("Altın ve Enflasyon (Aylık)")

    summary = {
        "currency" : {
            "usd_buy": weekly_change(daily_df, "USD Alış"),
            "usd_sell": weekly_change(daily_df, "USD Satış"),
            "eur_buy": weekly_change(daily_df, "EUR Alış"),
            "eur_sell": weekly_change(daily_df, "EUR Satış"),
        },
        "monthly" : {
            "gold": monthly_change(monthly_df, "Külçe Altın (TL/Gram)"),
            "cpi": monthly_change(monthly_df, "TÜFE Genel Endeks"),
            "ito": monthly_change(monthly_df, "İTO Genel Endeks"),
        },
    }
    return summary

if __name__ =="__main__":
    import json
    print(json.dumps(weekly_summary(), ensure_ascii=False, indent=2)) #türkçe karakterleri bozmadan, girintili şekilde yazdır


