# mission_expand_epic_v3.py
import os
import json
import re
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

MODEL = os.environ.get("MODEL")
ROOT_DIRECTORY = os.environ.get("ROOT_DIRECTORY", "default_folder")
TEMPERATURE = 0.85
MAX_TOKENS = 12000

SYSTEM_PROMPT = (
    "Jesteś mistrzem gry RPG i pisarzem fantasy. Twoim zadaniem jest rozbudować każdą misję "
    "w stylu powieściowym, epickim. Opis fabularny min. kilka akapitów, linie dialogu NPC i "
    "opcje gracza min. 5 zdań każda, pełne emocji i odniesień do historii bohatera i relacji z NPC. "
    "Cele i nagrody pozostają, ale możesz je epicko ubarwić. Zwróć wyłącznie poprawny JSON "
    "w formacie {\"missions\": [ ... ]}."
)

def make_client():
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("❌ Nie znaleziono OPENAI_API_KEY w zmiennych środowiskowych!")
    return OpenAI(api_key=api_key)

def clean_filename(text: str) -> str:
    text = re.sub(r"[^\w\s-]", "", text, flags=re.UNICODE)
    return text.strip().replace(" ", "_")

def safe_load_json(raw_text):
    raw_text = raw_text.strip()
    raw_text = re.sub(r"[\x00-\x1f]", "", raw_text)
    raw_text = re.sub(r"```json|```", "", raw_text)
    try:
        return json.loads(raw_text)
    except json.JSONDecodeError as e:
        print("❌ Błąd parsowania JSON:", e)
        print("Oto surowa odpowiedź AI (pierwsze 1000 znaków):")
        print(raw_text[:1000])
        return None

def expand_mission(client, world_json, npc_list, player_json, mission):
    npc_names = [f"{npc['name']} {npc['surname']}" for npc in npc_list]
    prompt = (
        f"Świat gry:\n{json.dumps(world_json, ensure_ascii=False)}\n\n"
        f"NPC:\n{json.dumps(npc_names, ensure_ascii=False)}\n\n"
        f"Bohater:\n{json.dumps(player_json, ensure_ascii=False)}\n\n"
        f"Rozwiń poniższą misję w EPICKĄ, powieściową wersję. "
        f"Każda linia dialogu min. 5 zdań. Zachowaj cele i nagrody, "
        f"rozbuduj opis fabularny i dialogi:\n"
        f"{json.dumps(mission, ensure_ascii=False)}\n\n"
        "⚠️ Zwróć wyłącznie poprawny JSON w formacie {\"missions\": [ ... ]}."
    )

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt}
        ],
        temperature=TEMPERATURE,
        max_tokens=MAX_TOKENS
    )

    raw = response.choices[0].message.content
    missions_expanded = safe_load_json(raw)
    if missions_expanded is None:
        return None
    # Zawsze zwracaj listę misji
    return missions_expanded.get("missions", [])


def save_mission(mission, folder=None):
    if folder is None:
        folder = os.path.join(ROOT_DIRECTORY, "missions_epic")

    # Tworzymy folder, jeśli nie istnieje
    os.makedirs(folder, exist_ok=True)

    mid = mission.get("id", "X")
    title = clean_filename(mission.get("title", "untitled"))
    filename = os.path.join(folder, f"mission_{mid}_{title}.json")

    with open(filename, "w", encoding="utf-8") as f:
        json.dump(mission, f, indent=4, ensure_ascii=False)

    print(f"💾 Zapisano {filename}")

def main():
    client = make_client()

    # Wczytaj świat
    world_files = [f for f in os.listdir(f"{ROOT_DIRECTORY}/world") if f.endswith(".json")]
    if not world_files:
        print("❌ Brak plików świata w /world")
        return
    latest_world_file = os.path.join(f"{ROOT_DIRECTORY}/world", sorted(world_files)[-1])
    with open(latest_world_file, "r", encoding="utf-8") as f:
        world_json = json.load(f)

    # Wczytaj NPC
    npc_list = []
    for nf in [f for f in os.listdir(f"{ROOT_DIRECTORY}/npcs") if f.endswith(".json") and f != "relations.json"]:
        with open(os.path.join(f"{ROOT_DIRECTORY}/npcs", nf), "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, dict):
                npc_list.append(data)

    # Wczytaj bohatera
    latest_player_file = sorted([f for f in os.listdir(f"{ROOT_DIRECTORY}/player") if f.endswith(".json")])[-1]
    with open(os.path.join(f"{ROOT_DIRECTORY}/player", latest_player_file), "r", encoding="utf-8") as f:
        player_json = json.load(f)

    # Wczytaj misje
    mission_list = []
    for mf in os.listdir(f"{ROOT_DIRECTORY}/missions"):
        if mf.endswith(".json"):
            with open(os.path.join(f"{ROOT_DIRECTORY}/missions", mf), "r", encoding="utf-8") as f:
                data = json.load(f)
                mission_list.append(data)

    # Sortowanie po ID misji
    mission_list.sort(key=lambda x: x.get("id", 0))

    all_expanded_missions = []

    for mission in mission_list:
        print(f"🔹 Rozwijam misję: {mission.get('title', mission.get('id'))}")
        expanded = expand_mission(client, world_json, npc_list, player_json, mission)
        if expanded:
            for m in expanded:
                save_mission(m)  # zapis po każdej misji
                all_expanded_missions.append(m)

    if all_expanded_missions:
        print("✅ Wszystkie misje zostały rozbudowane i zapisane.")
        print(json.dumps({"missions": all_expanded_missions}, indent=4, ensure_ascii=False))

if __name__ == "__main__":
    main()
