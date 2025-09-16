# mission_generator_ai.py
import os
import json
import re
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

MODEL = os.environ.get("MODEL")
ROOT_DIRECTORY = os.environ.get("ROOT_DIRECTORY", "default_folder")
TEMPERATURE = 0.8
MAX_TOKENS = 12000

SYSTEM_PROMPT = (
    "Jesteś mistrzem gry RPG i tworzysz główną linię fabularną w świecie fantasy. "
    "Wygeneruj minimum 10 spójnych misji w formacie JSON, ponumerowanych od 1 wzwyż. "
    "Każda misja musi być obszerna, rozbudowana i zanurzona w świecie (świat, NPC, bohater). "
    "Każda misja zawiera: id, tytuł, quest_giver (NPC), description (długi opis), "
    "objectives (lista), dialogue (npc_lines + choices z player_choice i npc_response), "
    "connections (previous, next), rewards (lista). "
    "Fabuła musi łączyć się między misjami, tworząc spójną historię. "
    "Dialogi muszą nawiązywać do cech bohatera i relacji z NPC. "
    "⚠️ Zwróć wyłącznie poprawny JSON: tablica misji w obiekcie {\"missions\": [...]}."
)


def parse_ai_json(raw: str):
    # Usuń znaczniki ```json i ``` oraz spacje na początku i końcu
    raw = raw.strip()
    raw = re.sub(r"^```json", "", raw, flags=re.IGNORECASE).strip()
    raw = re.sub(r"```$", "", raw).strip()

    # Spróbuj parsować
    try:
        data = json.loads(raw)
        return data.get("missions", [])
    except json.JSONDecodeError as e:
        print("❌ Błąd parsowania JSON:", e)
        print("Surowa odpowiedź AI:")
        print(raw)
        return []

def make_client():
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("❌ Nie znaleziono OPENAI_API_KEY w zmiennych środowiskowych!")
    return OpenAI(api_key=api_key)

def clean_filename(text: str) -> str:
    """Usuwa niedozwolone znaki i spacje z nazw plików."""
    text = re.sub(r"[^\w\s-]", "", text, flags=re.UNICODE)
    return text.strip().replace(" ", "_")

def generate_missions(world_json, npc_list, player_json):
    client = make_client()
    npc_names = [f"{npc['name']} {npc['surname']}" for npc in npc_list]

    prompt = (
        f"Świat gry:\n{json.dumps(world_json, ensure_ascii=False)}\n\n"
        f"NPC:\n{json.dumps(npc_names, ensure_ascii=False)}\n\n"
        f"Bohater:\n{json.dumps(player_json, ensure_ascii=False)}\n\n"
        "Stwórz zestaw minimum 10 misji głównej linii fabularnej w formacie JSON, "
        "zgodnym z przykładem poniżej. Każda misja powinna być **bardzo rozbudowana** i fabularnie bogata, "
        "z długim opisem sytuacji, tłem świata, emocjami bohatera, jego przemyśleniami i decyzjami, "
        "oraz spójnym powiązaniem z poprzednimi i kolejnymi misjami. "
        "Dialogi muszą być szczegółowe, wielowątkowe, odzwierciedlać charakter bohatera, jego relacje z NPC, "
        "emocje i możliwe konflikty. Cele misji powinny być rozbudowane i zróżnicowane, "
        "a nagrody fabularnie uzasadnione. W każdym zadaniu uwzględnij elementy historii bohatera, "
        "jego umiejętności i ekwipunku. Fabuła ma prowadzić przez główną linię historii, "
        "tworząc spójną, epicką opowieść.\n\n"
        "Przykładowa struktura jednej misji:\n"
        "{\n"
        "  \"id\": 1,\n"
        "  \"title\": \"Tytuł misji\",\n"
        "  \"quest_giver\": \"Imię i nazwisko NPC\",\n"
        "  \"description\": \"Długi, fabularny opis misji, minimum kilka akapitów, z emocjami, opisem świata, "
        "przemyśleniami bohatera i napięciem...\",\n"
        "  \"objectives\": [\"Cel 1 opisany szczegółowo\", \"Cel 2 opisany szczegółowo\"],\n"
        "  \"dialogue\": {\n"
        "    \"npc_lines\": [\"Kilka linii dialogowych NPC, opis emocji i tonu głosu\"],\n"
        "    \"choices\": [\n"
        "      {\"player_choice\": \"Opcja bohatera z uwzględnieniem jego charakteru\", "
        "\"npc_response\": \"Szczegółowa reakcja NPC z emocjami i konsekwencjami\"}\n"
        "    ]\n"
        "  },\n"
        "  \"connections\": {\"previous\": null, \"next\": 2},\n"
        "  \"rewards\": [\"Nagroda fabularna lub przedmiot opisany w kontekście świata\"]\n"
        "}\n\n"
        "⚠️ Bardzo ważne: generuj wyłącznie poprawny JSON, w formie obiektu "
        "{\"missions\": [ {...}, {...}, ... ]}. Nie dodawaj żadnego tekstu przed lub po JSON."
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

    missions = parse_ai_json(raw)

    return missions

def save_missions(missions):
    os.makedirs(f"{ROOT_DIRECTORY}/missions", exist_ok=True)
    for mission in missions:
        mid = mission.get("id", "X")
        title = clean_filename(mission.get("title", f"mission_{mid}"))
        filename = f"{ROOT_DIRECTORY}/missions/mission_{mid}_{title}.json"
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(mission, f, indent=4, ensure_ascii=False)
        print(f"💾 Zapisano {filename}")

def main():
    # Wczytaj świat
    world_files = [f for f in os.listdir(f"{ROOT_DIRECTORY}/world") if f.endswith(".json")]
    if not world_files:
        print("❌ Brak plików świata w /world")
        return
    latest_world_file = os.path.join(f"{ROOT_DIRECTORY}/world", sorted(world_files)[-1])
    with open(latest_world_file, "r", encoding="utf-8") as f:
        world_json = json.load(f)

    # Wczytaj NPC
    npc_files = [f for f in os.listdir(f"{ROOT_DIRECTORY}/npcs") if f.endswith(".json") and f != "relations.json"]
    npc_list = []
    for nf in npc_files:
        with open(os.path.join(f"{ROOT_DIRECTORY}/npcs", nf), "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, dict):
                npc_list.append(data)

    # Wczytaj bohatera
    player_files = [f for f in os.listdir(f"{ROOT_DIRECTORY}/player") if f.endswith(".json")]
    if not player_files:
        print("❌ Brak pliku bohatera w /player")
        return
    latest_player_file = os.path.join(f"{ROOT_DIRECTORY}/player", sorted(player_files)[-1])
    with open(latest_player_file, "r", encoding="utf-8") as f:
        player_json = json.load(f)

    # Generuj misje
    missions = generate_missions(world_json, npc_list, player_json)
    if missions:
        save_missions(missions)
        print(json.dumps(missions, indent=4, ensure_ascii=False))

if __name__ == "__main__":
    main()