import os
import glob
from typing import Optional
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel
from pypdf import PdfReader
from google import genai
from google.genai import types

app = FastAPI(title="Adria Yacht-Assistent – Dalmatien Charter Voice-App")

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
PDF_FOLDER = os.environ.get("PDF_FOLDER", "pdfs")

BUILTIN_MANUAL_KNOWLEDGE = """
=== HANDBUCH 1: BAVARIA CRUISER LINE (CRUISER 34, 37, 46) ===
- Modelle & Maße:
  * Bavaria Cruiser 34: Gesamtlänge 9,99 m, Breite 3,42 m, Tiefgang 2,04 m (Flachkiel 1,58 m), Motor Volvo Penta Saildrive D1-20 (13,9 kW / 18 PS), Treibstofftank 150 l, Wassertank 150 l, Segelfläche 51 m², Masthöhe 15 m, 2 oder 3 Kabinen, 1 Bad.
  * Bavaria Cruiser 37: Gesamtlänge 11,30 m, Breite 3,67 m, Tiefgang 2,02 m (Flachkiel 1,69 m), Motor Volvo Penta Saildrive D1-30 (20,9 kW / 28 PS), Treibstofftank 150 l, Wassertank 350 l, Segelfläche 67 m², Masthöhe 17,20 m, 2 oder 3 Kabinen, 1 Bad.
  * Bavaria Cruiser 46: Gesamtlänge 13,90 m, Breite 4,35 m, Tiefgang 2,18 m (Flachkiel 1,82 m), Motor Volvo Penta Saildrive D2-50 (37,5 kW / 51 PS), Treibstofftank 210 l, Wassertank 350 l, Segelfläche 108 m², Masthöhe 21,20 m, 3 oder 4 Kabinen, 3 Bäder, doppelte Ruderblätter.
- Deck & Bedienung:
  * Badeplattform absenken: Die Badeplattform am Heck lässt sich mit wenigen Handgriffen absenken ("Terrasse am Meer").
  * Ankerwinsch: Elektrische Ankerwinsch im Ankerkasten am Bug mit Kabelfernbedienung (Quick). Vor dem Ankern Motor laufen lassen.
  * Pantry (Küche): L-förmige Pantry mit Gasherd/Ofen, Spüle und Kühlbox.
  * Werft-Kontakt: Bavaria Yachtbau GmbH, Giebelstadt, Tel. +49 9334 942-0.

=== HANDBUCH 2: KATAMARAN LAGOON 42 MILLENIUM ===
- Maße & Kapazitäten:
  * Rumpflänge 12,79 m (42'), Länge über alles 13,22 m, Breite 7,68 m, Tiefgang 1,26 m, Masthöhe (Air draft) 20,6 m.
  * Motoren: 2x Yanmar 4JH57 Diesel (je 57 PS / CV) SailDrive, mechanische Gashebel am Steuerstand, elektrischer Motorraumlüfter 12V am Heckspiegel.
  * Tanks: Treibstoff 570 L (2x 285 L Tanks, Tankanzeige am Touchscreen-Kontrollpanel, Kraftstoff-Absperrventil), Frischwasser 300 L (max. 600 L) mit Anzeige am Kartentisch, Warmwasserboiler 40 L (über 220V oder Motorwärmetauscher).
  * Schwarzwassertanks (Fäkalientanks): 3-Kabinen-Version 3x 80 L (240 L), 4-Kabinen-Version 4x 80 L (320 L). Entleerung per Schwerkraft (Seeventil) oder Absaugstutzen an Deck.
  * Grauwasser: Dusche und Waschbecken entleeren automatisch über Wassersensor mit Timer; Cockpit und Salon entleeren direkt ins Meer.
- Elektrik & Navigation:
  * 12V Bordnetz mit 2x 125A Lichtmaschinen, 2x Starterbatterien 110A (AGM), 2x Verbraucherbatterien 140A (AGM). Batterie-Trennschalter befinden sich in den Motorräumen.
  * Hauptschalttafel (12V) und USB-Steckdosen am Kartentisch. Seanapps-Konnektivität für Batteriespannung und GPS-Position.
- Segel, Rigg & Ankern:
  * Durchgelattetes Großsegel (55 m²) mit 3 Reffleinen und Lazy-Jacks, Selbstwendefock (35 m²) auf Rollanlage.
  * 2 manuelle Winschen Größe 46.2 STA am Steuerstand.
  * Elektrische Ankerwinsch: 1500W / 12V mit vertikaler Achse und 10-mm-Kette.
  * Steuerung: 2 aufgehängte Ruderblätter, hydraulische Steuerung, Notpinne (Emergency tiller) vorhanden.
- Sicherheit & Bilgepumpen:
  * Pro Rumpf 1 manuelle Bilgepumpe und 1 automatische Tauch-Bilgepumpe mit Alarmsignal.
  * Rettungsinsel (Liferaft) im hinteren Composite-Querbalken verstaut.
  * Gas-Absperrventil (Solenoid valve) für den 3-Flammen-Gasherd und Gasofen in der Pantry.
"""


