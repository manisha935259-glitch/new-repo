"""Text + number helpers jo director, aligner aur checker teenon use karte hain.

Yahan sirf pure functions hain: caption ka shabd, number ka matlab, label banana.
Koi timing ka kaam yahan nahi.
"""
import difflib
import re

# Devanagari -> Latin (whisper Hindi mein likhe to bhi tulna ho sake).
DEV = {
    "अ": "a", "आ": "aa", "इ": "i", "ई": "ee", "उ": "u", "ऊ": "oo", "ऋ": "ri",
    "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au", "अं": "an", "अः": "ah",
    "ा": "a", "ि": "i", "ी": "ee", "ु": "u", "ू": "oo", "ृ": "ri", "ॄ": "ri",
    "े": "e", "ै": "ai", "ो": "o", "ौ": "au", "ं": "n", "ँ": "n", "ः": "h", "्": "",
    "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "n",
    "च": "ch", "छ": "chh", "ज": "j", "झ": "jh", "ञ": "n",
    "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n",
    "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n",
    "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m",
    "य": "y", "र": "r", "ल": "l", "व": "v", "श": "sh", "ष": "sh", "स": "s",
    "ह": "h", "ळ": "l", "क़": "k", "ख़": "kh", "ग़": "g", "ज़": "j",
    "फ़": "f", "ड़": "r", "ढ़": "rh", "ॉ": "o", "ॅ": "e", "़": "",
}
DEV_DIGITS = {"०": "0", "१": "1", "२": "2", "३": "3", "४": "4",
              "५": "5", "६": "6", "७": "7", "८": "8", "९": "9"}

# Hindi (roman) + English number shabd. Script mein "paanch" likha ho to bhi
# screen par number 5 hi dikhta hai.
NUMERALS = {
    "ek": 1, "do": 2, "teen": 3, "chaar": 4, "char": 4, "paanch": 5, "panch": 5,
    "chhah": 6, "chah": 6, "chhe": 6, "che": 6, "saat": 7, "aath": 8, "nau": 9,
    "das": 10, "dus": 10, "gyarah": 11, "barah": 12, "terah": 13, "chaudah": 14,
    "pandrah": 15, "solah": 16, "satrah": 17, "atharah": 18, "unnis": 19,
    "bees": 20, "tees": 30, "chalees": 40, "pachaas": 50, "pachas": 50,
    "saath": 60, "sattar": 70, "assi": 80, "nabbe": 90, "sau": 100,
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
    "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
    "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16,
    "seventeen": 17, "eighteen": 18, "nineteen": 19,
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60,
    "seventy": 70, "eighty": 80, "ninety": 90, "hundred": 100,
}

# Label se aage-peeche ka bharta (label chhota rahe).
FILLER = {"lagbhag", "about", "approximately", "around", "takriban", "karib",
          "almost", "nearly", "roughly", "hai", "hain", "tha", "thi"}

PUNCT = " \t\n,.;:?!()[]{}\"'*|+/-–—"


def clean(text):
    """Script ke [brackets] aur *emphasis* hata do (caption text wahi rehta hai)."""
    return re.sub(r"[\[\]*]", "", str(text or "")).strip()


def tokens(text):
    """Beat text -> [(word, emphasis)]. Caption ka text bilkul script jaisa.

    emphasis: 'name' ([Hubble Space Telescope]), 'key' (*shabd*) ya 'num'.
    """
    out, mode = [], None
    for raw in str(text or "").split():
        if "[" in raw:
            mode = "name"
        elif raw.lstrip("(\"'").startswith("*") and mode is None:
            mode = "key"
        word = clean(raw)
        if word:
            emphasis = mode or ("num" if any(c.isdigit() for c in word) else None)
            out.append((word, emphasis))
        if (mode == "name" and "]" in raw) or (
            mode == "key" and raw.rstrip(".,?!:;\"'").endswith("*")
        ):
            mode = None
    return out


def latin(text):
    """Devanagari ko latin mein (best effort)."""
    s = str(text or "")
    s = "".join(DEV_DIGITS.get(ch, ch) for ch in s)
    return "".join(DEV.get(ch, ch) for ch in s)


