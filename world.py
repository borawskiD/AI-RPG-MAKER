# generate_world_expanded.py
import os
import json
import re
import uuid
from datetime import datetime
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

MODEL = os.environ.get("MODEL")
ROOT_DIRECTORY = os.environ.get("ROOT_DIRECTORY", "default_folder")
TEMPERATURE = 0.85
MAX_TOKENS = 4500  # więcej miejsca na długi świat

SYSTEM_PROMPT = (
    "Jesteś narratorem fantasy i twórcą świata RPG. Twórz spójne, rozbudowane opisy miasta, okolic, budynków i polityki/gildii. "
    "Dodawaj historie, legendy, zależności i konflikty. Twórz JSON w formacie podanym w prompt, "
    "z dużą ilością szczegółów i ciekawymi nazwami."
)

JSON_STRUCTURE = {
    "city": "<nazwa i opis miasta>",
    "surroundings": [
        {"name": "<nazwa lokacji>", "description": "<opis lokacji z legendą, historią>"},
        # łącznie min. 5 lokacji
    ],
    "buildings": [
        {"name": "<nazwa budynku>", "description": "<opis budynku, jego znaczenie i historię>"},
        # łącznie min. 5 budynków
    ],
    "politics": [
        {"guild": "<nazwa gildii>", "role": "<co robi, zależności, konflikty z innymi>"},
        # min. 5 gildii
    ]
}

def make_client():
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        print("Nie znaleziono OPENAI_API_KEY!")
    return OpenAI(api_key=api_key) if api_key else OpenAI()

def extract_json(text):
    try:
        return json.loads(text)
    except Exception:
        m = re.search(r"\{.*\}", text, flags=re.DOTALL)
        if m:
            try:
                return json.loads(m.group(0))
            except:
                return None
        return None

def ask_model(client, prompt):
    resp = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role":"system","content":SYSTEM_PROMPT},
            {"role":"user","content":prompt}
        ],
        temperature=TEMPERATURE,
        max_tokens=MAX_TOKENS
    )
    text = resp.choices[0].message.content
    usage = getattr(resp.usage,"total_tokens",0)
    return text, usage

def save_world(data):
    os.makedirs(f"{ROOT_DIRECTORY}/world", exist_ok=True)
    world_id = str(uuid.uuid4())
    filename = f"{ROOT_DIRECTORY}/world/world_{world_id}.json"
    with open(filename,"w",encoding="utf-8") as f:
        json.dump(data,f,indent=4,ensure_ascii=False)
    print(f"Świat zapisany w pliku: {filename}")
    return filename

def main():
    client = make_client()
    prompt = (
        "Wygeneruj rozbudowany świat fantasy w JSON.\n"
        "Miasto: pełny opis, historia, architektura, mieszkańcy.\n"
        "Otoczenie: min. 5 lokacji, każda z legendą, historią lub ciekawym faktem.\n"
        "Budynki: min. 5 charakterystycznych budynków, ich znaczenie, mieszkańcy, historia.\n"
        "Polityka/gildie: min. 5 gildii, ich role, konflikty, zależności między nimi.\n"
        "Dodaj kilka ciekawostek i zależności między lokacjami, budynkami i gildiiami.\n"
        "Zwróć wyłącznie JSON w formacie:\n"
        "{'city':'','surroundings':[...],'buildings':[...],'politics':[...]}."
    )

    print("Generuję rozbudowany świat fantasy...")
    raw, tokens_used = ask_model(client, prompt)
    parsed = extract_json(raw)
    if not parsed:
        print("Błąd parsowania JSON. Surowa odpowiedź:\n", raw)
        return

    save_world(parsed)
    print(f"Całość użytych tokenów: {tokens_used}")
    print("Podgląd miasta:", parsed.get("city"))
    print("Liczba lokacji:", len(parsed.get("surroundings",[])))
    print("Liczba budynków:", len(parsed.get("buildings",[])))
    print("Liczba gildii:", len(parsed.get("politics",[])))

if __name__ == "__main__":
    main()