def load_all_pdfs() -> str:
    texts = [BUILTIN_MANUAL_KNOWLEDGE]
    if os.path.isdir(PDF_FOLDER):
        for pdf_path in sorted(glob.glob(os.path.join(PDF_FOLDER, "*.pdf"))):
            try:
                reader = PdfReader(pdf_path)
                file_text = []
                for idx, page in enumerate(reader.pages):
                    extracted = page.extract_text() or ""
                    if extracted.strip():
                        file_text.append(f"[Seite {idx + 1}] {extracted.strip()}")
                if file_text:
                    texts.append(f"=== PDF-DATEI: {os.path.basename(pdf_path)} ===\n" + "\n".join(file_text))
            except Exception as e:
                print(f"Fehler beim Lesen von {pdf_path}: {e}")
    return "\n\n".join(texts)


KNOWLEDGE_BASE = load_all_pdfs()


class AskRequest(BaseModel):
    query: str
    lang: str = "de"
    yacht_model: Optional[str] = "Alle Yachten"


LANG_NAMES = {
    "de": "Deutsch (German)",
    "hr": "Kroatisch (Croatian)",
    "en": "Englisch (English)",
    "it": "Italienisch (Italian)"
}

FALLBACK_INTRO = {
    "de": "Hier sind die passenden Informationen aus dem Bordhandbuch:",
    "hr": "Evo odgovarajućih informacija iz brodskog priručnika:",
    "en": "Here is the matching information from the onboard manual:",
    "it": "Ecco le informazioni corrispondenti dal manuale di bordo:"
}


def keyword_fallback_search(query: str, lang: str) -> str:
    q_words = [w.lower() for w in query.split() if len(w) > 2]
    lines = [line.strip() for line in KNOWLEDGE_BASE.splitlines() if line.strip() and not line.startswith("===")]
    matches = []
    for line in lines:
        score = sum(1 for w in q_words if w in line.lower())
        if score > 0:
            matches.append((score, line))
    matches.sort(key=lambda x: x[0], reverse=True)
    intro = FALLBACK_INTRO.get(lang, FALLBACK_INTRO["de"])
    if matches:
        top_lines = " ".join([m[1].lstrip("-* ") for m in matches[:3]])
        return f"{intro} {top_lines}"
    return (
        "Im Handbuch wurden dazu keine exakten Stichworte gefunden. "
        "Bitte prüfen Sie Tiefgang, Motor, Tanks, Ankerwinsch, Schwarzwasser oder Bilgepumpe."
    )


@app.get("/", response_class=HTMLResponse)
async def get_index():
    with open("index.html", "r", encoding="utf-8") as f:
        return f.read()


@app.post("/api/ask")
async def api_ask(req: AskRequest):
    lang = req.lang if req.lang in LANG_NAMES else "de"
    query = (req.query or "").strip()
    if not query:
        return JSONResponse({"answer": "Bitte geben Sie eine Frage oder ein Suchwort ein.", "source": "validation"})

    if not GEMINI_API_KEY:
        return JSONResponse({
            "answer": keyword_fallback_search(query, lang),
            "source": "fallback"
        })

    prompt = f"""
Du bist der digitale Skipper- und Bord-Assistent für Charter-Touristen in Dalmatien (Adria) auf offenem Meer.
Der Gast befindet sich auf folgender Yacht: {req.yacht_model}.
Beantworte die Frage des Gastes ausschließlich auf Basis der folgenden Bordhandbücher (Bavaria Cruiser 34/37/46 und Lagoon 42 Millenium).

Wichtige Regeln:
1. Antworte in {LANG_NAMES[lang]}.
2. Formuliere die Antwort klar, ruhig, praxisnah und gut verständlich zum Vorlesen (max. 3 bis 4 kurze Sätze).
3. Verwende KEIN Markdown (keine Sternchen, keine Rauten, keine Aufzählungszeichen) und KEINE Emojis, damit die Sprachausgabe (Text-to-Speech) den Text sauber vorliest.
4. Wenn der Gast nach einem einzelnen Suchwort fragt (z. B. "Tiefgang", "Anker", "Schwarzwasser", "Motor"), erkläre kurz die relevanten Werte und Handgriffe für die gewählte Yacht.

BORDHANDBÜCHER:
{KNOWLEDGE_BASE[:28000]}

FRAGE / SUCHWORT DES GASTES:
{query}
"""

    try:
        client = genai.Client(api_key=GEMINI_API_KEY)
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.2,
                max_output_tokens=280
            ),
        )
        answer = (response.text or "").strip()
        if not answer:
            answer = keyword_fallback_search(query, lang)
            return JSONResponse({"answer": answer, "source": "fallback"})
        return JSONResponse({"answer": answer, "source": "gemini"})
    except Exception:
        return JSONResponse({
            "answer": keyword_fallback_search(query, lang),
            "source": "fallback"
        })
