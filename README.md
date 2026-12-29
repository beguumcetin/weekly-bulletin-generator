English | [Türkçe](README.tr.md)

# İTOSAM Bulletin Panel

A web panel that needs no coding knowledge. It pulls economic data from the Central Bank of Turkey's EVDS API (exchange rates, bullion gold, CPI, the Istanbul Chamber of Commerce general index, and any other EVDS series you ask for) and uses the Google Gemini API to write a neutral, commentary-free weekly economic bulletin. The panel and the bulletin text are in Turkish.

## Features

- **Home**: a dashboard with the latest exchange rate, gold and inflation values and the most recent bulletin.
- **EVDS Data**: fetch the fixed series (exchange rates, gold, CPI, İTO and so on) or any EVDS series code, and save it to Supabase.
- **Database Data**: browse what is stored in Supabase as summary cards, charts and a raw table.
- **Generate Bulletin**: produce a neutral weekly bulletin from the latest data in one click.
- **Bulletin History**: list every bulletin generated so far, preview it and download it as PDF or Word.
- **AI Configuration**: change the Gemini model, the temperature, the system instruction and the style reference text from the panel.

## Architecture

1. `evds_data.py` fetches the fixed series set (USD/EUR, gold, CPI, İTO) from the EVDS API and upserts it into the `kur_gunluk` and `gosterge_aylik` tables in Supabase.
2. `data_processing.py` reads the data back from Supabase and computes weekly (exchange rate) and monthly (gold, CPI, İTO) percentage changes.
3. `generate_bulletin.py` sends the computed figures to the Gemini API with a system instruction that enforces neutrality, gets back a bulletin written in a news-agency register, and saves it as a dated JSON file in `bultenler/`.
4. `export_bulletin.py` turns the bulletin text into a PDF or Word (.docx) file. It uses the DejaVu Sans font in `fonts/` for Turkish character support.
5. `app.py` is the Flask server. It serves the panel from `html/` and wires every function above to the browser through `/api/...` endpoints.
6. `html/` is the panel itself, a Bootstrap-based interface.

## Setup

```bash
pip install -r requirements.txt
```

You also need a [Supabase](https://supabase.com) project. Run these SQL files in order in the project's SQL Editor:

- `supabase_schema.sql` creates the `kur_gunluk` and `gosterge_aylik` tables and their access permissions.
- `supabase_schema_seri.sql` creates the `evds_seri_verileri` table used for custom series queries.

## API keys and connection details

The project needs:

- **EVDS_API_KEY**: free with an account at [EVDS](https://evds2.tcmb.gov.tr/).
- **GEMINI_API_KEY**: from [Google AI Studio](https://aistudio.google.com/).
- **SUPABASE_URL** and **SUPABASE_ANON_KEY**: from your Supabase project under Settings → API. The anon key is read-only and safe to use in the browser.
- **SUPABASE_SERVICE_KEY**: the `service_role` key on the same page. It can write, so it is used **only** in the backend (`app.py`, `evds_data.py`) and never sent to the browser.

To set up:

```bash
cp .env.example .env
```

Then open `.env` and fill in every key with your own values.

## Running

Start the panel:

```bash
python3 app.py
```

Then open `http://127.0.0.1:5000` in a browser. Everything (fetching data, generating a bulletin, changing settings) can be done from the panel.

You can also run the steps once from the command line:

```bash
python3 evds_data.py         # fetch the fixed series from EVDS and write it to Supabase
python3 generate_bulletin.py # generate a bulletin and save it in bultenler/
```

## Style reference

`generate_bulletin.py` shapes the bulletin's writing style (sentence structure, paragraph length, heading format) on the sample texts in `style_samples.txt`. None of the facts or figures in those samples are carried into the bulletin: the system instruction tells the model to use them for style only and never for content. These settings, including the style text, can also be edited on the panel's AI Configuration page.

## Interface

The panel's design was written for this project (`html/assets/css/panel.css`, `html/assets/js/panel.js`) and does not use an admin template. The open source libraries it relies on are in `html/assets/vendor/`: Bootstrap, Bootstrap Icons and Chart.js, all MIT licensed. The İTOSAM logo belongs to its organisation.

## Contact

Begüm Çetin · begumcetin22@gmail.com · [GitHub](https://github.com/beguumcetin)
