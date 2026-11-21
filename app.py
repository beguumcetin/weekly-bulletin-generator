import os

import numpy as np  #degisim yuzdesi hesaplarken bos (NaN) degerleri None'a cevirmek icin
import pandas as pd  #supabase'ten gelen veriyi tabloya (DataFrame) cevirip gruplama/siralama yapmak icin
from dotenv import load_dotenv  #.env dosyasini okumak icin
from evds import evdsAPI  #EVDS apisine baglanmak icin
from flask import Flask, Response, jsonify, request, send_from_directory  #web sunucusu ve istek/yanit araclari
from google import genai  #gemini apiyi baglanti testinde cagirmak icin
from supabase import create_client  #supabase veritabanina baglanmak icin

#generate_bulletin.py dosyasindan hazir fonksiyonlari ve sabitleri iceri aliyoruz,
#boylece bulten uretme/kaydetme/config okuma mantigini burada tekrar yazmiyoruz
from generate_bulletin import (
    generate_bulletin,
    save_bulletin,
    list_bulletins,
    load_bulletin,
    load_ai_config,
    save_ai_config,
    load_style_reference,
    STYLE_REFERENCE_PATH,
    GEMINI_API_KEY,
)
from export_bulletin import to_pdf, to_docx  #bulteni PDF/Word dosyasina cevirmek icin
from evds_data import fetch_and_store_fixed_series  #sabit seriyi (USD/EUR/altin/TUFE/ITO) tek celeriyle guncellemek icin

load_dotenv()

#gerekli anahtarlari .env'den okuyoruz, biri bile eksikse sunucuyu hic baslatmiyoruz
evds_api_key = os.environ.get("EVDS_API_KEY")
supabase_url = os.environ.get("SUPABASE_URL")
supabase_service_key = os.environ.get("SUPABASE_SERVICE_KEY")

if not evds_api_key or not supabase_url or not supabase_service_key:
    raise SystemExit(
        "EVDS_API_KEY, SUPABASE_URL veya SUPABASE_SERVICE_KEY bulunamadı. "
        ".env dosyanızı kontrol edin (bkz. .env.example)."
    )

evds = evdsAPI(evds_api_key)
#burada service_key kullaniyoruz (anon degil) cunku bu backend, veri YAZMA yetkisine
#ihtiyac duyuyor - service_key sadece burada, tarayiciya hic gonderilmiyor
supabase = create_client(supabase_url, supabase_service_key)

#static_folder="html" diyerek html/ klasorundeki tum dosyalari (index.html, assets/ vb.)
#otomatik olarak sunmasini sagliyoruz, static_url_path="" ile de "/evds-verileri.html" gibi
#dogrudan kok yoldan erisilebiliyor (normalde "/static/evds-verileri.html" olurdu)
app = Flask(__name__, static_folder="html", static_url_path="")


@app.route("/")
def home_page():
    #"/" adresine gelen istekte index.html'i gonder
    return send_from_directory(app.static_folder, "index.html")


@app.route("/api/sabit-seri-guncelle", methods=["POST"])
def update_fixed_series():
    #evds-verileri.html'deki "Tümünü Getir" butonu: sabit seti (USD/EUR gunluk,
    #altin/TUFE/ITO aylik) EVDS'ten cekip Supabase'e yazan fonksiyonu tek celeriyle calistirir
    try:
        sonuc = fetch_and_store_fixed_series()
    except Exception as error:
        return jsonify({"hata": f"Veri güncellenemedi: {error}"}), 400

    return jsonify(sonuc)


