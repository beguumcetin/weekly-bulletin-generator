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

MODEL = "gemini-flash-lite-latest"
STYLE_REFERENCE_PATH = os.path.join(SCRIPT_DIR, "style_samples.txt")


SYSTEM_INSTRUCTION = """Sen tarafsız bir İstanbul Ticaret Odası ekonomi haftalık bülteni editörüsün.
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
- Resmi, nesnel bir haber ajansı dili kullan.
- En sonda "Kaynak: EVDS (Elektronik Veri Dağıtım Sistemi), TCMB" notunu ekle.
"""

def load_style_reference():
    with open(STYLE_REFERENCE_PATH, "r", encoding="utf-8") as f:
        return f.read()

def format_data_for_prompt(summary):
    currency = summary["currency"]
    monthly = summary["monthly"]

    lines = []

    lines.append("Döviz Verileri: ")
    for key, item in currency.items():
        if item is None:
            continue
        lines.append(
            f"-{item['column']}: {item['latest_date']} tarihinde {item['latest_value']} TL, "
            f"{item['previous_date']} tarihinde {item['previous_value']} TL idi. "
            f"Değişim yüzdesi: %{item['change_percent']}."
        )



    lines.append("\nAylık göstergeler:")
    for key, item in monthly.items():
        if item is None:
            continue
        lines.append(
            f"- {item['column']}: {item['latest_period']} döneminde {item['latest_value']}, "
            f"{item['previous_period']} döneminde {item['previous_value']} idi. "
            f"Değişim yüzdesi: %{item['change_percent']}."
        )

    return "\n".join(lines)

def generate_bulletin():
    summary = weekly_summary() #data_processing.py dosyasından aldıgımız fonk cagırıp hesaplanmıs verileri alıyoruz
    data_text = format_data_for_prompt(summary) #veriyi duz metne cevir
    style_reference = load_style_reference() #ornek metinleri dosyadan okuyoruz, sadece uslup icin kullanilacak

    client = genai.Client(api_key=GEMINI_API_KEY)
    response = client.models.generate_content( #gemini apiye bağlanacak nesneyi olusturuyoruz
        model = MODEL, #hangi modeli kullanacagımız
        config = genai.types.GenerateContentConfig(
            system_instruction = SYSTEM_INSTRUCTION, #sistem talimatı
            temperature = 0.2, #modelin ne kadar yaratıcı ve rastgele yazacagı (0-1)
        ),
        contents=( #parantez icinde alt alta yazilan stringler otomatik birlesir
            "REFERANS METİNLER (sadece üslup için, içeriğini kullanma):\n\n" #modele oncelikle bunun bir uslup ornegi oldugunu soyluyoruz
            f"{style_reference}\n\n" #dosyadan okudugumuz ornek metinler
            "--- REFERANS METİNLER SONU ---\n\n" #net bir sinir, model orneklerle asil talimati karistirmasin diye
            f"Aşağıdaki verileri kullanarak haftalık bülteni oluştur:\n\n{data_text}" #asil gorev ve gercek veri
        ),
    )
    return response.text

def save_bulletin(content):
    folder = os.path.join(SCRIPT_DIR, "bultenler")
    os.makedirs(folder, exist_ok=True) #klasör yoksa olusturmak icin
    file_name = folder + "/bulten_" + datetime.now().strftime("%Y-%m-%d") + ".md"
    with open(file_name, "w", encoding="utf-8") as f: 
        #"w" dosyayı yazma modunda acıyoruz, utf ise turekce karakterlerin bozulmaması ciin
        f.write(content) #bulteni dosyaya yazıyo
    return file_name

if __name__ == "__main__":
    content = generate_bulletin()
    path = save_bulletin(content)
    print(f"Bülten kaydedildi: {path}\n")
    print(content)
