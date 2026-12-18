"""Topic se script: Groq gpt-oss-120b (browser search + likhna ek call mein), phir checker."""
import json
import os
import re
import sys
import time
from pathlib import Path

import requests

from check_script import WPS, check, report

ROOT = Path(__file__).resolve().parents[2]
URL = "https://api.groq.com/openai/v1/chat/completions"
MODEL = "openai/gpt-oss-120b"


def ask(messages, key, search=True):
    """Returns (text, source_urls, status). status: ok | quota | error"""
    body = {"model": MODEL, "messages": messages, "max_completion_tokens": 8000}
    if search:
        body["tools"] = [{"type": "browser_search"}]
        body["tool_choice"] = "required"
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    for attempt in range(3):
        try:
            r = requests.post(URL, headers=headers, json=body, timeout=600)
        except requests.RequestException as e:
            print(f"  ! network: {type(e).__name__}")
            time.sleep(15)
            continue
        if r.status_code == 200:
            try:
                msg = r.json()["choices"][0]["message"]
            except (KeyError, IndexError, ValueError, TypeError):
                print("  ! response khali")
                return None, [], "error"
            urls = []
            for tool in msg.get("executed_tools") or []:
                results = ((tool or {}).get("search_results") or {}).get("results") or []
                for res in results:
                    u = res.get("url") if isinstance(res, dict) else None
                    if u and u not in urls:
                        urls.append(u)
            return msg.get("content") or "", urls, "ok"
        err = ""
        try:
            err = str(r.json().get("error", {}).get("message", ""))[:250]
        except ValueError:
            pass
        print(f"  ! HTTP {r.status_code}: {err}")
        if r.status_code in (413, 429):
            if attempt < 2:
                print("  ... 45 sec ruk kar dobara try")
                time.sleep(45)
                continue
            return None, [], "quota"
        if r.status_code >= 500:
            time.sleep(20)
            continue
        return None, [], "error"
    return None, [], "error"


def parse_json(text):
    text = re.sub(r"【[^】]*】", "", text)  # citation marks hatao
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    a, b = text.find("{"), text.rfind("}")
    if a < 0 or b <= a:
        raise ValueError("json nahi mila")
    return json.loads(text[a:b + 1])


def main(video_id):
    key = os.environ.get("GROQ_KEY", "").strip()
    topic = os.environ.get("TOPIC", "").strip()
    extra = os.environ.get("EXTRA", "").strip()
    minutes = float(os.environ.get("MINUTES") or 3)
    if not key or not topic:
        sys.exit("GROQ_KEY secret ya topic nahi mila")
    vdir = ROOT / "src/videos" / video_id
    vdir.mkdir(parents=True, exist_ok=True)
    system = (ROOT / "pipeline/script/SCRIPT_RULES.md").read_text("utf-8")
    target = int(minutes * 60)
    today = time.strftime("%d %B %Y")

    prompt = (
        f"TODAY: {today}\nTOPIC: {topic}\n"
        f"LENGTH: about {target} seconds (~{int(target * WPS)} words in total)\n\n"
        "No FACTS are provided. First research the topic yourself with your web search tool: "
        "prefer official sources (agency, university, government), check the latest status as of TODAY, "
        "and confirm each number or date in at least two sources when you can. "
        "Then write the script using ONLY what you found (the FACTS rule above means your own research). "
        "Never invent or convert numbers. Put every figure supported by only one source in 'verify'. "
        'Add a top-level key "sources": [urls you used]. Do not put citation marks inside the text.\n'
    )
    if extra:
        prompt += f"\nTRUSTED NEWEST FACTS (from the user, prefer these):\n{extra}\n"
    prompt += "\nReturn only the JSON."

    msgs = [{"role": "system", "content": system}, {"role": "user", "content": prompt}]
    best, urls_all, E, W, info = None, [], [], [], {}
    for attempt in range(3):
        if attempt:
            time.sleep(5)
        print(f"Try {attempt + 1}/3")
        text, urls, status = ask(msgs, key, search=(attempt == 0))
        if not text:
            if status == "quota":
                print("  ! Groq limit (tokens/min ya din ki) khatam, thodi der baad dobara run karo.")
            break
        for u in urls:
            if u not in urls_all:
                urls_all.append(u)
        msgs.append({"role": "assistant", "content": text})
        try:
            s = parse_json(text)
        except ValueError:
            msgs.append({"role": "user", "content": "Ye valid JSON nahi tha. Sirf poori valid JSON do."})
            continue
        s["target_sec"] = target
        E, W, info = check(s)
        best = s
        if not E:
            break
        msgs.append({"role": "user", "content": "In galtiyon ko theek karke poori JSON dobara do:\n- "
                     + "\n- ".join(E)})

    if not best:
        sys.exit("Script nahi bani")
    srcs = list(best.get("sources") or [])
    for u in urls_all:
        if u not in srcs:
            srcs.append(u)
    best["sources"] = srcs
    (vdir / "script_draft.json").write_text(json.dumps(best, indent=2, ensure_ascii=False), "utf-8")
    rep = report(best, E, W, info)
    if srcs:
        rep += "\n\nSOURCES:\n" + "\n".join(f"- {u}" for u in srcs[:15])
    print(rep)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write("```\n" + rep + "\n```\n")


if __name__ == "__main__":
    main(sys.argv[1])
