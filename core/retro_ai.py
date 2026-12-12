import pyttsx3
import difflib
import json
import sympy as sp
import re
import qrcode

from pathlib import Path
from difflib import SequenceMatcher
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# ================== FILES ==================
# The knowledge file lives in data/, next to core/, so the bot works
# no matter which folder you run it from.
FILE_NAME = Path(__file__).resolve().parent.parent / "data" / "knowledge.json"

with open(FILE_NAME, "r", encoding="utf-8") as f:
    knowledge = json.load(f)

for key in ["meta", "personal", "tft", "archive", "generated"]:
    knowledge.setdefault(key, {})

# Questions are matched in lower case, so store the keys that way too.
for key in ["personal", "tft", "generated"]:
    knowledge[key] = {q.lower(): a for q, a in knowledge[key].items()}

def save_knowledge():
    with open(FILE_NAME, "w", encoding="utf-8") as f:
        json.dump(knowledge, f, indent=4, ensure_ascii=False)

# ================== VOICE ==================
_engine = None
_voice_ok = True

def speak(text):
    global _engine, _voice_ok
    print("AI:", text)
    if not _voice_ok:
        return
    try:
        if _engine is None:
            # No driver name: pyttsx3 picks the right one for the system
            # (sapi5 on Windows, nsss on macOS, espeak on Linux).
            _engine = pyttsx3.init()
            _engine.setProperty("rate", 150)
        _engine.say(text)
        _engine.runAndWait()
    except Exception:
        # No voice available: keep going with text only.
        _voice_ok = False

# ================== MATH ==================
def is_equation(text):
    return "=" in text and re.search(r"[0-9]", text)

MATH_WORDS = {"sqrt", "sin", "cos", "tan", "log", "ln", "exp", "pi"}

def is_math_question(text):
    lower = text.lower()
    # Needs a number and an operator between two values, like "2+3" or "x = 4".
    if not re.search(r"[0-9]", lower):
        return False
    if not re.search(r"[0-9a-z)]\s*[+\-*/^=]\s*[0-9a-z(]", lower):
        return False
    # Only single-letter variables (x, y) or known math words are allowed,
    # so "tft patch 16.3" or "set 10 comps" are not treated as math.
    words = re.findall(r"[a-z]+", lower)
    if not all(len(w) == 1 or w in MATH_WORDS for w in words):
        return False
    # Nothing but math characters.
    return bool(re.fullmatch(r"[0-9a-z\s+\-*/^().=,]+", lower))


def solve_math(text):
    try:
        if "=" in text:
            left, right = text.split("=", 1)
            expr = sp.Eq(sp.sympify(left), sp.sympify(right))
            solutions = sp.solve(expr)

            if solutions:
                return [f"The equation is {expr}", f"Solution: {solutions}"]
            else:
                return ["No solution found."]
        else:
            expr = sp.sympify(text)
            result = sp.simplify(expr)
            return [f"The expression is {expr}", f"Final answer is {result}"]
    except Exception:
        return ["Sorry, I couldn't solve this math problem."]
#-------------------------------- QR CODE ==================

def make_qrcode(data):
    img = qrcode.make(data)
    img.save("qrcode.png")
    return "qrcode.png"

# ================== INTENT ==================
def wants_details(text):
    return any(k in text.lower() for k in ["explain", "details", "more", "how"])

def is_learning_request(text):
    return any(k in text.lower() for k in ["teach", "learn", "remember"])

# ================== CLASSIFICATION ==================
def classify_question(text):
    lower = text.lower()
    if is_math_question(text):
        return "math"
    if any(w in lower for w in ["tft", "trait", "item", "comp", "augment", "build"]):
        return "tft"
    return "personal"

# ================== KNOWLEDGE EXPANSION ==================
def expand_knowledge():
    questions = list(knowledge["personal"].keys())
    answers = list(knowledge["personal"].values())

    if len(questions) < 2:
        return

    # Compare the questions only: two questions that mean the same thing
    # (e.g. "who created you" / "who is your creator") share their answers.
    vectorizer = TfidfVectorizer()
    X = vectorizer.fit_transform(questions)
    similarity = cosine_similarity(X)

    for i in range(len(questions)):
        for j in range(i + 1, len(questions)):
            if similarity[i][j] > 0.8 and answers[i] != answers[j]:
                if not isinstance(answers[i], str) or not isinstance(answers[j], str):
                    continue
                merged = answers[i] + " " + answers[j]
                knowledge["generated"][questions[i]] = merged
                knowledge["generated"][questions[j]] = merged

# ================== MATCHING ==================
def smart_match(user_input, keys):
    best = difflib.get_close_matches(user_input, keys, n=1, cutoff=0.6)
    if best:
        return best[0]

    for k in keys:
        if SequenceMatcher(None, user_input, k).ratio() > 0.75:
            return k
    return None

# ================== START ==================
def main():
    speak("Hello! I'm Retro. I learn, infer, and grow smarter over time. Type exit to quit.")

    while True:
        raw_input = input("You: ").strip()
        user_input = raw_input.lower()

        if user_input == "exit":
            expand_knowledge()
            save_knowledge()
            speak("Goodbye! My knowledge has expanded.")
            break
        # ---------- SIMPLE QR ----------
        if "qr" in user_input or "qrcode" in user_input or "كيو" in user_input:
            speak("give me the link for QR code")
            data = input("QR: ").strip()

            file_name = make_qrcode(data)
            speak(f"QR code created successfully as {file_name}")
            continue

        # ---------- Math ----------
        if is_math_question(raw_input):
            for step in solve_math(raw_input):
                speak(step)
            continue

        category = classify_question(user_input)
        source = knowledge["tft"] if category == "tft" else knowledge["personal"]

        all_keys = list(source.keys()) + list(knowledge["generated"].keys())
        match = smart_match(user_input, all_keys)

        if match:
            # The bot's own answer comes first; generated answers only fill gaps.
            if match not in source:
                speak(knowledge["generated"][match])
            else:
                answer = source[match]

                if isinstance(answer, dict):
                    if wants_details(user_input):
                        speak(answer.get("details", answer.get("short")))
                    else:
                        speak(answer.get("short"))
                else:
                    speak(answer)
        else:
            speak("I don't know that yet. Do you want to teach me?")
            teach = input("(yes/no): ").strip().lower()

            if teach == "yes":
                new_answer = input("Type the answer: ").strip()
                speak("Are you sure this information is correct?")
                confirm = input("(yes/no): ").strip().lower()

                if confirm == "yes":
                    source[user_input] = new_answer
                    save_knowledge()
                    speak("Got it. I learned something new.")
                else:
                    speak("Okay, I won't save it.")
            else:
                speak("Alright.")
# ================== END ==================


if __name__ == "__main__":
    main()
