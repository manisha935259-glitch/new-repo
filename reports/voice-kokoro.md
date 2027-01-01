# Voice: Gemini TTS → Kokoro-82M Hindi (offline)

Date: 2026-12-31 · Branch `arena/76fae8ec-new-repo` · PR #11 (**merge nahi**)
Status: **sample stage — voice ka intezaar** (regenerate nahi kiya, purani wav files waisi hain)

## 0. Branch

Naya branch nahi bana sakta: yeh session branch `arena/76fae8ec-new-repo` par pinned hai
(Arena isi branch se kaam track karta hai) aur branch ka naam badalna mana hai. Isliye sab
kaam usi branch par gaya, PR #11 khula hai, merge nahi kiya — aapke "APPROVED" ke bina merge
nahi hoga.

## 1. Kya badla

| Pehle | Ab |
| --- | --- |
| Gemini `gemini-3.8-flash-tts` (voice "Orus"), `GEMINI_KEY` chahiye | **Kokoro-82M** (`hexgrad/Kokoro-82M`), offline, koi key nahi |
| 429 quota, `MAX_CALLS`, "beat adhoori" resume logic | hata diya — har run saare beats banata hai, output deterministic |
| `cache.json` hash se purani wav skip | hata diya (koi cache/resume nahi) |
| text Roman Hinglish se seedha TTS | `src/videos/<id>/tts_text.json` (Devanagari) se TTS; `script.json` Roman hi |

Pinning (poore run ke liye): `pipeline/voice/requirements.txt` (`kokoro==0.9.4`,
`misaki[en]==0.9.4`, `torch==2.5.1`, `transformers==4.46.3`, `numpy==1.26.4`,
`phonemizer-fork==3.3.2`, `espeakng-loader==0.2.4`) + `pipeline/voice/kokoro_lock.json`
mein model/voice files ke **sha256** (pehli run ne lock banaya, uske baad har run check
hota hai — upstream badla to run red). Hindi G2P espeak-ng se aata hai jo `espeakng-loader`
wheel mein hi hai, isliye GitHub Actions mein kuch download karne ki zaroorat nahi.

Gemini sirf wahan bacha hai jahan wo pehle se tha: media ki vision relevance
(`pipeline/media/preflight.py`, `gate.py`) aur `convert_script.py`. Voice se kahin nahi.

Files: `pipeline/voice/kokoro_tts.py` (naya), `pipeline/voice/voice.py` (rewrite),
`pipeline/voice/sample_voices.py` (naya), `pipeline/voice/tts_text_check.py` (naya),
`pipeline/voice/requirements.txt`, `.github/workflows/voice-samples.yml` (naya),
`voice.yml` + `pipeline.yml` update, `SCRIPT_RULES.md` section 14,
`src/videos/hubble-telescope/tts_text.json` (15 beats, Devanagari).

## 2. Samples (CI run `53087034820`, commit `8cf2899`)

Sab kuch `reports/voice-samples/` mein hai — mp3 browser mein seedha chal jayega.

| voice | gender | Kokoro grade | beat 1 | numbers test | F0 (naapa) | files |
| --- | --- | --- | --- | --- | --- | --- |
| `hf_alpha` | female | C | 13.97 s | 15.90 s | ~202 Hz | `hf_alpha-b01.mp3` · `hf_alpha-nums.mp3` |
| `hf_beta` | female | C | 12.93 s | 14.50 s | ~183 Hz | `hf_beta-b01.mp3` · `hf_beta-nums.mp3` |
| `hm_omega` | male | C | 14.90 s | 17.00 s | ~129 Hz | `hm_omega-b01.mp3` · `hm_omega-nums.mp3` |
| `hm_psi` | male | C | 15.38 s | 16.85 s | ~132 Hz | `hm_psi-b01.mp3` · `hm_psi-nums.mp3` |

- Wav (lossless, 24 kHz mono) bhi wahin: `reports/voice-samples/wav/`.
- Report + phonemes: `reports/voice-samples/README.md`, `samples.json`.
- Milaapan: peak 0.60–0.70 (clipping nahi), RMS 0.074–0.104, chaaron voices saaf alag
  (female ~183–202 Hz, male ~126–133 Hz). Ye naap maine kiya hai, suna nahi — final
  faisla aapka.

## 3. Numbers aur English terms ki jaanch

`tts_text.json` ke `checks` se, espeak-hi phonemes (poori table
`reports/voice-samples/README.md` mein):

