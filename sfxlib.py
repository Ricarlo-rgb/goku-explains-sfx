#!/usr/bin/env python3
"""
Goku Explains sound library tool.

  ingest  <folder> --source NAME --licence ID   scan audio files, measure them, add to catalogue.csv
  search  [--category C] [--tags a,b] [--intensity 3-5] [--max-dur 2]   list matching sounds
  pick    same filters as search                pick one sound, respecting anti-repetition rules
  render  cues.json                             build the SFX + music stem for a video and log usage
  stats                                         counts per category against the 1,300 target
  sign    JOKE_KEY SOUND_ID                     reserve a sound as a signature effect for a recurring joke

Audio lives in library/ (never committed to GitHub). catalogue.csv, usage.csv and
signatures.json are plain text and safe to commit.
"""
import argparse, csv, json, os, random, re, subprocess, sys, hashlib, datetime
import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__))
CAT_FILE = os.path.join(ROOT, "catalogue.csv")
USAGE_FILE = os.path.join(ROOT, "usage.csv")
SIG_FILE = os.path.join(ROOT, "signatures.json")
SR = 48000
AUDIO_EXT = (".wav", ".flac", ".mp3", ".ogg", ".aif", ".aiff", ".m4a")

FIELDS = ["id", "file", "source", "licence", "category", "ucs_catid", "duration_s", "lufs",
          "peak_db", "attack_ms", "brightness", "intensity", "emotion", "movements", "tags",
          "signature", "times_used", "last_video", "notes"]

# Our 10 sound categories + music, with targets
TARGETS = {
    "anime_impacts_powerups": 150, "cartoon_movements": 200, "comedic_reactions": 150,
    "money_transactions": 100, "footsteps_clothing": 100, "ambience": 100,
    "cinematic_tension": 100, "transitions": 100, "object_interactions": 200,
    "awkward_unexpected": 100,
}

# Keyword rules are checked first (most specific wins), then the UCS category prefix
# used in Sonniss/BOOM/ASE filenames (e.g. "WHSHSwsh_...", "FEETConc_...").
KEYWORDS = [
    ("money_transactions", r"coin|cash|register|till|money|banknote|bill.?count|note.?count|atm|receipt|wallet|ka.?ching|credit.?card|card.?swipe|purse|piggy"),
    ("awkward_unexpected", r"cricket|crow|creak|squeak|burp|fart|cough|gulp|record.?scratch|tumbleweed|awkward|silence|throat|fly.?buzz"),
    ("comedic_reactions", r"boing|honk|slide.?whistle|spring|rimshot|kazoo|bonk|toon|cartoon|pop|squish|splat|gasp|laugh|wah"),
    ("anime_impacts_powerups", r"impact|punch|kick|hit|power|charge|aura|energy|explos|boom|blast|shockwave|zap|electric|magic|kamehameha|beam|rumble|crack"),
    ("transitions", r"transition|riser|rise|reverse|sweep|swell|downlifter|uplifter|stinger"),
    ("cinematic_tension", r"tension|drone|braam|heartbeat|suspense|dark|ominous|low.?hit|sub.?drop|pulse"),
    ("cartoon_movements", r"whoosh|swish|swoosh|zip|whip|swing|flap|dash|run.?by|pass.?by"),
    ("footsteps_clothing", r"footstep|step|walk|run|cloth|fabric|jacket|leather|shoe|glove|rustle"),
    ("ambience", r"ambien|amb_|room.?tone|wind|rain|forest|city|traffic|crowd|birds|night|office"),
    ("object_interactions", r"paper|page|book|door|drawer|glass|cup|mug|chair|desk|keyboard|mouse|phone|switch|button|plastic|wood|metal|tool|engine|car|tyre|tire|suspension|weight|dumbbell"),
]
UCS_PREFIX = {
    "AMB": "ambience", "WTHR": "ambience", "RAIN": "ambience", "BIRD": "ambience", "CROWD": "ambience",
    "FEET": "footsteps_clothing", "CLOTH": "footsteps_clothing", "LETHR": "footsteps_clothing",
    "WHSH": "cartoon_movements", "SWSH": "cartoon_movements", "MOVE": "cartoon_movements",
    "TOON": "comedic_reactions", "HORN": "comedic_reactions", "FART": "awkward_unexpected",
    "MAGC": "anime_impacts_powerups", "EXPL": "anime_impacts_powerups", "FGHT": "anime_impacts_powerups",
    "ELEC": "anime_impacts_powerups", "SCIFI": "anime_impacts_powerups", "DEST": "anime_impacts_powerups",
    "DSGN": "cinematic_tension", "DRONE": "cinematic_tension",
    "PAPR": "object_interactions", "DOOR": "object_interactions", "DRWR": "object_interactions",
    "GLAS": "object_interactions", "METL": "object_interactions", "WOOD": "object_interactions",
    "PLAS": "object_interactions", "TOOL": "object_interactions", "OBJ": "object_interactions",
    "SWCH": "object_interactions", "UI": "object_interactions", "MECH": "object_interactions",
    "VEH": "object_interactions", "MOTR": "object_interactions", "MACH": "object_interactions",
    "MUSC": "music",
}
DEFAULT_EMOTION = {
    "anime_impacts_powerups": "hype", "cartoon_movements": "playful", "comedic_reactions": "funny",
    "money_transactions": "reward", "footsteps_clothing": "neutral", "ambience": "setting",
    "cinematic_tension": "suspense", "transitions": "momentum", "object_interactions": "neutral",
    "awkward_unexpected": "awkward", "music": "music",
}
DEFAULT_MOVES = {
    "anime_impacts_powerups": "punch;power-up;slam;reveal", "cartoon_movements": "point;dash;turn;wave",
    "comedic_reactions": "double-take;fall;pop-in", "money_transactions": "pay;earn;count",
    "footsteps_clothing": "walk;gesture;sit", "ambience": "scene-establish",
    "cinematic_tension": "zoom-in;stare;build-up", "transitions": "cut;wipe;scene-change",
    "object_interactions": "pick-up;put-down;use", "awkward_unexpected": "pause;stare;cringe",
    "music": "bed",
}


