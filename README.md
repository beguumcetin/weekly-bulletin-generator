# EVDS Haftalık Ekonomi Bülteni

TCMB'nin EVDS (Elektronik Veri Dağıtım Sistemi) API'sinden çekilen döviz kuru (USD/EUR), külçe altın, TÜFE ve İTO Genel Endeksi verilerini kullanarak, Google Gemini API ile tarafsız ve yorumsuz bir haftalık ekonomi bülteni üreten bir prototip.

## Nasıl çalışır

1. `evds_data.py` — EVDS API'sinden veriyi çeker, `evds_verileri.xlsx` dosyasına kaydeder.
2. `data_processing.py` — Excel'deki veriyi okuyup haftalık (döviz) ve aylık (altın, TÜFE, İTO) yüzdesel değişimleri hesaplar.
3. `generate_bulletin.py` — Hesaplanan verileri, tarafsızlığı zorunlu kılan bir sistem talimatıyla Gemini API'ye gönderip akıcı, haber ajansı diliyle yazılmış bir bülten üretir; sonucu `bultenler/` klasörüne tarihli bir Markdown dosyası olarak kaydeder.

## Kurulum

```bash
pip install -r requirements.txt
```

## API anahtarları

Proje iki API anahtarına ihtiyaç duyar:

- **EVDS_API_KEY** — [EVDS](https://evds2.tcmb.gov.tr/) üzerinden ücretsiz bir hesapla alınabilir.
- **GEMINI_API_KEY** — [Google AI Studio](https://aistudio.google.com/) üzerinden alınabilir.

Kurulum için:

```bash
cp .env.example .env
```

Sonra `.env` dosyasını açıp iki anahtarı da kendi değerlerinizle doldurun.

## Çalıştırma

```bash
python3 evds_data.py         # veriyi EVDS'ten çekip Excel'e kaydeder
python3 generate_bulletin.py # bülteni üretip bultenler/ klasörüne kaydeder
```

## Üslup referansı

`generate_bulletin.py`, bültenin yazım tarzını (cümle yapısı, paragraf uzunluğu, başlık biçimi) `style_samples.txt` dosyasındaki örnek metinlerden esinlenerek şekillendirir. Bu referans metinlerdeki hiçbir bilgi veya rakam bültene aktarılmaz — sistem talimatı modele bunları yalnızca üslup için kullanmasını, içeriklerini kullanmamasını açıkça belirtir.
