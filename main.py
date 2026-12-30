import os
import glob
import json
import urllib.request
import urllib.parse
import urllib.error
from typing import Optional
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel
from pypdf import PdfReader

app = FastAPI(title="Adria Yacht-Assistent – Dalmatien Charter Voice-App")

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
PDF_FOLDER = os.environ.get("PDF_FOLDER", "pdfs")

YACHT_MANUALS = {
    "Bavaria Cruiser 34": """
Bavaria Cruiser 34:
- Maße & Tiefgang: Gesamtlänge 9,99 m, Breite 3,42 m, Tiefgang Standardkiel 2,04 m (Flachkiel 1,58 m), Masthöhe 15,00 m, Verdrängung ca. 5.200 kg.
- Motor & Tank: Volvo Penta Saildrive D1-20 (13,9 kW / 18 PS), Diesel-Treibstofftank 150 Liter, Frischwassertank 150 Liter.
- Kabinen & Bad: 2 oder 3 Kabinen, 1 Bad mit Marine-WC und Schwarzwassertank (Fäkalientank). Seeventil unter der Spüle/im Bad zum Ablassen auf offenem Meer (mind. 1 Seemeile Abstand zur Küste).
- Segelfläche: Großsegel und Vorsegel zusammen 51 m², Rollgroß oder Lattengroß mit Lazy-Jacks.
- Ankerwinsch: Elektrische Ankerwinsch im Ankerkasten am Bug mit Kabelfernbedienung. Wichtig: Vor dem Betätigen der Ankerwinsch immer den Motor starten, damit die Batterie nicht entladen wird.
- Badeplattform: Manuell absenkbare Badeplattform am Heck ("Terrasse am Meer"). Vor dem Ablegen immer hochklappen und sicher verriegeln.
- Batterie & 12V: Hauptschalter für Starterbatterie und Verbraucherbatterien im Salon/Niedergangsbereich. 12V-Panel am Kartentisch.
- Bilgepumpe: Elektrische automatische Bilgepumpe im Kielbereich sowie manuelle Hand-Bilgepumpe im Cockpit.
- Pantry & Gasherd: 2-Flammen-Gasherd mit Backofen. Zum Zünden muss sowohl der Haupt-Gashahn in der Backskiste als auch das Absperrventil unter der Spüle geöffnet sein.
""",
    "Bavaria Cruiser 37": """
Bavaria Cruiser 37:
- Maße & Tiefgang: Gesamtlänge 11,30 m, Breite 3,67 m, Tiefgang Standardkiel 2,02 m (Flachkiel 1,69 m), Masthöhe 17,20 m, Verdrängung ca. 7.000 kg.
- Motor & Tank: Volvo Penta Saildrive D1-30 (20,9 kW / 28 PS), Diesel-Treibstofftank 150 Liter, Frischwassertank 350 Liter.
- Kabinen & Bad: 2 oder 3 Kabinen, 1 geräumiges Bad mit separater Dusche und Schwarzwassertank (Fäkalientank). Seeventil zum Entleeren nur auf offenem Meer öffnen.
- Segelfläche: Großsegel und Vorsegel zusammen 67 m².
- Ankerwinsch: Elektrische Ankerwinsch im Bug-Ankerkasten mit Fernbedienung. Motor beim Ankern immer laufen lassen und Sicherung am Hauptpanel prüfen.
- Badeplattform: Große absenkbare Badeplattform am Heck. Während der Fahrt stets geschlossen und verriegelt halten.
- Batterie & 12V: Getrennte Starter- und Verbraucherbatterien, 12V-Schalttafel und Landstromanschluss (230V) für Boiler und Batterieladegerät.
- Bilgepumpe: Automatische elektrische Bilgepumpe sowie manuelle Lenzpumpe im Cockpit.
- Pantry & Gasherd: L-förmige Pantry mit Gasherd, Backofen, Kühlbox und Doppelspüle. Gas-Absperrventil unter der Spüle vor dem Kochen öffnen.
""",
    "Bavaria Cruiser 46": """
Bavaria Cruiser 46:
- Maße & Tiefgang: Gesamtlänge 13,90 m, Breite 4,35 m, Tiefgang Standardkiel 2,18 m (Flachkiel 1,82 m), Masthöhe 21,20 m, doppelte Ruderblätter, Bugstrahlruder.
- Motor & Tank: Volvo Penta Saildrive D2-50 (37,5 kW / 51 PS), Diesel-Treibstofftank 210 Liter, Frischwassertank 350 Liter (2 Tanks).
- Kabinen & Bäder: 3 oder 4 Kabinen, 3 Bäder mit eigenen Schwarzwassertanks (Fäkalientanks). Jeder Tank hat ein eigenes Seeventil im jeweiligen Bad.
- Segelfläche: Großsegel und Vorsegel zusammen 108 m².
- Ankerwinsch: Leistungsstarke elektrische Ankerwinsch am Bug mit Fernbedienung. Motor laufen lassen und Bugstrahlruder-Sicherung beachten.
- Badeplattform: Sehr breite manuell absenkbare Badeplattform am Heck. Vor dem Hafenmanöver hochklappen und einrasten.
- Batterie & 12V: Mehrere Verbraucherbatterien (AGM), Starterbatterie und separate Bugstrahlruder-Batterie. Hauptschalter am Kartentisch/Niedergang.
- Bilgepumpe: Elektrische Bilgepumpe mit Schwimmerschalter und manuelle Bilgepumpe im Cockpit.
- Pantry & Gasherd: Große Pantry mit 3-Flammen-Gasherd, Backofen und großer Kühlbox. Gasventil in der Pantry und an der Gasflasche öffnen.
""",
    "Lagoon 42 Millenium": """
Katamaran Lagoon 42 Millenium:
- Maße & Tiefgang: Rumpflänge 12,79 m (42 Fuß), Länge über alles 13,22 m, Breite 7,68 m, geringer Tiefgang 1,26 m, Masthöhe (Air draft) 20,60 m.
- Motoren & Tanks: 2x Yanmar 4JH57 Diesel (je 57 PS) SailDrive, Diesel-Treibstofftank insgesamt 570 Liter (2x 285 Liter Tanks), Frischwassertank 300 Liter (optional 600 Liter), Warmwasserboiler 40 Liter.
- Schwarzwasser & Grauwasser: Fäkalientanks pro Kabine/Bad (3x 80 L = 240 L bei 3 Kabinen, 4x 80 L = 320 L bei 4 Kabinen). Entleerung per Schwerkraft über Seeventil auf offenem Meer oder Absaugstutzen an Deck. Dusche und Waschbecken entleeren automatisch per Sensor.
- Segel & Steuerung: Durchgelattetes Großsegel (55 m²) mit 3 Reffleinen und Lazy-Jacks, Selbstwendefock (35 m²), 2 manuelle Winschen 46.2 STA am Steuerstand, hydraulische Steuerung mit 2 Ruderblättern und Notpinne.
- Ankerwinsch: Elektrische Ankerwinsch 1500W / 12V mit vertikaler Achse und 10-mm-Ankerkette. Beim Ankern mindestens einen Motor laufen lassen.
- Badeplattform & Heck: Breiter Durchgang am Heckspiegel zwischen den beiden Rümpfen mit Badeleiter und Heckdusche.
- Batterie & 12V: 12V-Bordnetz mit 2x 125A Lichtmaschinen, 2x Starterbatterien 110A (AGM) und 2x Verbraucherbatterien 140A (AGM). Batterie-Trennschalter befinden sich in den beiden Motorräumen, Hauptschalttafel am Kartentisch.
- Bilgepumpe & Sicherheit: Pro Rumpf 1 manuelle Bilgepumpe und 1 automatische Tauch-Bilgepumpe mit akustischem Alarm. Rettungsinsel im hinteren Querbalken verstaut.
- Pantry & Gasherd: 3-Flammen-Gasherd und Gasofen in der Pantry mit elektrischem Gas-Absperrventil (Solenoid-Schalter am Panel einschalten).
"""
}