# ---------- helpers ----------
def load_catalogue():
    if not os.path.exists(CAT_FILE):
        return []
    with open(CAT_FILE, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def save_catalogue(rows):
    with open(CAT_FILE, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in FIELDS})


def load_signatures():
    if os.path.exists(SIG_FILE):
        with open(SIG_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {}


def decode(path, rate=1.0):
    """Decode any audio file to mono float32 at SR. rate != 1 shifts pitch and speed together."""
    af = f"asetrate={int(SR * rate)},aresample={SR}" if abs(rate - 1) > 1e-3 else f"aresample={SR}"
    out = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-af", af, "-ac", "1", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(out, dtype=np.float32).copy()


def measure(path):
    x = decode(path)
    if len(x) == 0:
        return None
    dur = len(x) / SR
    peak = float(np.max(np.abs(x))) + 1e-9
    # integrated loudness via ffmpeg ebur128 (falls back to RMS for very short clips)
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", path, "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r)
    lufs = float(m[-1]) if m and dur > 0.4 else 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9) - 0.7
    env = np.abs(x)
    attack = int(np.argmax(env >= 0.9 * peak) / SR * 1000)
    seg = x[: min(len(x), SR * 2)]
    spec = np.abs(np.fft.rfft(seg * np.hanning(len(seg)))) if len(seg) > 64 else np.ones(2)
    freqs = np.fft.rfftfreq(len(seg), 1 / SR) if len(seg) > 64 else np.ones(2)
    centroid = float(np.sum(freqs * spec) / (np.sum(spec) + 1e-9))
    return dict(duration_s=round(dur, 3), lufs=round(float(lufs), 1), peak_db=round(20 * np.log10(peak), 1),
                attack_ms=attack, brightness=int(centroid))


