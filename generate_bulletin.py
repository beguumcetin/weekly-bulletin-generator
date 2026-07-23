import json #ai_config.json dosyasini okuyup yazmak icin
import os #env. dosyasındaki API keyi okumak icin
from datetime import datetime #bulten dosyasının adına tarihi ekleyecegiz bu yuzden datetime import ettik

from dotenv import load_dotenv #.env dosyasındaki api keyi okuyup environment variable'a dönüştüren fonksiyon
from google import genai #gemini apiyi çağırmamızı sağlayan kütüphane

from data_processing import weekly_summary 

load_dotenv()

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    raise SystemExit(
        "GEMINI_API_KEY bulunamadı. Proje kökünde bir .env dosyası oluşturup "
        "içine GEMINI_API_KEY=... satırını ekleyin (bkz. .env.example)."
    )

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

STYLE_REFERENCE_PATH = os.path.join(SCRIPT_DIR, "style_samples.txt")
CONFIG_PATH = os.path.join(SCRIPT_DIR, "ai_config.json") #panelden ayarlanan model/temperature/talimat burada saklanıyor

#ai_config.json dosyası henüz oluşturulmadıysa (ilk çalıştırma) kullanılacak varsayılanlar
DEFAULT_MODEL = "gemini-flash-lite-latest"
DEFAULT_TEMPERATURE = 0.2

DEFAULT_SYSTEM_INSTRUCTION = """Sen tarafsız bir İstanbul Ticaret Odası ekonomi haftalık bülteni editörüsün.
Sana verilen rakamsal verileri kullanarak, akıcı cümlelerle yazılmış kısa bir
haftalık ekonomi bülteni oluştur.

Kurallar:
- SADECE sana verilen rakamları kullan, verilmeyen hiçbir veriyi uydurma.
- Metni MADDE MADDE (liste, "-", "*") DEĞİL, birbirine bağlı, akıcı
  paragraflar halinde yaz. Her cümle kendinden öncekiyle bağlantılı olsun,
  sanki bir haber ajansı muhabiri yazıyormuş gibi.
- Yorum, tahmin, öneri veya beklenti ekleme ("artması bekleniyor" gibi
  ifadeler yasak).
- Nedensellik kurma ("... nedeniyle arttı" gibi ifadeler yasak), sadece
  durumu bildir.
- Duygusal veya öznel sıfat kullanma ("çarpıcı", "endişe verici" gibi
  ifadeler yasak).
- Resmi, nesnel bir haber ajansı dili kullan.
- Çıktı Markdown formatında olsun: bir başlık, tarih, ardından döviz,
  kıymetli madenler, enflasyon ve İTO endeksini anlatan akıcı paragraflar.
- Sana bazen "REFERANS METİNLER" başlığı altında örnek yazılar verilecek.
  Bunların sadece cümle yapısını, paragraf uzunluğunu ve başlık biçimini
  örnek al. İçlerindeki hiçbir bilgiyi veya rakamı kullanma.
- En sonda "Kaynak: EVDS (Elektronik Veri Dağıtım Sistemi), TCMB" notunu ekle.
"""

def load_style_reference():
    with open(STYLE_REFERENCE_PATH, "r", encoding="utf-8") as f:
        return f.read()

def load_ai_config():
    #ai_config.json dosyası henuz olusmadiysa (panelden hic kaydetme yapilmadiysa)
    #koddaki varsayilan degerleri donduruyoruz, program hata vermesin diye
    if not os.path.exists(CONFIG_PATH):
        return {
            "model": DEFAULT_MODEL,
            "temperature": DEFAULT_TEMPERATURE,
            "sistem_talimati": DEFAULT_SYSTEM_INSTRUCTION,
        }
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f) #dosyadaki JSON metnini Python sozlugune (dict) ceviriyor

def save_ai_config(config):
    #ai-konfigurasyon.html'den gelen yeni ayarlari (config bir dict) dosyaya yaziyoruz,
    #boylece bir sonraki calistirmada da bu ayarlar kullanilmaya devam eder
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)

def format_data_for_prompt(summary):
    currency = summary["currency"]
    monthly = summary["monthly"]

    lines = []

    lines.append("Döviz Verileri: ")
    for _, item in currency.items():
        if item is None:
            continue
        lines.append(
            f"-{item['column']}: {item['latest_date']} tarihinde {item['latest_value']} TL, "
            f"{item['previous_date']} tarihinde {item['previous_value']} TL idi. "
            f"Değişim yüzdesi: %{item['change_percent']}."
        )



    lines.append("\nAylık göstergeler:")
    for _, item in monthly.items():
        if item is None:
            continue
        lines.append(
            f"- {item['column']}: {item['latest_period']} döneminde {item['latest_value']}, "
            f"{item['previous_period']} döneminde {item['previous_value']} idi. "
            f"Değişim yüzdesi: %{item['change_percent']}."
        )

    return "\n".join(lines)

