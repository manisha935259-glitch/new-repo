# Kokoro Hindi samples — hubble-telescope

Kokoro `kokoro==0.9.4` · model `hexgrad/Kokoro-82M` (sha256 pinned) · lang `h` (hi) · 24000 Hz · 114 vocab symbols

Banaya: 2027-01-01 04:32 UTC

## Files (beat 1 = 20 s tak, plus numbers/English test)

| voice | gender | grade | beat 1 (s) | poora beat 1 (s) | numbers (s) | mp3 |
| --- | --- | --- | --- | --- | --- | --- |
| `hf_alpha` | female | C | 13.97 | 13.97 | 15.9 | `reports/voice-samples/hf_alpha-b01.mp3` |
| `hf_beta` | female | C | 12.93 | 12.93 | 14.5 | `reports/voice-samples/hf_beta-b01.mp3` |
| `hm_omega` | male | C | 14.9 | 14.9 | 17.0 | `reports/voice-samples/hm_omega-b01.mp3` |
| `hm_psi` | male | C | 15.38 | 15.38 | 16.85 | `reports/voice-samples/hm_psi-b01.mp3` |

`<voice>-b01.mp3` = beat 1 (max 20 s), `<voice>-nums.mp3` = numbers/English test.

## Numbers aur English terms ki jaanch (espeak-hi phonemes)

| kya | Roman (script) | phonemes | TTS (Devanagari) | phonemes | Roman se alag? |
| --- | --- | --- | --- | --- | --- |
| date | `24 April 1990` | `cˈɔːbis ˈApɹəl ˈeːk hˈʌɟaːɾ nˈɔːsˈɔː nˈʌbːeː` | `चौबीस अप्रैल उन्नीस सौ नब्बे` | `cɔːbˈiːs ʌpɾˈɛːl ʊnnˈiːs sˈɔː nˈʌbbeː` | alag |
| decimal + unit | `2.4 meter` | `dˈoː.cˈaːɾ mˈiːtə` | `दो दशमलव चार मीटर` | `dˈoː dˈʌʃəmˌələʋ cˈaːɾ mˈiːʈəɾ` | alag |
| small number | `95 minute` | `pəncˈaːnəbˌeː mˈɪnɪt` | `पंचानवे मिनट` | `pəɲcˈaːnʋˌeː mˈɪnəʈ` | alag |
| big number | `1.7 million` | `ˈeːk.sˈaːt mˈɪliən` | `एक दशमलव सात मिलियन` | `ˈeːk dˈʌʃəmˌələʋ sˈaːt mˈɪlɪjˌən` | alag |
| english name | `Hubble Space Telescope` | `hˈʌbəl spˈAs tˈɛlɪskˌQp` | `हबल स्पेस टेलीस्कोप` | `hˈʌbəl spˈeːs ʈeːlˈiːskoːp` | alag |
| english name 2 | `Space Shuttle Discovery` | `spˈAs ʃˈʌtəl dɪskˈʌvəɹi` | `स्पेस शटल डिस्कवरी` | `spˈeːs ʃˈʌʈəl ɖˈɪskəʋɾi` | alag |
| acronym | `NASA` | `nˈasɐ` | `नासा` | `nˈaːsaː` | alag |
| english term | `near-infrared` | `nˌiəɹˌɪnfɹəɹˈɛd` | `नियर-इन्फ्रारेड` | `nˈɪjɾˌɪnpʰɾaːɾˈeːɖ` | alag |
| digits + letter | `3D` | `tˈiːn dˈiː` | `थ्री-डी` | `tʰɾˈiɖˈi` | alag |

## Problems

- Kokoro ke vocab ke bahar koi symbol nahi mila (saare phonemes model padh sakta hai).
- Hindi path mein Kokoro apne word timestamps nahi deta (wo sirf English ka token path deta hai) — alignment whisper se hi hoga.
- espeak-hi English shabd Devanagari se padhta hai, isliye English term ki pronunciation Hindi-accented hai (jaan-boojh kar).
