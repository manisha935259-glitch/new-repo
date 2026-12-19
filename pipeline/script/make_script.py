"""Topic se script: Groq (web search se facts) -> Gemini (script likhna) -> checker."""
import json
import os
import re
import sys
import time
from pathlib import Path

import requests

from check_script import WPS, check, report

ROOT = Path(__file__).resolve().parents[2]
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GEM_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.8-flash:generateContent"

# (model, tool_choice, max tokens): 400 aaye to agla tarika
GROQ_TRIES = [
    ("openai/gpt-oss-120b", "required", 3500),
    ("openai/gpt-oss-120b", "auto", 3500),
    ("openai/gpt-oss-20b", "required", 3000),
    ("openai/gpt-oss-20b", "auto", 3000),
]

RESEARCH_SYS = """You are a research assistant for a documentary. Use your web search tool to research the topic: prefer official sources (agency, university, government), check the latest status as of TODAY, and confirm key numbers in two sources when possible.
Output PLAIN TEXT only, under 900 words:
Line 1: "Latest dated event: <date + event>".
Then 30-40 bullets starting with "- ", one fact each, max 25 words, exact numbers and dates copied as the source writes them (no unit conversion, no own maths), ending with the source number like [2].
Cover: how it started, key events in order, key numbers, current status, what is expected next, and anything people commonly get wrong.
If only one source supports a number, add "(single source)".
Last: "SOURCES:" then one "[n] url" line per source."""


def groq_research(topic, extra, key):
    """Returns (text, urls). text None agar fail."""
    today = time.strftime("%d %B %Y")
    user = f"TODAY: {today}\nTOPIC: {topic}"
    if extra:
        user += f"\n\nTRUSTED NEWEST FACTS from the user (include them as bullets, source [user]):\n{extra}"
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    for i, (model, choice, max_tok) in enumerate(GROQ_TRIES):
        print(f"  groq try {i + 1}/{len(GROQ_TRIES)}: {model}, tool_choice={choice}")
        body = {
            "model": model,
            "messages": [{"role": "system", "content": RESEARCH_SYS}, {"role": "user", "content": user}],
            "tools": [{"type": "browser_search"}],
            "tool_choice": choice,
            "max_completion_tokens": max_tok,
        }
        try:
            r = requests.post(GROQ_URL, headers=headers, json=body, timeout=600)
        except requests.RequestException as e:
            print(f"  ! groq network: {type(e).__name__}")
            time.sleep(15)
            continue
        if r.status_code == 200:
            try:
                msg = r.json()["choices"][0]["message"]
            except (KeyError, IndexError, ValueError, TypeError):
                print("  ! groq response khali")
                continue
            text = re.sub(r"【[^】]*】", "", msg.get("content") or "").strip()
            if len(text) < 300:
                print("  ! jawab bahut chhota")
                continue
            urls = []
            for tool in msg.get("executed_tools") or []:
                for res in ((tool or {}).get("search_results") or {}).get("results") or []:
                    u = res.get("url") if isinstance(res, dict) else None
                    if u and u not in urls:
                        urls.append(u)
            return text, urls
        err, failed = "", ""
        try:
            e = r.json().get("error", {})
            err = str(e.get("message", ""))[:200]
            failed = str(e.get("failed_generation", ""))[:300]
        except ValueError:
            pass
        print(f"  ! groq HTTP {r.status_code}: {err}")
        if failed:
            print(f"    failed_generation: {failed}")
        if r.status_code in (413, 429):
            print("  ... 65 sec ruk kar dobara try")
            time.sleep(65)
        else:
            time.sleep(5)
    return None, []


def gemini(system, msgs, key):
    """Returns (text, status). status: ok | quota | error"""
    body = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": msgs,
        "generationConfig": {"responseMimeType": "application/json", "maxOutputTokens": 32000},
    }
    headers = {"x-goog-api-key": key, "Content-Type": "application/json"}
    for attempt in range(3):
        try:
            r = requests.post(GEM_URL, headers=headers, json=body, timeout=600)
        except requests.RequestException as e:
            print(f"  ! gemini network: {type(e).__name__}")
            time.sleep(15)
            continue
        if r.status_code == 200:
            try:
                parts = r.json()["candidates"][0]["content"]["parts"]
                return "".join(p.get("text", "") for p in parts if not p.get("thought")), "ok"
            except (KeyError, IndexError, ValueError, TypeError):
                print("  ! gemini response khali ya blocked")
                return None, "error"
        err = ""
        try:
            err = str(r.json().get("error", {}).get("message", ""))[:200]
        except ValueError:
            pass
        print(f"  ! gemini HTTP {r.status_code}: {err}")
        if r.status_code == 429:
            if attempt < 2:
                time.sleep(30)
                continue
            return None, "quota"
        if r.status_code >= 500:
            time.sleep(20)
            continue
        return None, "error"
    return None, "error"


