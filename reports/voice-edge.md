# Voice: edge-tts (Kokoro hataya) — beat 1 samples

Kokoro poori tarah nikal diya (code, dependencies, CI steps, samples). Ab voice **edge-tts**
se banti hai — free, koi API key/quota/signup nahi, GitHub Actions ke runner par chalti hai.

## 1. Voice ka naam — Remotion se hi

`manisha935259-glitch/Remotion` (public repo) ke `director.py` mein:

```python
VOICE = "hi-IN-MadhurNeural"
```

Poore git history mein yahi ek naam hai — `director.py` ke saare 11 revisions
(`d89c1c225` 2 Dec 2026 se `0b752e40` 15 Dec 2026 tak) check kiye, har jagah
`hi-IN-MadhurNeural`. Koi purana/alag voice nahi mila, isliye fallback ki zaroorat hi nahi padi.

## 2. Delivery (natural, robotic nahi)

| cheez | value |
| --- | --- |
| voice | `hi-IN-MadhurNeural` |
| rate | `+0%` default (samples mein −8 %, −4 %, +0 %) |
| synth | sentence-by-sentence (edge har vaakya alag bolta hai) |
| sentence pause | **0.25 s** |
| beat gap | **0.6 s** |
| edge trim | **0.15 s** dono sire (silence detect, peak ka 2 %) |
| loudness | **two-pass `loudnorm=I=-16:TP=-1.5:LRA=11`** (−16 LUFS, peak −1.5 dBTP) |
| format | 24 kHz mono 16-bit wav (mp3 se decode, koi resample nahi) |
| retry | connection/network error par 6, 12, 18 … s ruk kar 6 koshish |
| cache | `sha256(voice, rate, text, pauses, trim, loudnorm)` → `.cache/edge-tts/` (Actions cache) |

Koi speed-up nahi: rate wahi rehta hai jo `tts_text.json` ke `"rate"` mein hai.

## 3. Beat 1 ke samples (teen rate)

PR #11 ke branch par, workflow **Voice samples (edge-tts)** → artifacts + commit.

| rate | trim ke baad | bina trim | word stamps | LUFS (wav) | LUFS (mp3) | file |
| --- | --- | --- | --- | --- | --- | --- |
| `−8%` | **18.58 s** | 19.61 s | 32 | −16.38 | −16.95 | `reports/voice-samples/b01-ratem8.mp3` |
| `−4%` | **17.87 s** | 18.85 s | 32 | −16.40 | −16.88 | `reports/voice-samples/b01-ratem4.mp3` |
| `+0%` | **17.20 s** | 18.13 s | 32 | −16.41 | −16.90 | `reports/voice-samples/b01-ratep0.mp3` |

Lossless: `reports/voice-samples/wav/b01-rate{pm8,pm4,p0}.wav` · detail `reports/voice-samples/samples.json`.
Beat 1 = 4 vaakya, 32 shabd; audio mein 3 silence gaps mile (0.25 s wale) — pauses sach mein hain.

**Kokoro se tulna (wahi beat 1):** Kokoro `hm_omega` speed 1.0 → **14.10 s**.
Edge `+0%` → **17.20 s**, yaani **+22 % lamba**. MadhurNeural ki Hindi Kokoro se dheemi hai
(beat 1 par ~112 wpm vs 136 wpm). −4 % par 17.87 s, −8 % par 18.58 s.

## 4. Word timestamps — whisper ki jagah edge

edge-tts `boundary="WordBoundary"` par har shabd ka `offset`/`duration` deta hai, text
**Devanagari** mein hi (jaise `चौबीस`, `अप्रैल`, `उन्नीस`). `pipeline/voice/voice.py` inhe
`src/videos/<id>/edge_words.json` mein likhta hai, `pipeline/align.py` unhi se beato ke
waqt nikalta hai (Devanagari → Roman map se, wahi `tts_map.py`) — whisper sirf fallback
jab edge ke stamps kisi beat ko 60 % se kam cover karein.

Beat 1 ke sample stamps par nakli alignment (bina whisper):

```
roman 30 / 30  |  dev 32 / 32     (Kokoro+whisper par 486/490 = 99.2 % tha)
'24' 0.047 s · 'April' 0.609 s · '1990.' 1.159 s · 'Space' 3.777 s · 'Shuttle' 4.227 s
```

`word_times.json` ab `timing_source: edge | whisper | mixed` bhi likhta hai, aur
`check_sync.py` / `director.py` ka `source` column wahi dikhata hai (andaza hone par hi FAIL).

## 5. Kokoro ka safaya

| hataya | jagah |
| --- | --- |
| `kokoro_tts.py`, `kokoro_lock.json`, `sample_voices.py` | `pipeline/voice/` (delete) |
| torch / kokoro / misaki / phonemizer-fork / espeakng-loader pins | `pipeline/voice/requirements.txt` |
| Kokoro + torch install steps, HF-kokoro cache key | `voice.yml`, `pipeline.yml` |
| purane Kokoro samples (8 mp3 + 8 wav) | `reports/voice-samples/` (delete) |

Bachi hui dependency: `edge-tts==7.4.3` (+ `numpy`, `aiohttp`, `certifi`, `tabular`,
`typing-extensions`). Whisper (`faster-whisper`) sirf fallback ke liye hai — jab saare
beats edge ke stamps se ban jayein to whisper model download hi nahi hota.

## 6. Jo galat nikla aur theek kiya (problems)

1. **Pehle run mein 0 word stamps** — edge-tts ka default `boundary="SentenceBoundary"`
   hai; `boundary="WordBoundary"` pass karna zaroori tha (Remotion bhi yahi karta hai).
   Fix ke baad 32/32 stamps aaye.
2. **Commit step race** — samples workflow chalte hi push-trigger bhi chala, dono commit
   karna chahe to `git pull --rebase` conflict mein 3 retry ke baad fail (run 4 red).
   Ab teeno workflows (samples/voice/pipeline + design proof) `git reset --soft origin/<branch>`
   wale race-proof loop par hain — dobara conflict nahi hoga (locally test kiya).
3. **Single-pass loudnorm −14 LUFS par ruk raha tha** (synthetic test): ab do pass
   (measure → linear apply), aur lambai 50 ms se zyada badle to hard error (sync na toote).
   Result: −16.4 LUFS wav (mp3 encode ke baad −16.9).
4. **Lambai badhna** — `+0%` par video ~20 % lambi ho jayegi (Kokoro 215.4 s voice →
   ~262 s). Rate yahin tay karna hoga; robotic speed-up nahi karna, par `+5 %/+8 %` chaho to
   `tts_text.json` ka `"rate"` badal do (samples se pehle batana).

## 7. CI

| run | kya | nateeja |
| --- | --- | --- |
| 5 · `53272957318` · `c3c1741` | Voice samples (edge-tts) | ✅ (stamps 32, commit push ✅) |
| 6 · `53272957891` · `c3c1741` | Voice samples (push trigger) | ✅ |
| 8 · `53273611212` · `500ce8f` | Voice samples + `samples.json` stamps | ✅ · artifact `voice-samples-8` (2.7 MB) |
| 4 · `53272126446` · `71de7ae` | Voice samples (purana commit-step) | ❌ commit push race (fix ho gaya — upar point 2) |

Samples commit: **`b32434b`**. Poorn pipeline (15 beats, spec, render, preview) jaan-boojh kar
nahi chalayi — pehle rate chun lo, phir ek hi baar poori video banti hai.