def classify(name):
    low = name.lower()
    tok = re.match(r"([A-Z]{2,6})[A-Z]?[a-z]", name)
    ucs = name.split("_")[0] if tok else ""
    for cat, rx in KEYWORDS:
        if re.search(rx, low):
            return cat, ucs
    if tok:
        for pre, cat in UCS_PREFIX.items():
            if name.upper().startswith(pre):
                return cat, ucs
    return "uncategorised", ucs


def intensity(m):
    """1 (subtle) .. 5 (huge): louder, punchier and shorter-attack = more intense."""
    score = (m["lufs"] + 40) / 8 + (1.0 if m["attack_ms"] < 30 else 0) + (0.5 if m["peak_db"] > -3 else 0)
    return int(min(5, max(1, round(score))))


def tags_from(name):
    name = re.sub(r"(^|\s)\d+__.+?__", " ", name)  # drop Freesound "id__uploader__" prefix
    words = re.findall(r"[a-zA-Z]{3,}", re.sub(r"([a-z])([A-Z])", r"\1 \2", name))
    stop = {"wav", "mp3", "flac", "the", "and", "with", "sfx", "fx", "mono", "stereo", "khz", "bit"}
    return ";".join(sorted({w.lower() for w in words if w.lower() not in stop}))[:200]


def parse_range(s):
    if not s:
        return None
    a, _, b = s.partition("-")
    return int(a), int(b or a)


def filter_rows(rows, category=None, tags=None, inten=None, max_dur=None, min_dur=None, emotion=None, source=None):
    out = []
    for r in rows:
        if category and r["category"] != category:
            continue
        if source and r["source"] != source:
            continue
        if emotion and emotion not in r["emotion"]:
            continue
        if tags:
            note = r["notes"].split(":", 1)[-1].split("|")[0]  # title only, not the uploader's name
            words = set(re.findall(r"[a-z0-9]+", (r["tags"] + " " + note).lower()))
            if not all(any(w == t.lower() or w.startswith(t.lower()) for w in words) for t in tags):
                continue
        if inten and not (inten[0] <= int(r["intensity"] or 0) <= inten[1]):
            continue
        if max_dur and float(r["duration_s"]) > max_dur:
            continue
        if min_dur and float(r["duration_s"]) < min_dur:
            continue
        out.append(r)
    return out


def recent_videos(n):
    if not os.path.exists(USAGE_FILE):
        return {}
    with open(USAGE_FILE, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    vids = []
    for r in rows:
        if r["video"] not in vids:
            vids.append(r["video"])
    keep = set(vids[-n:])
    used = {}
    for r in rows:
        if r["video"] in keep:
            used.setdefault(r["sound_id"], set()).add(r["video"])
    return used


def choose(rows, query, used_in_video, cooldown_videos=3, rng=random):
    """Pick a sound: no signature effects, nothing used in this video, nothing used in the
    last `cooldown_videos` videos (relaxed if that leaves nothing), favour least-used."""
    sig_ids = {i for v in load_signatures().values() for i in (v if isinstance(v, list) else [v])}
    cands = filter_rows(rows, query.get("category"), query.get("tags"), parse_range(query.get("intensity")),
                        query.get("max_dur"), query.get("min_dur"), query.get("emotion"), query.get("source"))
    cands = [r for r in cands if r["id"] not in sig_ids and r["id"] not in used_in_video]
    recent = recent_videos(cooldown_videos)
    fresh = [r for r in cands if r["id"] not in recent]
    pool = fresh or cands
    if not pool:
        return None
    weights = [1.0 / (1 + int(r["times_used"] or 0)) for r in pool]
    return rng.choices(pool, weights=weights, k=1)[0]


def split_takes(path, gap=0.35, floor_db=-45, min_len=0.08):
    """Split a multi-take file (common in Sonniss/BOOM) at silences. Returns new file paths."""
    x = decode(path)
    hop = int(0.01 * SR)
    env = np.array([np.max(np.abs(x[i:i + hop])) for i in range(0, len(x), hop)]) + 1e-9
    loud = 20 * np.log10(env) > floor_db
    takes, start, quiet = [], None, 0
    for i, on in enumerate(loud):
        if on:
            start = i if start is None else start
            quiet = 0
        elif start is not None:
            quiet += 1
            if quiet * 0.01 >= gap:
                takes.append((start, i - quiet + 1)); start, quiet = None, 0
    if start is not None:
        takes.append((start, len(loud)))
    takes = [(s, e) for s, e in takes if (e - s) * 0.01 >= min_len]
    if len(takes) < 2:
        return []
    base, _ = os.path.splitext(path)
    outs = []
    for n, (s, e) in enumerate(takes, 1):
        out = f"{base}_take{n:02d}.wav"
        a0, a1 = max(0, s * hop - int(0.01 * SR)), min(len(x), e * hop + int(0.05 * SR))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-af",
                        f"atrim=start={a0 / SR:.4f}:end={a1 / SR:.4f},asetpts=N/SR/TB", out], check=True)
        outs.append(out)
    return outs