@app.route("/api/seri-getir", methods=["POST"])
def fetch_series():
    #evds-verileri.html'deki "Özel Seri Sorgulama" formundan gelen JSON veriyi okuyoruz
    body = request.get_json(silent=True) or {}
    series_code = body.get("seri_kodu")
    start_date = body.get("baslangic_tarihi")
    end_date = body.get("bitis_tarihi")
    frequency = body.get("frekans")

    if not series_code or not start_date or not end_date or not frequency:
        return jsonify({
            "hata": "seri_kodu, baslangic_tarihi, bitis_tarihi ve frekans alanlarının tümü zorunludur."
        }), 400

    try:
        df = evds.get_data(
            [series_code],
            startdate=start_date,
            enddate=end_date,
            frequency=int(frequency),
        )
    except Exception as error:
        #kullanici yanlis/gecersiz bir seri kodu girerse evds kutuphanesi hata firlatiyor,
        #bunu yakalayip anlasilir bir mesajla tarayiciya geri donduruyoruz
        return jsonify({"hata": f"EVDS'ten veri çekilemedi: {error}"}), 400

    #evds kutuphanesi kolon adini seri kodundaki noktalari alt cizgiyle degistirerek olusturuyor
    #(orn. "TP.DK.USD.A.YTL" -> "TP_DK_USD_A_YTL"), bu yuzden ayni donusumu biz de yapiyoruz
    value_column = series_code.replace(".", "_")
    if value_column not in df.columns:
        return jsonify({"hata": f"'{series_code}' için veri bulunamadı, seri kodunu kontrol edin."}), 400

    df = df.rename(columns={value_column: "deger", "Tarih": "tarih"})
    df = df.dropna(subset=["deger"])  #veri olmayan (bos) satirlari at

    #supabase'e yazmadan once DataFrame'i, her satiri bir sozluk olan bir listeye ceviriyoruz
    records = [
        {"seri_kodu": series_code, "tarih": str(row["tarih"]), "deger": float(row["deger"])}
        for row in df.to_dict(orient="records")
    ]

    if records:
        #upsert: ayni (seri_kodu, tarih) ciftinden zaten varsa uzerine yazar, yoksa yeni satir ekler
        supabase.table("evds_seri_verileri").upsert(records).execute()

    return jsonify({"kayit_sayisi": len(records), "veri": records})


@app.route("/api/bulten-olustur", methods=["POST"])
def generate_bulletin_endpoint():
    #generate_bulletin.py'daki fonksiyonlari cagirip bulteni uretiyor ve dosyaya kaydediyoruz
    try:
        content = generate_bulletin()
        file_path = save_bulletin(content)
    except Exception as error:
        return jsonify({"hata": f"Bülten oluşturulamadı: {error}"}), 400

    return jsonify({"icerik": content, "dosya": file_path, "dosya_adi": os.path.basename(file_path)})


@app.route("/api/bultenler", methods=["GET"])
def list_bulletins_endpoint():
    #Bulten Gecmisi sayfasi, tum kayitli bultenlerin listesini burada gorur
    return jsonify({"bultenler": list_bulletins()})


@app.route("/api/bultenler/<file_name>/pdf", methods=["GET"])
def bulletin_pdf_endpoint(file_name):
    bulletin = load_bulletin(file_name)
    if bulletin is None:
        return jsonify({"hata": "Bülten bulunamadı."}), 404

    pdf_bytes = to_pdf(bulletin["icerik"])
    return Response(
        pdf_bytes,
        mimetype="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{bulletin["tarih"]}-bulten.pdf"'},
    )


@app.route("/api/bultenler/<file_name>/docx", methods=["GET"])
def bulletin_docx_endpoint(file_name):
    bulletin = load_bulletin(file_name)
    if bulletin is None:
        return jsonify({"hata": "Bülten bulunamadı."}), 404

    docx_bytes = to_docx(bulletin["icerik"])
    return Response(
        docx_bytes,
        mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f'attachment; filename="{bulletin["tarih"]}-bulten.docx"'},
    )


@app.route("/api/ai-konfigurasyon", methods=["GET"])
def get_ai_config():
    #ai-konfigurasyon.html sayfasi acilinca mevcut ayarlari (model, temperature, sistem talimati)
    #ve uslup referans metnini bu endpoint'ten cekip formu dolduruyor
    config = load_ai_config()
    config["uslup_referansi"] = load_style_reference()
    return jsonify(config)