def parse_json(text):
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    a, b = text.find("{"), text.rfind("}")
    if a < 0 or b <= a:
        raise ValueError("json nahi mila")
    return json.loads(text[a:b + 1])


def msg(role, text):
    return {"role": role, "parts": [{"text": text}]}


def main(video_id):
    gkey = os.environ.get("GROQ_KEY", "").strip()
    mkey = os.environ.get("GEMINI_KEY", "").strip()
    topic = os.environ.get("TOPIC", "").strip()
    extra = os.environ.get("EXTRA", "").strip()
    minutes = float(os.environ.get("MINUTES") or 3)
    if not mkey or not topic:
        sys.exit("GEMINI_KEY secret ya topic nahi mila")
    vdir = ROOT / "src/videos" / video_id
    vdir.mkdir(parents=True, exist_ok=True)
    facts_path = vdir / "facts.md"
    srcs = []

    if facts_path.exists():
        facts = facts_path.read_text("utf-8")
        if extra:
            facts += f"\n\n# Extra (user, newest)\n{extra}\n"
        print("facts.md pehle se hai, wahi use kar raha hoon")
    else:
        if not gkey:
            sys.exit("GROQ_KEY secret nahi mila")
        print("Facts dhundh raha hoon (Groq web search)...")
        text, urls = groq_research(topic, extra, gkey)
        if not text:
            sys.exit("Facts nahi bane, script nahi likhi (bina facts ke galat ho sakti hai)")
        srcs = urls
        facts = f"# Facts: {topic}\nGroq web search se bane. Galat lage to khud theek kar sakte ho.\n\n{text}\n"
        if urls:
            facts += "\n## Search sources\n" + "\n".join(f"- {u}" for u in urls[:20]) + "\n"
        facts_path.write_text(facts, "utf-8")
        print(f"facts.md bani ({len(facts.split())} words)")

    system = (ROOT / "pipeline/script/SCRIPT_RULES.md").read_text("utf-8")
    target = int(minutes * 60)
    words = int(target * WPS)
    prompt = (
        f"TOPIC: {topic}\nLENGTH: about {target} seconds. Aim for about {words} words in total; "
        f"fewer than {int(words * 0.9)} words is a failure.\n\n"
        "The research is already done for you: ignore any rule about doing your own web research. "
        "Use ONLY the FACTS below. Copy numbers exactly. No unit conversion or own maths unless both "
        "numbers are in FACTS. Put figures marked (single source) in 'verify'.\n\n"
        f"FACTS:\n{facts}\n\nWrite the script JSON now. Return only the JSON."
    )
    msgs = [msg("user", prompt)]
    best, E, W, info = None, [], [], {}
    for attempt in range(3):
        if attempt:
            time.sleep(5)
        print(f"Likh raha hoon (Gemini) try {attempt + 1}/3")
        text, status = gemini(system, msgs, mkey)
        if not text:
            if status == "quota":
                print("  ! Gemini limit khatam, thodi der baad dobara run karo.")
            break
        msgs.append(msg("model", text))
        try:
            s = parse_json(text)
        except ValueError:
            msgs.append(msg("user", "Ye valid JSON nahi tha. Sirf poori valid JSON do."))
            continue
        s["target_sec"] = target
        E, W, info = check(s)
        best = s
        fix = E + [w for w in W if w.startswith("length")]
        if not fix:
            break
        msgs.append(msg("user", "In galtiyon ko theek karke poori JSON dobara do:\n- " + "\n- ".join(fix)))

    if not best:
        sys.exit("Script nahi bani")
    allsrc = list(best.get("sources") or [])
    for u in srcs:
        if u not in allsrc:
            allsrc.append(u)
    best["sources"] = allsrc
    (vdir / "script_draft.json").write_text(json.dumps(best, indent=2, ensure_ascii=False), "utf-8")
    rep = report(best, E, W, info) + "\n\nFacts: src/videos/" + video_id + "/facts.md"
    print(rep)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write("```\n" + rep + "\n```\n")


if __name__ == "__main__":
    main(sys.argv[1])
