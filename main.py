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

PDF_FOLDER = os.environ.get("PDF_FOLDER", "pdfs")

YACHT_MANUALS = {
    "Bavaria Cruiser 34": """
=== HANDBUCH: BAVARIA CRUISER 34 ===
- Maße & Tiefgang: Gesamtlänge 9,99 m, Breite 3,42 m, Tiefgang Standardkiel 2,04 m (Flachkiel 1,58 m), Masthöhe 15,00 m, Verdrängung ca. 5.200 kg.
- Motor & Tanks: Motor Volvo Penta Saildrive D1-20 (13,9 kW / 18 PS), Treibstofftank 150 Liter, Frischwassertank 150 Liter, Warmwasserboiler 20 Liter.
- Kabinen & Bad: 2 oder 3 Kabinen, 1 Bad mit Marine-WC und Schwarzwassertank (Fäkalientank ca. 40 l, Entleerung über Seeventil auf offenem Meer oder Absaugstutzen an Deck).
- Segel & Deck: Segelfläche 51 m² (Rollgroßsegel & Rollgenua), absenkbare Badeplattform am Heck, elektrische Ankerwinsch am Bug (vor dem Ankern Motor laufen lassen).
- Pantry & Elektrik: L-förmige Pantry mit 2-Flammen-Gasherd und Ofen (Gas-Absperrhahn unter der Spüle), Kühlbox 12V, Hauptschalttafel 12V am Kartentisch, manuelle und automatische Bilgepumpe.
""",
    "Bavaria Cruiser 37": """
=== HANDBUCH: BAVARIA CRUISER 37 ===
- Maße & Tiefgang: Gesamtlänge 11,30 m, Breite 3,67 m, Tiefgang Standardkiel 2,02 m (Flachkiel 1,69 m), Masthöhe 17,20 m, Verdrängung ca. 7.000 kg.
- Motor & Tanks: Motor Volvo Penta Saildrive D1-30 (20,9 kW / 28 PS), Treibstofftank 150 Liter, Frischwassertank 350 Liter, Warmwasserboiler 20 Liter.
- Kabinen & Bad: 2 oder 3 Kabinen, 1 Bad mit Marine-WC und Schwarzwassertank (Fäkalientank ca. 40 l, Entleerung per Schwerkraft auf offenem Meer oder Absaugstutzen an Deck).
- Segel & Deck: Segelfläche 67 m² (Rollgroßsegel & Rollgenua), manuell absenkbare Badeplattform am Heck, elektrische Ankerwinsch am Bug mit Kabelfernbedienung (Motor beim Ankern laufen lassen).
- Pantry & Elektrik: L-förmige Pantry mit Gasherd/Ofen (Gas-Absperrhahn beachten), Kühlbox 12V, 12V Hauptschalttafel am Kartentisch, manuelle und elektrische Bilgepumpe.
""",
    "Bavaria Cruiser 46": """
=== HANDBUCH: BAVARIA CRUISER 46 ===
- Maße & Tiefgang: Gesamtlänge 13,90 m, Breite 4,35 m, Tiefgang Standardkiel 2,18 m (Flachkiel 1,82 m), Masthöhe 21,20 m, doppelte Ruderblätter, Verdrängung ca. 12.600 kg.
- Motor & Tanks: Motor Volvo Penta Saildrive D2-50 (37,5 kW / 51 PS), Treibstofftank 210 Liter, Frischwassertank 350 Liter (plus Zusatztank), Warmwasserboiler 40 Liter.
- Kabinen & Bäder: 3 oder 4 Kabinen, 3 Bäder mit Marine-WC und Schwarzwassertanks (Entleerung über Seeventil auf offenem Meer oder Absaugstutzen an Deck).
- Segel & Deck: Segelfläche 108 m², große absenkbare Badeplattform am Heck, elektrische Ankerwinsch am Bug mit Kettenzählwerk (Motor beim Ankern laufen lassen), Bugstrahlruder (falls verbaut, Hauptschalter einschalten).
- Pantry & Elektrik: Große Pantry mit Gasherd/Ofen (Gas-Absperrhahn), Kühlschrank, 12V Hauptschalttafel am Kartentisch, elektrische und manuelle Bilgepumpen.
""",
    "Lagoon 42 Millenium": """
=== HANDBUCH: KATAMARAN LAGOON 42 MILLENIUM ===
- Maße & Tiefgang: Rumpflänge 12,79 m (42 Fuß), Länge über alles 13,22 m, Breite 7,68 m, Tiefgang 1,26 m, Masthöhe (Air draft) 20,60 m.
- Motoren & Tanks: 2x Yanmar 4JH57 Diesel (je 57 PS / CV) SailDrive, mechanische Gashebel am Steuerstand, elektrischer Motorraumlüfter 12V. Treibstofftank 570 Liter (2x 285 L Tanks mit Tankanzeige am Touchscreen), Frischwasser 300 Liter (max. 600 L), Warmwasserboiler 40 Liter.
- Schwarzwasser & Grauwasser: Schwarzwassertanks (Fäkalientanks): 3-Kabinen-Version 3x 80 L (240 L), 4-Kabinen-Version 4x 80 L (320 L), Entleerung per Schwerkraft (Seeventil) oder Absaugstutzen an Deck. Grauwasser von Dusche/Waschbecken entleert automatisch über Sensor.
- Ankerwinsch & Segel: Elektrische Ankerwinsch 1500W / 12V mit 10-mm-Kette (Motoren beim Ankern laufen lassen). Durchgelattetes Großsegel (55 m²) mit Lazy-Jacks, Selbstwendefock (35 m²), 2 Winschen 46.2 STA am Steuerstand.
- Elektrik & Sicherheit: 12V Bordnetz mit 2x 125A Lichtmaschinen, 2x Starterbatterien 110A AGM, 2x Verbraucherbatterien 140A AGM (Batterie-Trennschalter in den Motorräumen), Hauptschalttafel am Kartentisch. Pro Rumpf 1 manuelle und 1 automatische Bilgepumpe mit Alarm. Gas-Absperrventil (Solenoid) für 3-Flammen-Gasherd und Ofen.
"""
}

