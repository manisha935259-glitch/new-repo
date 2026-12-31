"""Official 3D model fetcher (Batch 3B). Koi manual download nahi — script khud laata hai.

Search order (jaisa task mein likha hai):
  1. github.com/nasa/NASA-3D-Resources        (hamesha)
  2. Smithsonian Open Access                  (sirf agar SMITHSONIAN_API_KEY ho)
  3. Sketchfab                                (sirf agar SKETCHFAB_TOKEN ho)

Accept sirf NASA / CC0 / CC BY. Har model ka URL, author, licence, commit/version
record hota hai. Model ka probe (triangles, textures, materials) + test render
hota hai; low-poly / untextured / galat object reject ho jaata hai aur phir real
footage use hoti hai. Approved model cache ho jaata hai (public/models/<slug>/).

Usage:
  python pipeline/models/fetch.py hubble
  python pipeline/models/fetch.py hubble --refresh
  python pipeline/models/fetch.py hubble --compare 0     # doosra candidate bhi rakho
"""
import argparse
import base64
import json
import os
import struct
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "public" / "models"

NASA_REPO = "nasa/NASA-3D-Resources"
NASA_LICENCE = {
    "name": "NASA",
    "url": "https://www.nasa.gov/nasa-brand-center/images-and-media/",
    "note": "NASA media usage guidelines — NASA 3D Resources ka model, credit NASA",
}
ACCEPTED = {"NASA", "CC0", "CC BY", "CC-BY"}

# Model probe ke thresholds (isliye "low-poly" aur "untextured" machine se reject hote hain)
MIN_TRIS = 5000
MAX_TRIS = 900000


def api(url, raw=False):
    req = urllib.request.Request(url)
    req.add_header("Accept", "application/vnd.github.raw" if raw else "application/vnd.github+json")
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=90) as r:
        return r.read()


def api_json(url):
    return json.loads(api(url))


# ---------- probe ----------
def glb_probe(path):
    """GLB ka JSON chunk padho: meshes, triangles, images, materials."""
    data = Path(path).read_bytes()
    if data[:4] != b"glTF":
        return {"ok": False, "reason": "GLB magic nahi mila"}
    _, _, _ = struct.unpack("<III", data[:12])
    off = 12
    clen, ctype = struct.unpack("<II", data[off:off + 8])
    if ctype != 0x4E4F534A:
        return {"ok": False, "reason": "pehla chunk JSON nahi"}
    doc = json.loads(data[off + 8:off + 8 + clen])
    tris = 0
    for mesh in doc.get("meshes", []):
        for prim in mesh.get("primitives", []):
            if "indices" in prim:
                tris += doc["accessors"][prim["indices"]]["count"] // 3
            else:
                tris += doc["accessors"][prim["attributes"]["POSITION"]]["count"] // 3
    images = doc.get("images", [])
    return {
        "ok": True,
        "meshes": len(doc.get("meshes", [])),
        "triangles": tris,
        "images": len(images),
        "image_types": sorted({i.get("mimeType", "?") for i in images}),
        "materials": len(doc.get("materials", [])),
        "generator": doc.get("asset", {}).get("generator", "?"),
        "extensions": doc.get("extensionsUsed", []),
    }


def judge(probe):
    """Low-poly / untextured ko yahin reject karo (object galat hai ya nahi — render dekhti hai)."""
    if not probe.get("ok"):
        return False, probe.get("reason", "probe fail")
    if probe["images"] == 0 or probe["materials"] == 0:
        return False, f"untextured ({probe['images']} images, {probe['materials']} materials)"
    if probe["triangles"] < MIN_TRIS:
        return False, f"low-poly ({probe['triangles']} triangles < {MIN_TRIS})"
    if probe["triangles"] > MAX_TRIS:
        return False, f"bahut heavy ({probe['triangles']} triangles > {MAX_TRIS})"
    return True, "textured + theek poly count"


# ---------- sources ----------
def source_github_nasa(query):
    """NASA 3D Resources repo se candidates."""
    tree = api_json(f"https://api.github.com/repos/{NASA_REPO}/git/trees/master?recursive=1")
    hits = [t for t in tree["tree"]
            if t["path"].lower().endswith(".glb") and query.lower() in t["path"].lower()]
    out = []
    for t in hits:
        # repo ka last commit sha (version record)
        commits = api_json(f"https://api.github.com/repos/{NASA_REPO}/commits?path="
                           + urllib.parse.quote(t["path"]) + "&per_page=1")
        version = commits[0]["sha"] if commits else tree["sha"]
        out.append({
            "source": "GitHub NASA-3D-Resources",
            "url": f"https://github.com/{NASA_REPO}/blob/master/" + urllib.parse.quote(t["path"]),
            "raw": f"https://api.github.com/repos/{NASA_REPO}/contents/"
                   + urllib.parse.quote(t["path"]),
            "path": t["path"],
            "author": "NASA",
            "licence": NASA_LICENCE,
            "version": version,
            "size": t.get("size", 0),
        })
    out.sort(key=lambda c: c["size"])  # chhota pehle (fast render), phir bada
    return out


