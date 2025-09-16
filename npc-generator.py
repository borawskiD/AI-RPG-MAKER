# generate_npcs_graph.py
import os
import json
import re
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

MODEL = os.environ.get("MODEL")
ROOT_DIRECTORY = os.environ.get("ROOT_DIRECTORY", "default_folder")
TEMPERATURE = 0.85
MAX_TOKENS = 5000  # dużo miejsca na rozbudowane NPC i relacje

SYSTEM_PROMPT = (
    "Jesteś narratorem RPG i twórcą postaci. Twórz szczegółowe karty NPC w świecie fantasy. "
    "Każda karta zawiera: imię, nazwisko, rasę, wiek, wygląd, charakter, cechy, umiejętności, wady, marzenia, tajemnice. "
    "Twórz też relacje między NPC: przyjaźnie, rywalizacje, sojusze, konflikty. "
    "Opisuj postacie szczegółowo, spójnie, w klimacie fantasy. "
    "Zwracaj wyłącznie JSON: {'npcs':[...]}."
)

def make_client():
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        print("Nie znaleziono OPENAI_API_KEY!")
    return OpenAI(api_key=api_key) if api_key else OpenAI()

def extract_json(text):
    try:
        return json.loads(text)
    except:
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
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt}
        ],
        temperature=TEMPERATURE,
        max_tokens=MAX_TOKENS
    )
    text = resp.choices[0].message.content
    usage = getattr(resp.usage, "total_tokens", 0)
    return text, usage

def save_individual_npcs(npcs):
    saved_files = []
    relations = []

    # Tworzymy folder NPC w ROOT_DIRECTORY
    npc_folder = os.path.join(ROOT_DIRECTORY, "npcs")
    os.makedirs(npc_folder, exist_ok=True)

    for npc in npcs:
        # Nazwa pliku z imienia, nazwiska, rasy i wieku
        safe_name = f"{npc['name']}_{npc['surname']}_{npc['race']}_{npc['age']}".replace(" ", "_")
        filename = os.path.join(npc_folder, f"{safe_name}.json")
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(npc, f, indent=4, ensure_ascii=False)
        saved_files.append(filename)

        # Zbieramy relacje
        for rel in npc.get("relations", []):
            relations.append({
                "from": f"{npc['name']} {npc['surname']}",
                "to": rel["npc_name"],
                "type": rel["relation_type"]
            })

    # Zapis grafu relacji w tym samym folderze co NPC
    relations_file = os.path.join(npc_folder, "relations.json")
    with open(relations_file, "w", encoding="utf-8") as f:
        json.dump(relations, f, indent=4, ensure_ascii=False)

    print(f"💾 Zapisano {len(saved_files)} kart NPC oraz graf relacji w {relations_file}")
    return saved_files, relations_file

def load_world():
    world_files = sorted(os.listdir(f"{ROOT_DIRECTORY}/world"))
    if not world_files:
        print("Nie znaleziono plików świata w folderze /world!")
        return None
    latest_world = os.path.join(f"{ROOT_DIRECTORY}/world", world_files[-1])
    with open(latest_world, "r", encoding="utf-8") as f:
        return json.load(f)

def main():
    client = make_client()
    world = load_world()
    if not world:
        return

    prompt = (
            "Na podstawie tego świata generuj 10-15 unikalnych NPC. "
            "Świat: " + json.dumps(world) +
            "Twórz szczegółowe karty postaci z imieniem, nazwiskiem, rasą, wiekiem, wyglądem, charakterem, umiejętnościami, "
            "wrodzonymi talentami, wadami, marzeniami, tajemnicami. "
            "Każdy NPC powinien mieć także relacje z innymi NPC. "
            "⚠️ Dozwolone typy relacji są tylko z poniższego zbioru i żadne inne: "
            "['Przyjaźń', 'Sojusz', 'Rywalizacja', 'Konflikt', 'Wrogość', 'Nienawiść', 'Zemsta', 'Współpraca', 'Odmienne cele', 'neutral']. "
            "Dobieraj je w sposób spójny z charakterem i fabułą postaci. "
            "Zwróć JSON w formie {'npcs':[{'name':'','surname':'','race':'','age':,'appearance':'','character':'',"
            "'skills':[],'talents':[],'flaws':[],'dreams':[],'secrets':[],"
            "'relations':[{'npc_name':'','relation_type':''}]}]}"
    )

    print("Generuję karty NPC...")
    raw, tokens_used = ask_model(client, prompt)
    parsed = extract_json(raw)
    if not parsed or "npcs" not in parsed:
        print("Błąd parsowania JSON. Surowa odpowiedź:\n", raw)
        return

    save_individual_npcs(parsed["npcs"])
    print(f"Całość użytych tokenów: {tokens_used}")
    print("Podgląd pierwszego NPC:", parsed["npcs"][0]["name"])

if __name__ == "__main__":
    main()