def load_extra_pdfs() -> str:
    extra = []
    if os.path.isdir(PDF_FOLDER):
        for pdf_path in sorted(glob.glob(os.path.join(PDF_FOLDER, "*.pdf"))):
            try:
                reader = PdfReader(pdf_path)
                pages = []
                for idx, page in enumerate(reader.pages):
                    txt = (page.extract_text() or "").strip()
                    if txt:
                        pages.append(f"[Seite {idx + 1}] {txt}")
                if pages:
                    extra.append(f"=== ZUSATZ-PDF: {os.path.basename(pdf_path)} ===\n" + "\n".join(pages[:25]))
            except Exception as e:
                print(f"PDF-Lesefehler {pdf_path}: {e}")
    return "\n\n".join(extra)

EXTRA_PDF_TEXT = load_extra_pdfs()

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

KEYWORD_SYNONYMS = {
    "tiefgang": ["tiefgang", "maße", "draft", "gaz", "pescaggio", "kiel"],
    "anker": ["ankerwinsch", "anker", "windlass", "sidreno", "ancora", "kette"],
    "motor": ["motor", "tank", "diesel", "yanmar", "volvo", "gorivo", "motore", "fuel"],
    "schwarzwasser": ["schwarzwasser", "fäkalientank", "wc", "toilette", "black water", "crni tank", "acque nere", "seeventil"],
    "badeplattform": ["badeplattform", "heck", "bathing", "platforma", "plancetta"],
    "batterie": ["batterie", "12v", "strom", "lichtmaschine", "baterije", "batteries"],
    "bilge": ["bilgepumpe", "bilge", "lenzpumpe", "kaljužna", "sentina"],
    "gas": ["gasherd", "pantry", "küche", "gas", "stove", "štednjak", "fornello"]
}