def load_external_pdfs() -> str:
    extra = []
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
                    extra.append(f"=== ZUSATZ-PDF: {os.path.basename(pdf_path)} ===\n" + "\n".join(file_text))
            except Exception as e:
                print(f"Fehler beim Lesen von {pdf_path}: {e}")
    return "\n\n".join(extra)

EXTERNAL_PDF_TEXT = load_external_pdfs()

class AskRequest(BaseModel):
    query: str
    lang: str = "de"
    yacht_model: Optional[str] = "Bavaria Cruiser 34"

LANG_NAMES = {
    "de": "Deutsch (German)",
    "hr": "Kroatisch (Croatian)",
    "en": "Englisch (English)",
    "it": "Italienisch (Italian)"
}

SYNONYMS = {
    "draft": ["tiefgang", "kiel"],
    "gaz": ["tiefgang", "kiel"],
    "pescaggio": ["tiefgang", "kiel"],
    "windlass": ["ankerwinsch", "anker"],
    "anker": ["ankerwinsch", "anker"],
    "sidreno": ["ankerwinsch", "anker"],
    "salpa": ["ankerwinsch", "anker"],
    "engine": ["motor", "tanks", "treibstoff"],
    "fuel": ["motor", "tanks", "treibstoff"],
    "gorivo": ["motor", "tanks", "treibstoff"],
    "motore": ["motor", "tanks", "treibstoff"],
    "black": ["schwarzwasser", "fäkalientank"],
    "crni": ["schwarzwasser", "fäkalientank"],
    "nere": ["schwarzwasser", "fäkalientank"],
    "bathing": ["badeplattform"],
    "platforma": ["badeplattform"],
    "plancetta": ["badeplattform"],
    "batteries": ["elektrik", "batterie", "12v"],
    "baterije": ["elektrik", "batterie", "12v"],
    "batterie": ["elektrik", "batterie", "12v"],
    "bilge": ["bilgepumpe"],
    "kaljužna": ["bilgepumpe"],
    "sentina": ["bilgepumpe"],
    "gas": ["gasherd", "pantry"],
    "plinski": ["gasherd", "pantry"],
    "fornello": ["gasherd", "pantry"],
}