def generate_bulletin():
    config = load_ai_config() #ai_config.json'dan model/temperature/sistem talimatini okuyoruz (yoksa varsayilanlar)
    summary = weekly_summary() #data_processing.py dosyasından aldıgımız fonk cagırıp hesaplanmıs verileri alıyoruz
    data_text = format_data_for_prompt(summary) #veriyi duz metne cevir
    style_reference = load_style_reference() #ornek metinleri dosyadan okuyoruz, sadece uslup icin kullanilacak

    client = genai.Client(api_key=GEMINI_API_KEY)
    response = client.models.generate_content( #gemini apiye bağlanacak nesneyi olusturuyoruz
        model = config["model"], #panelden ayarlanabilen model
        config = genai.types.GenerateContentConfig(
            system_instruction = config["sistem_talimati"], #panelden ayarlanabilen sistem talimatı
            temperature = config["temperature"], #panelden ayarlanabilen yaraticilik (0-1)
        ),
        contents=( #parantez icinde alt alta yazilan stringler otomatik birlesir
            "REFERANS METİNLER (sadece üslup için, içeriğini kullanma):\n\n" #modele oncelikle bunun bir uslup ornegi oldugunu soyluyoruz
            f"{style_reference}\n\n" #dosyadan okudugumuz ornek metinler
            "--- REFERANS METİNLER SONU ---\n\n" #net bir sinir, model orneklerle asil talimati karistirmasin diye
            f"Aşağıdaki verileri kullanarak haftalık bülteni oluştur:\n\n{data_text}" #asil gorev ve gercek veri
        ),
    )
    return response.text

BULLETINS_DIR = os.path.join(SCRIPT_DIR, "bultenler") #tum uretilen bultenlerin JSON dosyalari burada duruyor

def save_bulletin(content):
    config = load_ai_config() #hangi model/temperature ile uretildigini de kaydetmek icin
    os.makedirs(BULLETINS_DIR, exist_ok=True) #klasör yoksa olusturmak icin
    now = datetime.now()
    file_name = BULLETINS_DIR + "/bulten_" + now.strftime("%Y-%m-%d") + ".json"
    data = {
        "tarih": now.strftime("%Y-%m-%d"),
        "olusturma_zamani": now.isoformat(),
        "model": config["model"],
        "temperature": config["temperature"],
        "icerik": content,
    }
    with open(file_name, "w", encoding="utf-8") as f:
        #"w" dosyayı yazma modunda acıyoruz, utf ise turekce karakterlerin bozulmaması ciin
        json.dump(data, f, ensure_ascii=False, indent=2) #bulteni JSON olarak dosyaya yazıyo
    return file_name

def list_bulletins():
    #bultenler/ klasorundeki tum .json dosyalarini okuyup, en yeniden en eskiye
    #siralanmis bir liste olarak donduruyoruz - Bulten Gecmisi sayfasi bunu kullanacak
    if not os.path.isdir(BULLETINS_DIR):
        return []

    bulletins = []
    for file_name in os.listdir(BULLETINS_DIR):
        if not file_name.endswith(".json"):
            continue
        with open(os.path.join(BULLETINS_DIR, file_name), "r", encoding="utf-8") as f:
            data = json.load(f)
        data["dosya_adi"] = file_name
        bulletins.append(data)

    bulletins.sort(key=lambda b: b["tarih"], reverse=True)
    return bulletins

def load_bulletin(file_name):
    #tek bir bulteni dosya adindan okuyup icerigini donduruyor (guvenlik icin
    #sadece dosya adi kabul ediyoruz, klasor gezmeyi (path traversal) engellemek icin)
    safe_name = os.path.basename(file_name)
    file_path = os.path.join(BULLETINS_DIR, safe_name)
    if not os.path.isfile(file_path) or not safe_name.endswith(".json"):
        return None

    with open(file_path, "r", encoding="utf-8") as f:
        return json.load(f)

if __name__ == "__main__":
    content = generate_bulletin()
    path = save_bulletin(content)
    print(f"Bülten kaydedildi: {path}\n")
    print(content)