def get_yacht_context(yacht_model: str) -> str:
    if yacht_model in YACHT_MANUALS:
        return YACHT_MANUALS[yacht_model]
    for key, val in YACHT_MANUALS.items():
        if key.lower() in (yacht_model or "").lower():
            return val
    return YACHT_MANUALS["Bavaria Cruiser 34"]

def keyword_fallback_search(query: str, lang: str, yacht_model: str) -> str:
    context = get_yacht_context(yacht_model)
    lines = [line.strip().lstrip("-* ") for line in context.splitlines() if line.strip() and not line.strip().endswith(":")]
    q_lower = query.lower()

    search_terms = [w for w in q_lower.split() if len(w) > 3]
    for synonyms in KEYWORD_SYNONYMS.values():
        if any(s in q_lower for s in synonyms):
            search_terms.extend(synonyms)

    matches = []
    for line in lines:
        score = sum(1 for term in set(search_terms) if term in line.lower())
        if score > 0:
            matches.append((score, line))

    matches.sort(key=lambda x: x[0], reverse=True)
    if matches:
        return f"{yacht_model}: {matches[0][1]}"

    default_msg = {
        "de": f"{yacht_model}: Bitte fragen Sie nach Tiefgang, Ankerwinsch, Motor & Tank, Schwarzwasser, Badeplattform, Batterie, Bilgepumpe oder Gasherd.",
        "hr": f"{yacht_model}: Molimo pitajte za gaz broda, sidreno vitlo, motor i gorivo, crni tank, platformu, baterije, kaljužnu pumpu ili plinski štednjak.",
        "en": f"{yacht_model}: Please ask about draft, anchor windlass, engine & fuel, black water tank, bathing platform, batteries, bilge pump, or gas stove.",
        "it": f"{yacht_model}: Chiedi informazioni su pescaggio, salpa ancora, motore e carburante, acque nere, plancetta bagno, batterie, pompa di sentina o fornello a gas."
    }
    return default_msg.get(lang, default_msg["de"])

def discover_available_models(encoded_key: str) -> list[str]:
    discovered = []
    for version in ("v1beta", "v1"):
        list_url = f"https://generativelanguage.googleapis.com/{version}/models?key={encoded_key}"
        try:
            with urllib.request.urlopen(list_url, timeout=8) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                for m in data.get("models", []):
                    methods = m.get("supportedGenerationMethods", [])
                    name = m.get("name", "")
                    if "generateContent" in methods and name.startswith("models/"):
                        short_name = name.replace("models/", "")
                        if "gemini" in short_name and "image" not in short_name and "tts" not in short_name and "live" not in short_name:
                            discovered.append(f"{version}/{short_name}")
        except Exception:
            pass
    return discovered