# ---------- commands ----------
def cmd_ingest(a):
    if a.split_takes:
        for dp, _, files in os.walk(a.folder):
            for fn in sorted(files):
                if fn.lower().endswith(AUDIO_EXT) and "_take" not in fn:
                    full = os.path.join(dp, fn)
                    outs = split_takes(full)
                    if outs:
                        os.makedirs(os.path.join(dp, "_multitake_originals"), exist_ok=True)
                        os.replace(full, os.path.join(dp, "_multitake_originals", fn))
                        print(f"  split {fn} into {len(outs)} takes")
    rows = load_catalogue()
    known = {r["file"] for r in rows}
    added = 0
    for dp, _, files in os.walk(a.folder):
        if "_multitake_originals" in dp:
            continue
        for fn in sorted(files):
            if not fn.lower().endswith(AUDIO_EXT):
                continue
            full = os.path.join(dp, fn)
            rel = os.path.relpath(full, ROOT).replace("\\", "/")
            if rel in known:
                continue
            try:
                m = measure(full)
            except subprocess.CalledProcessError:
                print("  skipped (unreadable):", rel)
                continue
            if not m:
                continue
            folder_hint = os.path.relpath(dp, a.folder).replace(os.sep, " ")
            cat, ucs = classify(fn if a.category is None else fn)
            folder_cat = os.path.basename(dp)
            if a.category:
                cat = a.category
            elif folder_cat in TARGETS or folder_cat == "music":
                cat = folder_cat  # hand-sorted folders win over filename guesses
            elif cat == "uncategorised":
                cat, _ = classify(folder_hint + " " + fn)
            sid = hashlib.sha1(rel.encode()).hexdigest()[:8]
            rows.append(dict(id=sid, file=rel, source=a.source, licence=a.licence, category=cat, ucs_catid=ucs,
                             intensity=intensity(m), emotion=DEFAULT_EMOTION.get(cat, ""),
                             movements=DEFAULT_MOVES.get(cat, ""), tags=tags_from(folder_hint + " " + fn),
                             signature="", times_used=0, last_video="", notes="", **m))
            known.add(rel)
            added += 1
    save_catalogue(rows)
    print(f"Added {added} sounds. Catalogue now has {len(rows)}.")


def cmd_search(a):
    rows = filter_rows(load_catalogue(), a.category, a.tags.split(",") if a.tags else None,
                       parse_range(a.intensity), a.max_dur, a.min_dur, a.emotion, a.source)
    for r in rows[: a.limit]:
        print(f'{r["id"]}  {r["category"]:<24} int{r["intensity"]}  {float(r["duration_s"]):5.2f}s  '
              f'used {r["times_used"]}x  {r["file"]}')
    print(f"{len(rows)} match(es)")


def cmd_pick(a):
    q = dict(category=a.category, tags=a.tags.split(",") if a.tags else None, intensity=a.intensity,
             max_dur=a.max_dur, min_dur=a.min_dur, emotion=a.emotion, source=a.source)
    r = choose(load_catalogue(), q, set())
    print(json.dumps(r, indent=2) if r else "No sound matches that query.")