| kya | Roman (script) | Devanagari (TTS) | Nateeja |
| --- | --- | --- | --- |
| `24 April 1990` | `cˈɔːbis ˈApɹəl ˈeːk hˈʌɟaːɾ nˈɔːsˈɔː nˈʌbːeː` | `cɔːbˈiːs ʌpɾˈɛːl ʊnnˈiːs sˈɔː nˈʌbbeː` | dono sahi; Devanagari "unnis sau nabbe" (tareekh jaisa natural), Roman "ek hazaar nau sau nabbe" |
| `2.4 meter` | `dˈoː.cˈaːɾ mˈiːtə` | `dˈoː dˈʌʃəmˌələʋ cˈaːɾ mˈiːʈəɾ` | dono sahi ("do.chaar"); Roman meter English, TTS retroflex "meeTar" |
| `95 minute` | `pəncˈaːnəbˌeː mˈɪnɪt` | `pəɲcˈaːnʋˌeː mˈɪnəʈ` | dono "panchanve" |
| `1.7 million` | `ˈeːk.sˈaːt mˈɪliən` | `ˈeːk dˈʌʃəmˌələʋ sˈaːt mˈɪlɪjˌən` | dono sahi |
| `NASA` | `nˈasɐ` | `nˈaːsaː` | TTS saaf "naasa" |
| `3D` | `tˈiːn dˈiː` ("teen dee") | `tʰɾˈiɖˈi` ("three-dee") | **Roman galat** — Hinglish "three-D" chahiye, Devanagari sahi |
| `near-infrared` | `nˌiəɹˌɪnfɹəɹˈɛd` (English) | `nˈɪjɾˌɪnpʰɾaːɾˈeːɖ` (Hindi accent) | jaan-boojh kar Hindi accent |

Nateeja: digits Hindi mein sahi padhe jaate hain (espeak-hi khud "1990" → "ek hazaar nau sau
nabbe" karta hai), isliye **numbers koi problem nahi** — par "3D" jaisa digit+letter case Roman
mein galat padha jaata hai. English naam Devanagari mein Hindi-accented aate hain (yahi chahiye
tha); English term Roman mein zyada English lagta hai. Filhaal `tts_text.json` = Devanagari
(aapka rule), aur `checks` table har future script ke liye yahi jaanch dohraata hai.

## 4. Problems (honest)

1. **Beat 1 20 s ka nahi hai.** Beat 1 ka poora audio 12.9–15.4 s hai, isliye 20 s sample
   bharne ke liye maine kuch jodha nahi (kaatna bhi nahi pada). Lamba sample chahiye to
   beat 1 + `nums` line jodkar ek 28–32 s file bana sakta hoon.
2. **Har clip ke dono sire par ~0.52 s khamoshi** hai (chaaron voices mein lagbhag same).
   `voice.py` abhi 0.3 s gap jodta hai → do beats ke beech ~1.35 s chuppi ho jayegi. Voice
   chunne ke baad silence trim karna chahiye (lead ~0.08 s, tail ~0.15 s), warna video
   ~15-20 s lambi ho jayegi.
3. **Kokoro Hindi word timestamps nahi deta** (wo sirf English token path mein `pred_dur`
   deta hai). Isliye alignment pehle jaisa hi whisper (`faster-whisper`) se hoga — ab
   Devanagari audio par — aur **Devanagari → Roman captions** ka mapping naya kaam hai.
4. **Devanagari mein 5 beats ke shabd +2 hain** (number expand hote hain: 1990, 2.4, 1993,
   1.7). Alignment ko `map` chahiye hoga — `tts_text_check.py` har aise beat par WARN deta hai.
5. **Kokoro ka apna grade Hindi ke liye "C"** hai (English voices B/B- hain) — expectation
   set kar lena: Hindi thodi robotic ho sakti hai.
6. **Main audio sun nahi sakta** — verification phonemes + waveform naap (peak/RMS/F0/
   khamoshi) se ki hai. Awaaz pasand aaye ya na aaye, ye aapka call hai.
7. Pehli run ne `kokoro_lock.json` banaya (commit `8cf2899`); ab pins enforce hain.

## 5. Aage (aap voice ka naam bataein)

`tts_text.json` ka `"voice"` field set karke:
`hf_alpha` / `hf_beta` / `hm_omega` / `hm_psi` — phir:
1. `voice.py` se **saare 15 beats** dobara (purani Gemini wav replace hongi), silence trim.
2. `faster-whisper` se asli word timing (Devanagari), phir Devanagari → Roman caption mapping.
3. `check_sync.py`, `design_lint.py`, sirf tab director + preview.
4. `reports/design/batch3.md` + PR #11 body mein naye numbers.

Jab tak aap voice nahi batate, `voice.py` kuch nahi karta (purani wav files jaisi hain).