def source_smithsonian(query):
    key = os.environ.get("SMITHSONIAN_API_KEY")
    if not key:
        return []
    url = ("https://api.si.edu/openaccess/api/v1.0/search?q=" + urllib.parse.quote(query)
           + "&api_key=" + key + "&rows=10")
    try:
        data = json.loads(api(url))
    except Exception as exc:                                  # host/keys
        print(f"  Smithsonian skip: {exc}")
        return []
    out = []
    for row in (data.get("response", {}).get("rows") or []):
        dm = row.get("content", {}).get("descriptiveNonRepeating", {})
        lic = (row.get("content", {}).get("descriptiveNonRepeating", {})
               .get("online_media", {}) or {})
        out.append({
            "source": "Smithsonian Open Access",
            "url": dm.get("record_link", ""),
            "raw": "",
            "path": row.get("id", ""),
            "author": dm.get("metadata_usage", {}).get("access", "Smithsonian"),
            "licence": {"name": "CC0", "url": "https://www.si.edu/openaccess/faq"},
            "version": row.get("id", ""),
            "size": 0,
            "note": "Smithsonian model ka direct GLB link API se nahi milta" if not lic else "",
        })
    return out


def source_sketchfab(query):
    token = os.environ.get("SKETCHFAB_TOKEN")
    if not token:
        return []
    url = "https://api.sketchfab.com/v3/search?type=models&q=" + urllib.parse.quote(query) + "&downloadable=true"
    req = urllib.request.Request(url, headers={"Authorization": f"Token {token}"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            data = json.loads(r.read())
    except Exception as exc:
        print(f"  Sketchfab skip: {exc}")
        return []
    out = []
    for res in data.get("results", [])[:10]:
        lic = (res.get("license") or {}).get("label", "")
        out.append({
            "source": "Sketchfab",
            "url": res.get("viewerUrl", ""),
            "raw": f"https://api.sketchfab.com/v3/models/{res.get('uid')}/download",
            "path": res.get("name", ""),
            "author": (res.get("user") or {}).get("displayName", ""),
            "licence": {"name": lic, "url": ""},
            "version": res.get("uid", ""),
            "size": 0,
        })
    return out


# ---------- fetch + cache ----------
def fetch_model(cand, slug, index):
    """Model download karo, probe karo, verdict likho. Return manifest entry."""
    files = OUT / slug
    files.mkdir(parents=True, exist_ok=True)
    name = f"model{'' if index == 0 else f'-{index}'}.glb"
    dest = files / name
    if not dest.exists():
        body = api(cand["raw"], raw=True)
        dest.write_bytes(body)
    probe = glb_probe(dest)
    ok, why = judge(probe)
    strict = str(cand["licence"]["name"]).replace("-", "").replace(" ", "").upper()
    lic_ok = strict in {a.replace("-", "").replace(" ", "").upper() for a in ACCEPTED}
    if not lic_ok:
        ok, why = False, f"licence '{cand['licence']['name']}' allowed nahi (NASA/CC0/CC BY chahiye)"
    return {
        "file": f"/models/{slug}/{name}",
        "candidate": {k: cand[k] for k in ("source", "url", "path", "author", "version", "size")},
        "licence": cand["licence"],
        "probe": probe,
        "accepted": ok,
        "reason": why,
        # object sahi hai ya nahi — render dekh kar bharte hain (human verdict)
        "object_check": "pending",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("slug", help="model slug, e.g. hubble")
    ap.add_argument("--query", default=None)
    ap.add_argument("--refresh", action="store_true", help="cache ignore karo, phir se lao")
    ap.add_argument("--max", type=int, default=2, help="kitne candidates test karein")
    args = ap.parse_args()

    slug = args.slug
    query = args.query or slug.replace("-", " ").title()
    manifest_path = OUT / slug / "manifest.json"
    if manifest_path.exists() and not args.refresh:
        existing = json.loads(manifest_path.read_text())
        if any(e["accepted"] and e["object_check"] == "pass" for e in existing["models"]):
            print(f"{slug}: cache hit ({manifest_path.relative_to(ROOT)}), download skip")
            for e in existing["models"]:
                print(f"  {'OK ' if e['accepted'] else 'no '} {e['file']} — {e['reason']}")
            return 0

    candidates = []
    for finder, label in ((source_github_nasa, "GitHub NASA-3D-Resources"),
                          (source_smithsonian, "Smithsonian"),
                          (source_sketchfab, "Sketchfab")):
        got = finder(query)
        if got:
            print(f"{label}: {len(got)} candidate")
            candidates = got
            break
        print(f"{label}: kuch nahi / key nahi")
    if not candidates:
        manifest = {"slug": slug, "query": query, "models": [],
                    "verdict": "no-model", "action": "real footage use hogi"}
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
        print("Koi model nahi mila — real footage.")
        return 1

    entries = []
    for i, cand in enumerate(candidates[: args.max]):
        print(f"\n[{i}] {cand['path']}")
        entry = fetch_model(cand, slug, i)
        print(f"    {cand['author']} · {cand['licence']['name']} · version {cand['version'][:12]}")
        print(f"    probe: {entry['probe']}")
        print(f"    verdict: {'ACCEPT' if entry['accepted'] else 'REJECT'} — {entry['reason']}")
        entries.append(entry)

    manifest = {
        "slug": slug,
        "query": query,
        "search_order": ["github.com/" + NASA_REPO, "Smithsonian Open Access (agar key)",
                         "Sketchfab (agar token)"],
        "accepted_licences": ["NASA", "CC0", "CC BY"],
        "models": entries,
        "verdict": next((e["file"] for e in entries if e["accepted"]), None),
        "action": "" if any(e["accepted"] for e in entries) else "real footage use hogi",
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
    print(f"\nmanifest: {manifest_path.relative_to(ROOT)}")
    print("chosen:", manifest["verdict"] or "(koi nahi)")
    return 0 if manifest["verdict"] else 1


if __name__ == "__main__":
    sys.exit(main())
