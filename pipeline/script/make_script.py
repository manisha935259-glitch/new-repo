"""Topic + facts.md se Gemini 3.8 Flash script likhta hai, checker se jaanchta hai."""
import json
import os
import re
import sys
import time
from pathlib import Path

import requests

from check_script import WPS, check, report

ROOT = Path(__file__).resolve().parents[2]
MODEL = "gemini-3.8-flash"
URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"


def ask(system, messages, key):
    """Returns (text, status). status: ok | quota | error"""
    body = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": messages,
        "generationConfig": {"responseMimeType": "application/json", "maxOutputTokens": 32000},
    }
    headers = {"x-goog-api-key": key, "Content-Type": "application/json"}
    for _ in range(3):
        try:
            r = requests.post(URL, headers=headers, json=body, timeout=600)
        except requests.RequestException as e:
            print(f"  ! network: {type(e).__name__}")
            time.sleep(15)
            continue
        if r.status_code == 200:
            try:
                parts = r.json()["candidates"][0]["content"]["parts"]
                text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
                return text, "ok"
            except (KeyError, IndexError, ValueError, TypeError):
                print("  ! response khali ya blocked")
                return None, "error"
        msg = ""
        try:
            msg = str(r.json().get("error", {}).get("message", ""))[:200]
        except ValueError:
            pass
        print(f"  ! HTTP {r.status_code}: {msg}")
        if r.status_code == 429:
            return None, "quota"
        if r.status_code >= 500:
            time.sleep(20)
            continue
        return None, "error"
    return None, "error"


def user(text):
    return {"role": "user", "parts": [{"text": text}]}


def main(video_id):
    key = os.environ.get("GEMINI_KEY", "").strip()
    topic = os.environ.get("TOPIC", "").strip()
    minutes = float(os.environ.get("MINUTES") or 3)
    if not key or not topic:
        sys.exit("GEMINI_KEY secret ya topic nahi mila")
    vdir = ROOT / "src/videos" / video_id
    vdir.mkdir(parents=True, exist_ok=True)
    facts_path = vdir / "facts.md"
    facts = facts_path.read_text("utf-8") if facts_path.exists() else ""
    system = (ROOT / "pipeline/script/SCRIPT_RULES.md").read_text("utf-8")
    target = int(minutes * 60)

    msgs = [user(f"TOPIC: {topic}\nLENGTH: about {target} seconds (~{int(target * WPS)} words in total)\n"
                 f"FACTS:\n{facts or '(none given)'}\n\nWrite the script JSON now.")]
    best, E, W, info = None, [], [], {}
    for attempt in range(3):
        if attempt:
            time.sleep(13)
        print(f"Try {attempt + 1}/3")
        text, status = ask(system, msgs, key)
        if not text:
            if status == "quota":
                print("  ! Free limit khatam, thodi der ya kal dobara run karo.")
            break
        msgs.append({"role": "model", "parts": [{"text": text}]})
        try:
            s = json.loads(re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip()))
        except ValueError:
            msgs.append(user("Ye valid JSON nahi tha. Sirf poori valid JSON do."))
            continue
        s["target_sec"] = target
        E, W, info = check(s)
        best = s
        if not E:
            break
        msgs.append(user("In galtiyon ko theek karke poori JSON dobara do:\n- " + "\n- ".join(E)))

    if not best:
        sys.exit("Script nahi bani")
    (vdir / "script_draft.json").write_text(json.dumps(best, indent=2, ensure_ascii=False), "utf-8")
    rep = report(best, E, W, info)
    print(rep)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write("```\n" + rep + "\n```\n")


if __name__ == "__main__":
    main(sys.argv[1])
