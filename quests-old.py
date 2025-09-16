# dialog_game.py
import os
import json
import re
import uuid
from datetime import datetime
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

# ---- KONFIG ----
MODEL = "gpt-4o-mini"
TEMPERATURE = 0.8
MAX_TOKENS = 3000  # zwiększony limit

SYSTEM_PROMPT = (
    "Jesteś narratorem/Mistrzem Gry dla tekstowego RPG. "
    "Zawsze odpowiadaj zgodnie z instrukcjami użytkownika i generuj tylko poprawny JSON. "
    "Twórz rozbudowane wypowiedzi czarodzieja (3-5 zdań), ton postaci spójny."
)

DEFAULT_SEED = """Czarodziej prosi bohatera o pomoc w zbieraniu składników do eliksiru.
Czarodziej jest uszczypliwy i ironiczny, lubi punktować cudze braki i niedostatki,
ale bardzo potrzebuje tej pomocy (choć stara się udawać, że wcale nie).
Jego wypowiedzi są kwieciste, pełne metafor, erudycji i wysokiego stylu –
jak ktoś oczytany i wykształcony, kto uważa się za lepszego od prostych śmiertelników.
Bohater jest natomiast człowiekiem "z krwi i kości": mówi prostym, czasem dosadnym językiem,
bez patosu i bez udawania. Może być ironiczny, sceptyczny lub obojętny.
"""

# ---- KLIENT ----
def make_client():
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        print("Nie znaleziono OPENAI_API_KEY w zmiennych środowiskowych!")
    return OpenAI(api_key=api_key) if api_key else OpenAI()

# ---- BEZPIECZNE PARSOWANIE JSON ----
def extract_json(text):
    try:
        return json.loads(text)
    except Exception:
        m = re.search(r"\{.*\}", text, flags=re.DOTALL)
        if m:
            try:
                return json.loads(m.group(0))
            except Exception:
                return None
        return None

# ---- WYSYŁANIE ZAPYTANIA ----
def ask_model(client, messages, model=MODEL, temperature=TEMPERATURE, max_tokens=MAX_TOKENS):
    resp = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=temperature,
        max_tokens=max_tokens
    )
    text = resp.choices[0].message.content
    usage = getattr(resp.usage, "total_tokens", 0)
    return text, usage

# ---- ZAPIS DO HISTORY ----
def save_history(log_lines, total_tokens):
    os.makedirs("history", exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"history/dialog_{timestamp}.txt"
    with open(filename, "w", encoding="utf-8") as f:
        f.write(f"TOTAL TOKENS USED: {total_tokens}\n\n")
        f.writelines(log_lines)
    print(f"\nCała konwersacja zapisana w: {filename}")

# ---- ZAPIS MISJI ----
def save_mission(player_id, npc_id, ingredients):
    os.makedirs("missions", exist_ok=True)
    mission_data = {
        "player_id": player_id,
        "npc_id": npc_id,
        "mission_name": "Zbiór składników do eliksiru",
        "goal": "Zbierz wszystkie składniki potrzebne czarodziejowi do przygotowania eliksiru",
        "ingredients": ingredients,
        "status": "active"
    }
    mission_file = f"missions/mission_{player_id}_{npc_id}.json"
    with open(mission_file, "w", encoding="utf-8") as f:
        json.dump(mission_data, f, indent=4, ensure_ascii=False)
    print(f"\nMission zapisano do pliku: {mission_file}")

# ---- GŁÓWNY FLOW ----
def main():
    client = make_client()
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": DEFAULT_SEED + "\n\nInstrukcja:\nGeneruj całą ścieżkę dialogową 5 tur w poprawnym JSON:\n"
            "{'scene':'<opis sceny>','dialogue':[{'npc_reply':'<3-5 zdań>','player_options':['<wypowiedź bohatera 1>','<wypowiedź bohatera 2>','<wypowiedź bohatera 3>']},...],'ingredients':[{'name':'','location':''}]}\n"
            "W turach 3–5 odpowiednie wypowiedzi bohatera mają [KONIEC] na końcu. Zwróć wyłącznie JSON."}
    ]

    log_lines = []
    total_tokens = 0

    # --- Wymuszanie poprawnego JSON ---
    for _ in range(3):
        print("Generuję całą ścieżkę dialogu...\n")
        raw, tokens_used = ask_model(client, messages)
        total_tokens += tokens_used
        parsed = extract_json(raw)
        if parsed:
            break
        print("Odpowiedź nie jest poprawnym JSON. Ponawiam...")
    else:
        print("Nie udało się wygenerować poprawnego JSON po 3 próbach. Surowa odpowiedź:\n", raw)
        return

    scene = parsed.get("scene", "").strip()
    dialogue = parsed.get("dialogue", [])
    ingredients = parsed.get("ingredients", [])

    player_id = str(uuid.uuid4())
    npc_id = str(uuid.uuid4())

    log_lines.append(f"SCENA:\n{scene}\n\n")
    print("SCENA:")
    print(scene)

    for turn_count, turn in enumerate(dialogue, start=1):
        npc_reply = turn.get("npc_reply", "").strip()
        options = turn.get("player_options", [])
        print("\nCzarodziej mówi:")
        print(npc_reply)
        log_lines.append(f"CZARODZIEJ: {npc_reply}\n")

        print("\nOpcje gracza:")
        for i, opt in enumerate(options, start=1):
            print(f"  {i}. {opt}")
            log_lines.append(f"OPCJA {i}: {opt}\n")
        log_lines.append("\n" + "="*50 + "\n\n")

        choice = input("\nWybierz opcję (1/2/3) lub 'q' by zakończyć: ").strip()
        if choice.lower() in ("q","quit","exit"):
            print("Koniec gry. Dzięki za test!")
            break
        if choice not in ("1","2","3"):
            print("Niepoprawny wybór — spróbuj ponownie.")
            continue

        idx = int(choice) - 1
        selected_text = options[idx]
        log_lines.append(f"GRACZ: {selected_text}\n")

        if "[KONIEC]" in selected_text:
            print("\nCzarodziej mówi:")
            print("Powodzenia! Lista składników znajduje się w Twoim ekwipunku.")
            log_lines.append("CZARODZIEJ: Powodzenia! Lista składników znajduje się w Twoim ekwipunku.\n")

            system_message = f"Dodano LISTĘ SKŁADNIKÓW do ekwipunku.\nSkładniki: {', '.join([i['name'] for i in ingredients])}\nZnajdziesz je w miejscach podanych w notatkach.\nMisja została dodana do dziennika misji."
            print("\nSYSTEM:", system_message)
            log_lines.append(f"SYSTEM: {system_message}\n")

            save_mission(player_id, npc_id, ingredients)
            break

    print("\nKoniec sesji.")
    save_history(log_lines, total_tokens)

if __name__ == "__main__":
    main()