def place(mix, clip, t, gain_db=0.0, fade_out=0.0, pan=0.0):
    start = int(t * SR)
    if start >= len(mix):
        return
    clip = clip[: len(mix) - start] * (10 ** (gain_db / 20))
    if fade_out > 0:
        n = min(len(clip), int(fade_out * SR))
        clip[-n:] *= np.linspace(1, 0, n)
    l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    mix[start:start + len(clip), 0] += clip * l * np.sqrt(2)
    mix[start:start + len(clip), 1] += clip * r * np.sqrt(2)


def cmd_render(a):
    """cues.json -> <video>_sfx.wav (+ <video>_music.wav) and usage log.
    Each cue: {"t": seconds, "id": "..."} or {"t": s, "query": {...}} or {"t": s, "signature": "joke_key"},
      optional "layers": n (stack n different sounds from the query) or a list of queries
      (one sound from each, e.g. fabric snap + glove + air whoosh),
      "gain_db", "pan" (-1..1), "vary": semitone range for random pitch/speed (default 1.5; 0 = off),
      "max_len": seconds to trim to.
    Music cue: {"t": s, "music": {query} or "id", "until": s, "stop": "hard"|"fade", "gain_db": -18,
      "fade_in": 0.3} - "hard" cuts dead with a 15 ms de-click, for the joke stops."""
    spec = json.load(open(a.cues, encoding="utf-8"))
    video, length = spec["video"], float(spec["duration"])
    rng = random.Random(spec.get("seed", video))
    rows = load_catalogue()
    by_id = {r["id"]: r for r in rows}
    sigs = load_signatures()
    sfx = np.zeros((int(length * SR), 2), dtype=np.float32)
    mus = np.zeros_like(sfx)
    used, log = set(), []

    def resolve(cue):
        if "id" in cue:
            return [by_id[cue["id"]]]
        if "signature" in cue:
            ids = sigs[cue["signature"]]
            ids = ids if isinstance(ids, list) else [ids]
            return [by_id[i] for i in ids]
        picks = []
        layers = cue.get("layers", 1)
        # "layers": 3 -> three different sounds from the same query
        # "layers": [{query}, {query}, ...] -> one sound from each query, stacked
        queries = layers if isinstance(layers, list) else [cue["query"]] * int(layers)
        for qi in queries:
            r = choose(rows, qi, used | {p["id"] for p in picks}, a.cooldown, rng)
            if r:
                picks.append(r)
        if len(picks) < len(queries):
            print(f"  ! cue at {cue['t']}s: found {len(picks)} of {len(queries)} layers")
        return picks

    for cue in spec.get("cues", []):
        if "music" in cue:
            m = cue["music"]
            r = by_id[m] if isinstance(m, str) else choose(rows, dict(m, category="music"), used, a.cooldown, rng)
            if not r:
                print(f"  ! no music for cue at {cue['t']}s")
                continue
            x = decode(os.path.join(ROOT, r["file"]))
            end = float(cue.get("until", length))
            x = x[: int((end - cue["t"]) * SR)]
            fi = int(float(cue.get("fade_in", 0.3)) * SR)
            if fi:
                x[:fi] *= np.linspace(0, 1, min(fi, len(x)))[: len(x[:fi])]
            place(mus, x, cue["t"], cue.get("gain_db", -18), 0.015 if cue.get("stop", "hard") == "hard" else 1.5)
            used.add(r["id"])
            log.append((r, cue["t"], "music"))
            continue
        picks = resolve(cue)
        if not picks:
            print(f"  ! nothing matched cue at {cue['t']}s: {cue.get('query')}")
            continue
        is_sig = "signature" in cue
        for i, r in enumerate(picks):
            vary = 0 if is_sig else float(cue.get("vary", 1.5))
            rate = 2 ** (rng.uniform(-vary, vary) / 12) if vary else 1.0
            x = decode(os.path.join(ROOT, r["file"]), rate)
            if cue.get("max_len"):
                x = x[: int(cue["max_len"] * SR)]
                x[-min(len(x), 480):] *= np.linspace(1, 0, min(len(x), 480))
            layer_gain = cue.get("gain_db", -6) - (3 * i if i else 0)
            place(sfx, x, cue["t"] + 0.004 * i * rng.random(), layer_gain, 0, cue.get("pan", 0))
            used.add(r["id"])
            log.append((r, cue["t"], "signature" if is_sig else "sfx"))

    out_dir = os.path.join(ROOT, "renders")
    os.makedirs(out_dir, exist_ok=True)
    for name, buf in (("sfx", sfx), ("music", mus)):
        if not np.any(buf):
            continue
        pk = np.max(np.abs(buf))
        if pk > 0.89:  # keep 1 dB of headroom, never clip
            buf *= 0.89 / pk
        path = os.path.join(out_dir, f"{video}_{name}.wav")
        pcm = (buf * 32767).astype("<i2").tobytes()
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "s16le", "-ar", str(SR), "-ac", "2", "-i", "-", path],
                       input=pcm, check=True)
        print("  wrote", os.path.relpath(path, ROOT))

    if not a.dry_run:
        new = not os.path.exists(USAGE_FILE)
        with open(USAGE_FILE, "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if new:
                w.writerow(["date", "video", "time_s", "sound_id", "kind", "file"])
            for r, t, kind in log:
                w.writerow([datetime.date.today().isoformat(), video, t, r["id"], kind, r["file"]])
        counts = {}
        for r, _, _ in log:
            counts[r["id"]] = counts.get(r["id"], 0) + 1
        for r in rows:
            if r["id"] in counts:
                r["times_used"] = int(r["times_used"] or 0) + counts[r["id"]]
                r["last_video"] = video
        save_catalogue(rows)
    print(f"  {len(log)} sounds placed in {video}")


def cmd_stats(a):
    rows = load_catalogue()
    have = {}
    for r in rows:
        have[r["category"]] = have.get(r["category"], 0) + 1
    print(f'{"category":<26}{"have":>6}{"target":>8}')
    for c, t in TARGETS.items():
        print(f"{c:<26}{have.get(c, 0):>6}{t:>8}{'  ✓' if have.get(c, 0) >= t else ''}")
    for c in sorted(set(have) - set(TARGETS)):
        print(f"{c:<26}{have[c]:>6}")
    print(f'{"TOTAL (sfx)":<26}{sum(have.get(c, 0) for c in TARGETS):>6}{sum(TARGETS.values()):>8}')


def cmd_sign(a):
    sigs = load_signatures()
    ids = a.sound_ids
    sigs[a.joke] = ids if len(ids) > 1 else ids[0]
    json.dump(sigs, open(SIG_FILE, "w", encoding="utf-8"), indent=2)
    rows = load_catalogue()
    for r in rows:
        if r["id"] in ids:
            r["signature"] = a.joke
    save_catalogue(rows)
    print(f"Reserved {', '.join(ids)} for '{a.joke}'. They will only play when a cue asks for that signature.")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd", required=True)
    i = sp.add_parser("ingest"); i.add_argument("folder"); i.add_argument("--source", required=True)
    i.add_argument("--licence", required=True); i.add_argument("--category")
    i.add_argument("--split-takes", action="store_true", help="split multi-take files at silences first")
    for name in ("search", "pick"):
        s = sp.add_parser(name)
        s.add_argument("--category"); s.add_argument("--tags"); s.add_argument("--intensity")
        s.add_argument("--max-dur", type=float); s.add_argument("--min-dur", type=float)
        s.add_argument("--emotion"); s.add_argument("--source"); s.add_argument("--limit", type=int, default=40)
    r = sp.add_parser("render"); r.add_argument("cues"); r.add_argument("--cooldown", type=int, default=3)
    r.add_argument("--dry-run", action="store_true")
    sp.add_parser("stats")
    g = sp.add_parser("sign"); g.add_argument("joke"); g.add_argument("sound_ids", nargs="+")
    a = p.parse_args()
    {"ingest": cmd_ingest, "search": cmd_search, "pick": cmd_pick, "render": cmd_render,
     "stats": cmd_stats, "sign": cmd_sign}[a.cmd](a)


if __name__ == "__main__":
    main()