def smart_yacht_fallback(query: str, yacht_model: str, lang: str) -> str:
    yacht_text = YACHT_MANUALS.get(yacht_model, YACHT_MANUALS["Bavaria Cruiser 34"])
    raw_words = [w.lower().strip("?,!.") for w in query.split() if len(w) > 2]
    search_terms = set(raw_words)
    for w in raw_words:
        for key, mapped in SYNONYMS.items():
            if key in w:
                search_terms.update(mapped)

    lines = [line.strip().lstrip("-* ") for line in yacht_text.splitlines() if line.strip() and not line.startswith("===")]
    matches = []
    for line in lines:
        score = sum(1 for term in search_terms if term in line.lower())
        if score > 0:
            matches.append((score, line))
    matches.sort(key=lambda x: x[0], reverse=True)

    if matches:
        return f"{yacht_model}: " + " ".join([m[1] for m in matches[:2]])
    return f"{yacht_model}: " + " ".join(lines[:2])

@app.get("/", response_class=HTMLResponse)
async def get_index():
    with open("index.html", "r", encoding="utf-8") as f:
        return f.read()

@app.post("/api/ask")
async def api_ask(req: AskRequest):
    lang = req.lang if req.lang in LANG_NAMES else "de"
    yacht_model = req.yacht_model if req.yacht_model in YACHT_MANUALS else "Bavaria Cruiser 34"
    query = (req.query or "").strip()

    if not query:
        return JSONResponse({"answer": "Bitte geben Sie eine Frage oder ein Suchwort ein.", "source": "validation"})

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return JSONResponse({
            "answer": smart_yacht_fallback(query, yacht_model, lang),
            "source": "handbuch-direkt (kein API-Key)"
        })

    yacht_context = YACHT_MANUALS[yacht_model]
    if EXTERNAL_PDF_TEXT:
        yacht_context += "\n\n" + EXTERNAL_PDF_TEXT[:20000]

    prompt = f"""
Du bist der digitale Skipper- und Bord-Assistent für Charter-Touristen in Dalmatien (Adria) auf offenem Meer.
Der Gast befindet sich ausschließlich auf folgender Yacht: {yacht_model}.

Wichtige Regeln:
1. Antworte in {LANG_NAMES[lang]}.
2. Beziehe dich NUR auf die ausgewählte Yacht ({yacht_model}) und nenne keine anderen Modelle.
3. Formuliere die Antwort klar, ruhig, praxisnah und gut verständlich zum Vorlesen (max. 2 bis 3 kurze Sätze).
4. Verwende KEIN Markdown (keine Sternchen, keine Rauten, keine Aufzählungszeichen) und KEINE Emojis, damit die Sprachausgabe sauber vorliest.

HANDBUCH FÜR {yacht_model}:
{yacht_context}

FRAGE / SUCHWORT DES GASTES:
{query}
"""

    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.2,
                max_output_tokens=260
            ),
        )
        answer = (response.text or "").strip()
        if not answer:
            return JSONResponse({
                "answer": smart_yacht_fallback(query, yacht_model, lang),
                "source": "handbuch-direkt (leere Antwort)"
            })
        return JSONResponse({"answer": answer, "source": "gemini"})
    except Exception as e:
        err_short = type(e).__name__
        return JSONResponse({
            "answer": smart_yacht_fallback(query, yacht_model, lang),
            "source": f"handbuch-direkt ({err_short})"
        })