def call_gemini_rest(prompt: str, api_key: str) -> tuple[str, str]:
    encoded_key = urllib.parse.quote(api_key, safe="")
    candidates_list = [
        "v1beta/gemini-3.8-flash",
        "v1beta/gemini-3.5-flash-lite",
        "v1beta/gemini-4-hydrogen",
        "v1beta/gemini-2.5-flash",
        "v1/gemini-3.8-flash",
        "v1/gemini-2.5-flash",
    ]
    discovered = discover_available_models(encoded_key)
    for d in discovered:
        if d not in candidates_list:
            candidates_list.append(d)

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.2,
            "maxOutputTokens": 280
        }
    }
    last_error = "HTTP 404"
    for target in candidates_list:
        version, model_name = target.split("/", 1)
        url = f"https://generativelanguage.googleapis.com/{version}/models/{model_name}:generateContent?key={encoded_key}"
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                candidates = data.get("candidates", [])
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    text = "".join(p.get("text", "") for p in parts).strip()
                    if text:
                        return text, f"gemini ({model_name})"
        except urllib.error.HTTPError as e:
            err_body = ""
            try:
                err_body = e.read().decode("utf-8", errors="ignore")
            except Exception:
                pass
            if e.code == 404:
                last_error = f"404 ({model_name})"
                continue
            if "API_KEY_INVALID" in err_body:
                return "", "API_KEY_INVALID"
            if "SERVICE_DISABLED" in err_body:
                return "", "API_DISABLED"
            return "", f"HTTP {e.code}: {err_body[:100]}"
        except Exception as e:
            return "", type(e).__name__
    return "", last_error

@app.get("/", response_class=HTMLResponse)
async def get_index():
    with open("index.html", "r", encoding="utf-8") as f:
        return f.read()

@app.post("/api/ask")
async def api_ask(req: AskRequest):
    lang = req.lang if req.lang in LANG_NAMES else "de"
    yacht_model = (req.yacht_model or "Bavaria Cruiser 34").strip()
    query = (req.query or "").strip()

    if not query:
        return JSONResponse({"answer": "Bitte geben Sie eine Frage oder ein Suchwort ein.", "source": "eingabe"})

    if not GEMINI_API_KEY:
        return JSONResponse({
            "answer": keyword_fallback_search(query, lang, yacht_model),
            "source": "handbuch-direkt (kein API-Key)"
        })

    yacht_context = get_yacht_context(yacht_model)
    prompt = f"""
Du bist der digitale Skipper- und Bord-Assistent für Charter-Touristen in Dalmatien (Adria) auf offenem Meer.
Der Gast befindet sich ausschließlich auf folgender Yacht: {yacht_model}.
Beantworte die Frage des Gastes präzise auf Basis der Handbuchdaten dieser Yacht.

Wichtige Regeln:
1. Antworte vollständig in {LANG_NAMES[lang]}.
2. Formuliere die Antwort ruhig, praxisnah und kurz (maximal 3 Sätze), perfekt zum Vorlesen an Bord.
3. Verwende KEIN Markdown (keine Sternchen, keine Rauten, keine Listenpunkte) und KEINE Emojis, damit die Sprachausgabe sauber vorliest.
4. Nenne keine Daten von anderen Yacht-Modellen.

HANDBUCHDATEN FÜR {yacht_model}:
{yacht_context}

ZUSÄTZLICHE PDF-AUSZÜGE:
{EXTRA_PDF_TEXT[:8000]}

FRAGE / SUCHWORT DES GASTES:
{query}
"""

    answer, info = call_gemini_rest(prompt, GEMINI_API_KEY)
    if answer:
        return JSONResponse({"answer": answer, "source": info})

    return JSONResponse({
        "answer": keyword_fallback_search(query, lang, yacht_model),
        "source": f"handbuch-direkt ({info})"
    })
