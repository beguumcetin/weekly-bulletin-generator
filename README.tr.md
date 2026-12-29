[English](README.md) | Türkçe

# İTOSAM Bülten Paneli

TCMB'nin EVDS (Elektronik Veri Dağıtım Sistemi) API'sinden çekilen ekonomik verileri (döviz kuru, külçe altın, TÜFE, İTO Genel Endeksi ve istenirse herhangi bir başka EVDS serisi) kullanarak, Google Gemini API ile tarafsız ve yorumsuz bir haftalık ekonomi bülteni üreten, kod bilgisi gerektirmeyen bir web paneli.

## Özellikler

- **Ana Sayfa** — güncel döviz/altın/enflasyon değerlerini ve son bülten bilgisini özetleyen bir kontrol paneli.
- **EVDS Verileri** — sabit seriler (döviz, altın, TÜFE, İTO vb.) veya herhangi bir EVDS seri kodu için veri çekip Supabase'e kaydetme.
- **Database Verileri** — Supabase'teki verileri özet kartlar, grafikler ve ham tablo halinde görüntüleme.
- **Bülten Oluştur** — güncel verilerle tek tuşla tarafsız bir haftalık bülten üretme.
- **Bülten Geçmişi** — üretilmiş tüm bültenleri listeleme, önizleme, PDF/Word olarak indirme.
- **AI Konfigürasyonu** — kullanılan Gemini modelini, temperature değerini, sistem talimatını ve üslup referans metnini panelden değiştirme.

## Mimari

1. `evds_data.py` — EVDS API'sinden sabit seri setini (USD/EUR, altın, TÜFE, İTO) çeker, Supabase'teki `kur_gunluk` ve `gosterge_aylik` tablolarına yazar (upsert).
2. `data_processing.py` — Supabase'teki veriyi okuyup haftalık (döviz) ve aylık (altın, TÜFE, İTO) yüzdesel değişimleri hesaplar.
3. `generate_bulletin.py` — Hesaplanan verileri, tarafsızlığı zorunlu kılan bir sistem talimatıyla Gemini API'ye gönderip akıcı, haber ajansı diliyle yazılmış bir bülten üretir; sonucu `bultenler/` klasörüne tarihli bir JSON dosyası olarak kaydeder.
4. `export_bulletin.py` — bülten metnini PDF veya Word (.docx) dosyasına çevirir (Türkçe karakter desteği için `fonts/` klasöründeki DejaVu Sans fontu kullanılır).
5. `app.py` — Flask sunucusu; `html/` klasöründeki paneli sunar ve yukarıdaki tüm işlevleri (`/api/...` uç noktaları) tarayıcıya bağlar.
6. `html/` — panelin kendisi (Bootstrap tabanlı, kod bilgisi gerektirmeyen arayüz).

## Kurulum

```bash
pip install -r requirements.txt
```

Ayrıca bir [Supabase](https://supabase.com) projesi oluşturup şu SQL dosyalarını sırayla projenizin SQL Editor'ünde çalıştırmanız gerekir:

- `supabase_schema.sql` — `kur_gunluk` ve `gosterge_aylik` tablolarını ve erişim izinlerini oluşturur.
- `supabase_schema_seri.sql` — özel seri sorgulaması için `evds_seri_verileri` tablosunu oluşturur.

## API anahtarları ve bağlantı bilgileri

Proje şu bilgilere ihtiyaç duyar:

- **EVDS_API_KEY** — [EVDS](https://evds2.tcmb.gov.tr/) üzerinden ücretsiz bir hesapla alınabilir.
- **GEMINI_API_KEY** — [Google AI Studio](https://aistudio.google.com/) üzerinden alınabilir.
- **SUPABASE_URL** ve **SUPABASE_ANON_KEY** — Supabase projenizin Settings → API sayfasından alınır (anon key sadece okuma izinlidir, panelde/tarayıcıda kullanılabilir).
- **SUPABASE_SERVICE_KEY** — aynı sayfadaki `service_role` key — yazma izni olduğu için **sadece** backend (`app.py`, `evds_data.py`) tarafında kullanılır, asla tarayıcı/panel tarafına gönderilmez.

Kurulum için:

```bash
cp .env.example .env
```

Sonra `.env` dosyasını açıp anahtarların tamamını kendi değerlerinizle doldurun.

## Çalıştırma

Paneli başlatmak için:

```bash
python3 app.py
```

Sonra tarayıcıdan `http://127.0.0.1:5000` adresine gidin. Tüm işlemler (veri çekme, bülten üretme, ayar değiştirme) panel üzerinden yapılabilir.

Panel dışında, komut satırından tek seferlik çalıştırmak için de kullanılabilir:

```bash
python3 evds_data.py         # sabit seriyi EVDS'ten çekip Supabase'e yazar
python3 generate_bulletin.py # bülteni üretip bultenler/ klasörüne kaydeder
```

## Üslup referansı

`generate_bulletin.py`, bültenin yazım tarzını (cümle yapısı, paragraf uzunluğu, başlık biçimi) `style_samples.txt` dosyasındaki örnek metinlerden esinlenerek şekillendirir. Bu referans metinlerdeki hiçbir bilgi veya rakam bültene aktarılmaz — sistem talimatı modele bunları yalnızca üslup için kullanmasını, içeriklerini kullanmamasını açıkça belirtir. Bu ayarlar (üslup metni dahil) panelin AI Konfigürasyonu sayfasından da güncellenebilir.

## Arayüz

Panelin tasarımı bu projeye özeldir (`html/assets/css/panel.css`, `html/assets/js/panel.js`). Hazır bir admin teması kullanmaz. Yararlandığı açık kaynak kütüphaneler `html/assets/vendor/` klasöründedir: Bootstrap, Bootstrap Icons ve Chart.js (üçü de MIT lisanslı). İTOSAM logosu kurumuna aittir.

## İletişim

Begüm Çetin · begumcetin22@gmail.com · [GitHub](https://github.com/beguumcetin)
