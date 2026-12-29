"""Translations (English, Telugu, Hindi) used by the PDF report and sent to the web page. One file holds all the words:
app/strings.json, {key: {en, te, hi}}."""
import json

from . import config as C

LANGS = ("en", "te", "hi")
STRINGS = json.loads((C.BASE / "app" / "strings.json").read_text(encoding="utf-8"))


def norm(lang):
    return lang if lang in LANGS else "en"


def tr(key, lang="en", **kw):
    v = STRINGS.get(key)
    if v is None:
        return key
    v = v.get(lang) or v["en"]
    return v.format(**kw) if kw and isinstance(v, str) else v


def location(loc, lang):
    return tr("loc." + loc, lang) if ("loc." + loc) in STRINGS else loc


def summary(r, lang):
    """The plain sentence at the top of each image's result."""
    g, h = r.gaps, r.health
    bits = []
    if g["n_patches"]:
        hi = [p["no"] for p in g["patches"] if p["priority"] == "High"]
        bits.append(tr("sum.gaps", lang, pct=g["gap_pct_of_field"], n=g["n_patches"])
                    + (" " + tr("sum.first", lang, list=", ".join(map(str, hi))) if hi else ""))
    else:
        bits.append(tr("sum.none", lang))
    if h["score"] is not None:
        bits.append(tr("sum.health", lang, score=h["score"], grade=tr("grade." + h["grade"], lang), h=h["pct"]["healthy"],
                       s=h["pct"]["stressed"], d=h["pct"]["dying"]))
    return " ".join(bits)


def _guide(key, lang):
    if not key:
        return None
    base = "guide." + key
    if base + ".name" not in STRINGS:
        return None
    return {f: tr(f"{base}.{f}", lang) for f in ("name", "kind", "description", "treatment", "prevention")}


def _crop(info_or_entry, lang):
    c = info_or_entry.get("crop_key", "")
    return tr("crop." + c, lang) if ("crop." + c) in STRINGS else c.capitalize()


def _top_name(e, lang):
    if e["invalid"]:
        return tr("lt.top.invalid", lang)
    if e["healthy"]:
        return tr("lt.top.healthy", lang, crop=_crop(e, lang))
    g = _guide(e.get("guide_key"), lang)
    return f"{_crop(e, lang)} {g['name']}".strip() if g else e["name"]


def leaf_texts(info, lang):
    """Everything about one leaf result that depends on the language."""
    top = [_top_name(e, lang) for e in info["top3"]]
    st = info["status"]
    advice = _guide(info.get("advice_key"), lang)
    if st == "invalid":
        title = tr("lt.invalid", lang)
    elif st == "uncertain":
        title = tr("lt.uncertain", lang, name=top[0])
    elif st == "healthy":
        title = tr("lt.healthy", lang, crop=_crop(info, lang))
    else:
        title = f"{_crop(info, lang)} {advice['name']}".strip() if advice else info["diagnosis"]
    sev = info.get("severity")
    return {"diagnosis": title, "top3": top, "severity": tr("sev." + sev, lang) if sev else None, "advice": advice}


def all_languages(fn):
    return {lang: fn(lang) for lang in LANGS}