def norm_word(word):
    """Tulna ke liye: chhote letters, sirf a-z 0-9 aur dash."""
    s = latin(word).lower().replace("’", "'")
    s = re.sub(r"[^a-z0-9.]", "", s)
    return s.strip(".")


def skeleton(word):
    """Vowel hata kar dhancha: 'hubble' aur 'हबल' dono 'hbl'."""
    s = re.sub(r"[^a-z0-9]", "", latin(word).lower())
    s = re.sub(r"[aeiou]", "", s)
    return re.sub(r"(.)\1+", r"\1", s)


def sim(a, b):
    """Do shabdon ka milan 0..1 (skeleton pehle, phir poora shabd)."""
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    ka, kb = skeleton(a), skeleton(b)
    if ka and ka == kb:
        return 0.92
    r1 = difflib.SequenceMatcher(None, a, b).ratio()
    r2 = difflib.SequenceMatcher(None, ka, kb).ratio() if (ka and kb) else 0.0
    return max(r1, 0.95 * r2)


def estimate_times(toks, dur):
    """Fallback: whisper hi na mile to lambai ke hisaab se waqt baanto."""
    weights = [max(1.0, len(w) + 2 + (4 if w[-1] in ".?!" else 0)) for w, _ in toks]
    total = sum(weights) or 1.0
    out, t = [], 0.0
    for (word, emph), weight in zip(toks, weights):
        step = float(dur) * weight / total
        out.append({"text": word, "emphasis": emph, "start": round(t, 3),
                    "end": round(t + step, 3), "aligned": False})
        t += step
    return out


def numeric_core(token):
    """Token ke andar ka number: '1.7' -> 1.7, '95,' -> 95, '1990.' -> 1990."""
    m = re.search(r"-?\d+(?:\.\d+)?", str(token or ""))
    if not m:
        return None
    v = float(m.group())
    return int(v) if v.is_integer() else v


def word_number(token):
    """Bola gaya number: digit token ya number ka shabd (paanch/five)."""
    n = numeric_core(token)
    if n is not None:
        return n
    return NUMERALS.get(norm_word(token))


def numbers_in(value):
    """Data string ke saare number, kram se."""
    out = []
    for m in re.findall(r"-?\d[\d,]*(?:\.\d+)?", str(value)):
        n = float(m.replace(",", ""))
        out.append(int(n) if n.is_integer() else n)
    return out


def same(a, b):
    try:
        return abs(float(a) - float(b)) < 1e-9
    except (TypeError, ValueError):
        return False


def decimals(*nums):
    return 0 if all(isinstance(n, int) for n in nums) else 1


def _tidy(text):
    s = str(text or "").replace("+", " ")
    s = re.sub(r"\s+", " ", s)
    return s.strip(PUNCT)


def label_from_clause(clause, number, limit=5):
    """'lagbhag 13 billion saal purani roshni' + 13 -> 'billion saal purani roshni'."""
    words = [t for t in clean(clause).split() if not same(numeric_core(t), number)]
    while words and norm_word(words[0]) in FILLER:
        words.pop(0)
    label = _tidy(" ".join(words))
    return " ".join(label.split()[:limit])


def label_from_text(text, number, limit=5):
    """Number ke aage ka hissa: 'paanch spacewalks, yaani ...' -> 'spacewalks'."""
    toks = clean(text).split()
    for i, tok in enumerate(toks):
        found = numeric_core(tok)
        if found is None:
            found = NUMERALS.get(norm_word(tok))
        if not same(found, number):
            continue
        tail, stop = [], False
        for nxt in toks[i + 1:]:
            tail.append(nxt.strip(",;:?!\"'"))
            if nxt != nxt.rstrip(",.;:?!"):
                stop = True
            if stop or len(tail) >= limit:
                break
        while tail and norm_word(tail[-1]) in FILLER:
            tail.pop()
        label = _tidy(" ".join(tail))
        if label:
            return " ".join(label.split()[:limit])
    return ""


def label_has_number(label, number):
    """Label mein wahi number dobara aa raha hai? (design rule: nahi aana chahiye)"""
    return any(same(n, number) for n in numbers_in(label))