@app.route("/api/ai-konfigurasyon", methods=["POST"])
def save_ai_config_endpoint():
    #"Tümünü Kaydet" butonuna basilinca panel buraya yeni ayarlari gonderiyor
    body = request.get_json(silent=True) or {}

    model = body.get("model")
    temperature = body.get("temperature")
    system_instruction = body.get("sistem_talimati")
    style_reference = body.get("uslup_referansi")

    if not model or temperature is None or not system_instruction:
        return jsonify({
            "hata": "model, temperature ve sistem_talimati alanlarının tümü zorunludur."
        }), 400

    #model/temperature/sistem talimatini ai_config.json dosyasina yaziyoruz
    save_ai_config({
        "model": model,
        "temperature": float(temperature),
        "sistem_talimati": system_instruction,
    })

    #uslup referans metni ayri bir dosyada (style_samples.txt) tutuldugu icin
    #onu da ayrica, gonderildiyse guncelliyoruz
    if style_reference is not None:
        with open(STYLE_REFERENCE_PATH, "w", encoding="utf-8") as f:
            f.write(style_reference)

    return jsonify({"basarili": True})


#database-verileri.html sayfasindan hangi Supabase tablolarina erisilebilecegini
#burada beyaz listeye (whitelist) aliyoruz - kullanicinin URL'den keyfi bir tablo adi
#yazip baska tablolara erismesini engellemek icin. Deger kismi, o tabloyu hangi
#kolona gore siralayacagimizi belirtiyor (kur_gunluk->tarih, gosterge_aylik->donem gibi)
ALLOWED_TABLES = {
    "kur_gunluk": "tarih",
    "gosterge_aylik": "donem",
    "evds_seri_verileri": "tarih",
}


@app.route("/api/db/veri", methods=["GET"])
def get_db_data():
    #orn: /api/db/veri?tablo=kur_gunluk seklinde cagriliyor
    table = request.args.get("tablo")
    if table not in ALLOWED_TABLES:
        return jsonify({"hata": "Geçersiz tablo adı."}), 400

    sort_column = ALLOWED_TABLES[table]
    #en yeniden en eskiye (desc) siralayip son 100 satiri getiriyoruz
    response = (
        supabase.table(table)
        .select("*")
        .order(sort_column, desc=True)
        .limit(100)
        .execute()
    )
    data = response.data

    if table == "evds_seri_verileri" and data:
        #bu tabloda birden fazla farkli seri karisik halde duruyor, okunakli olmasi icin
        #once seri koduna gore grupluyoruz, sonra her serinin kendi icinde bir onceki
        #degere gore yuzde degisimini hesapliyoruz
        df = pd.DataFrame(data)
        # tarih format frekansa gore degisiyor (gunluk="GG-AA-YYYY", aylik="YYYY-A" vb.)
        # bu yuzden esnek (format="mixed") tarih ayrıstırma kullanıyoruz
        df["_sira"] = pd.to_datetime(df["tarih"], dayfirst=True, format="mixed", errors="coerce")
        df = df.sort_values(["seri_kodu", "_sira"])  #once eskiden yeniye sirala ki pct_change dogru hesaplansin
        df["degisim_yuzde"] = df.groupby("seri_kodu")["deger"].pct_change() * 100
        df["degisim_yuzde"] = df["degisim_yuzde"].round(2)
        df = df.sort_values(["seri_kodu", "_sira"], ascending=[True, False])  #goruntuleme icin yeniden eskiye cevir
        df = df.drop(columns="_sira").replace({np.nan: None})  #yardimci kolonu at, NaN'lari JSON uyumlu None yap
        data = df.to_dict(orient="records")

    return jsonify({"veri": data})


@app.route("/api/ai-baglanti-testi", methods=["POST"])
def test_ai_connection():
    #ai-konfigurasyon.html'deki "Bağlantıyı Test Et" butonu: Gemini API'ye kucuk bir
    #istek atip cevap alabiliyor muyuz diye kontrol ediyoruz
    try:
        config = load_ai_config()
        client = genai.Client(api_key=GEMINI_API_KEY)
        response = client.models.generate_content(model=config["model"], contents="sadece \"tamam\" yaz")
    except Exception as error:
        return jsonify({"basarili": False, "hata": str(error)}), 400

    return jsonify({"basarili": True, "yanit": response.text})


if __name__ == "__main__":
    #debug=True: kod degistiginde sunucu otomatik yeniden baslar, hata olursa detayli gosterir
    app.run(debug=True, port=5000)
