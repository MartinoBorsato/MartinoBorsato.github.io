#!/usr/bin/env python3
"""Build the website and the PDF CVs from cv.yaml.

    python build.py              build everything into dist/
    python build.py --no-pdf     website only (no LaTeX needed)
    python build.py --refresh    first update papers and citations from INSPIRE
    python build.py --check      list papers on INSPIRE that are missing from cv.yaml
"""
import hashlib
import argparse, datetime as dt, html, json, re, shutil, subprocess, sys, tempfile, time
import urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

import jinja2, yaml
from markupsafe import Markup

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
CACHE = ROOT / "cache" / "inspire.json"
CDS_CACHE = ROOT / "cache" / "cds_talks.json"
CDS = "https://cds.cern.ch/oai2d"
API = "https://inspirehep.net/api/literature"
MONTHS = {"en": "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(),
          "it": "Gen Feb Mar Apr Mag Giu Lug Ago Set Ott Nov Dic".split()}
MONTHS_LONG = {"en": "January February March April May June July August September October November December".split(),
               "it": "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split()}

UI = yaml.safe_load((ROOT / "templates" / "ui.yaml").read_text(encoding="utf-8"))
# file name of each PDF: (language, short?) -> name
PDFS = {("en", False): "Borsato_CV.pdf", ("en", True): "Borsato_CV_short.pdf",
        ("it", False): "Borsato_CV_it.pdf", ("it", True): "Borsato_CV_breve_it.pdf"}
PAGES = ["index", "publications", "talks", "students", "cv"]


# ── text helpers ─────────────────────────────────────────────────────────────

def pick(value, lang):
    """The text in this language, falling back to English."""
    if isinstance(value, dict):
        return value.get(lang) or value.get("en") or next(iter(value.values()))
    return "" if value is None else str(value)


def when(value, lang, long_dash="–"):
    """2018-10 to 2023-05 → Oct 2018 – May 2023; since 2025 → since 2025 / dal 2025."""
    def one(s):
        s = s.strip()
        m = re.fullmatch(r"(\d{4})-(\d{2})", s)
        return f"{MONTHS[lang][int(m[2]) - 1]} {m[1]}" if m else s
    s = str(value).strip()
    if s == "current":
        return "current" if lang == "en" else "in corso"
    if s.startswith("since "):
        return ("since " if lang == "en" else ("da " if "-" in s else "dal ")) + one(s[6:])
    parts = [one(p) for p in s.split(" to ")]
    if len(parts) == 2:
        a, b = parts
        if re.fullmatch(r"\w{3} \d{4}", a) and re.fullmatch(r"\w{3} \d{4}", b) and a[-4:] == b[-4:]:
            a = a[:3]
        return a + (long_dash if a.isdigit() and b.isdigit() or len(a) == 3 else f" {long_dash} ") + b
    return parts[0]


ITALIAN_PLACES = {"Brazil": "Brasile", "Italy": "Italia", "France": "Francia", "Germany": "Germania", "Hungary": "Ungheria",
                  "Spain": "Spagna", "Greece": "Grecia", "Czech Republic": "Repubblica Ceca", "Prague": "Praga", "Milan": "Milano",
                  "Mexico": "Messico", "China": "Cina", "Sweden": "Svezia", "Stockholm": "Stoccolma", "UK": "Regno Unito",
                  "Paris": "Parigi", "Edinburgh": "Edimburgo", "Switzerland": "Svizzera", "Japan": "Giappone",
                  "Netherlands": "Paesi Bassi", "Portugal": "Portogallo", "Croatia": "Croazia", "Poland": "Polonia"}


def place(value, lang):
    """'Mainz, Germany' → 'Mainz, Germania' on the Italian pages."""
    parts = pick(value, lang).split(", ")
    return ", ".join(ITALIAN_PLACES.get(p, p) for p in parts) if lang == "it" else ", ".join(parts)


SYMBOLS = {"to": "→", "rightarrow": "→", "gamma": "γ", "mu": "μ", "nu": "ν", "tau": "τ", "ell": "ℓ", "pi": "π",
           "ast": "∗", "Upsilon": "Υ", "Lambda": "Λ", "phi": "φ", "psi": "ψ", "rho": "ρ", "eta": "η", "Xi": "Ξ",
           "Sigma": "Σ", "Omega": "Ω", "Delta": "Δ", "alpha": "α", "beta": "β", "lambda": "λ", "pm": "±", "mp": "∓",
           "bar": "", "overline": "", "mathrm": "", "mathcal": "", "text": "", "rm": "", "left": "", "right": "",
           "sim": "∼", "approx": "≈", "prime": "′", "times": "×", "cdot": "·", ",": " ", ";": " ", " ": " ", "%": "%"}


def math_html(src):
    """Small LaTeX-to-HTML converter, enough for particle names and decays."""
    pos = 0

    def atom():
        nonlocal pos
        c = src[pos]
        pos += 1
        if c == "{":
            out = ""
            while pos < len(src) and src[pos] != "}":
                out += atom()
            pos += 1
            return out
        if c in "^_":
            tag = "sup" if c == "^" else "sub"
            while pos < len(src) and src[pos] == " ":
                pos += 1
            return f"<{tag}>{atom()}</{tag}>"
        if c == "\\":
            m = re.compile(r"[A-Za-z]+|.").match(src, pos)
            pos = m.end()
            while pos < len(src) and src[pos] == " ":
                pos += 1
            s = SYMBOLS.get(m[0], m[0])
            return f" {s} " if s in ("→", "∼", "≈", "×") else (f"<i>{s}</i>" if s and s.isalpha() else s)
        if c == "*":
            return "∗"
        if c == "-":
            return "−"
        if c == "'":
            return "′"
        if c == " ":
            return ""
        return f"<i>{c}</i>" if c.isalpha() else html.escape(c)

    out = ""
    while pos < len(src):
        out += atom()
    return '<span class="m">' + out.replace("</i><i>", "") + "</span>"


def to_html(text):
    """$math$, *italics* and [links](url) → HTML."""
    def plain(s):
        s = html.escape(s, quote=False)
        s = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", s)
        return s
    def inline(s):
        return "".join(math_html(p) if i % 2 else plain(p) for i, p in enumerate(s.split("$")))
    out, last = "", 0
    for m in re.finditer(r"\[((?:[^\]\[])+)\]\((\S+?)\)", text):
        out += inline(text[last:m.start()]) + f'<a href="{html.escape(m[2])}">{inline(m[1])}</a>'
        last = m.end()
    return out + inline(text[last:])


TEX_ESC = {"&": r"\&", "%": r"\%", "#": r"\#", "_": r"\_", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
           "\\": r"\textbackslash{}", "{": r"\{", "}": r"\}"}


def to_tex(text):
    """The same markup → LaTeX."""
    def plain(s):
        s = "".join(TEX_ESC.get(c, c) for c in s)
        return re.sub(r"\*([^*]+)\*", r"\\emph{\1}", s)
    def inline(s):
        return "".join(f"${p}$" if i % 2 else plain(p) for i, p in enumerate(s.split("$")))
    out, last = "", 0
    for m in re.finditer(r"\[((?:[^\]\[])+)\]\((\S+?)\)", text):
        url = m[2].replace("%", r"\%").replace("#", r"\#")
        out += inline(text[last:m.start()]) + rf"\href{{{url}}}{{{inline(m[1])}}}"
        last = m.end()
    return out + inline(text[last:])


# ── INSPIRE ──────────────────────────────────────────────────────────────────

def api(query, **params):
    url = API + "?" + urllib.parse.urlencode({"q": query, **params})
    req = urllib.request.Request(url, headers={"User-Agent": "personal-site-build (python-urllib)"})
    time.sleep(0.5)                                            # INSPIRE allows 15 requests every 5 seconds
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


FIELDS = ("titles,arxiv_eprints.value,author_count,publication_info,citation_count,texkeys,"
          "dois.value,collaborations.value,first_author.full_name,earliest_date")


def spaced(journal):
    return re.sub(r"\.(?=[A-Za-z])", ". ", journal)


def slim(meta):
    """Keep the few INSPIRE fields the site needs."""
    titles = {t.get("source"): t["title"] for t in reversed(meta["titles"])}
    title = titles.get("arXiv") or meta["titles"][0]["title"]
    pub = next((p for p in meta.get("publication_info", []) if p.get("journal_title") and p.get("journal_volume")), None)
    ref = ""
    if pub:
        page = pub.get("artid") or pub.get("page_start", "")
        ref = f'{spaced(pub["journal_title"])} {pub["journal_volume"]} ({pub["year"]}) {page}'.strip()
    return {"title": title, "journal": ref, "date": meta.get("earliest_date", ""),
            "year": pub["year"] if pub else int(meta["earliest_date"][:4]),
            "doi": (meta.get("dois") or [{}])[0].get("value", ""),
            "arxiv": (meta.get("arxiv_eprints") or [{}])[0].get("value", ""),
            "texkey": meta["texkeys"][0], "citations": meta.get("citation_count", 0),
            "n_authors": meta.get("author_count", 0),
            "first_author": (meta.get("first_author") or {}).get("full_name", ""),
            "collaboration": (meta.get("collaborations") or [{}])[0].get("value", "")}


def key(p):
    return p.get("arxiv") or p["inspire"]


def refresh(data):
    """Update cache/inspire.json. On any network problem the old cache is kept."""
    cache = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {"papers": {}}
    bai = data["person"]["inspire_bai"]
    try:
        for p in data["papers"]:
            q = f'arxiv:{p["arxiv"]}' if "arxiv" in p else f'texkey:{p["inspire"]}'
            hits = api(q, fields=FIELDS)["hits"]["hits"]
            if hits:
                cache["papers"][key(p)] = slim(hits[0]["metadata"])
            else:
                print(f"  not found on INSPIRE: {key(p)}", file=sys.stderr)
        url = API + "/facets?" + urllib.parse.urlencode({"facet_name": "citation-summary", "q": f"a {bai}"})
        with urllib.request.urlopen(url, timeout=60) as r:
            s = json.load(r)["aggregations"]["citation_summary"]
        cache["totals"] = {"published": s["citations"]["buckets"]["published"]["doc_count"],
                           "h_index": s["h-index"]["value"]["published"]}
        cache["fetched"] = dt.date.today().isoformat()
        CACHE.write_text(json.dumps(cache, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print("INSPIRE data updated")
    except Exception as e:                                     # an INSPIRE outage must not break the site
        print(f"INSPIRE could not be reached, using the saved copy ({e})", file=sys.stderr)


def missing(data):
    """Papers with at most 100 authors that are neither in cv.yaml nor ignored."""
    known = {str(key(p)) for p in data["papers"]} | {str(x) for x in data.get("ignore_papers", [])}
    q = f'a {data["person"]["inspire_bai"]} and ac 1->100'
    hits = api(q, size=100, sort="mostrecent", fields="titles.title,arxiv_eprints.value,texkeys")["hits"]["hits"]
    for h in hits:
        m = h["metadata"]
        ids = [e["value"] for e in m.get("arxiv_eprints", [])] + m.get("texkeys", [])
        if not known & set(ids):
            field = "arxiv" if m.get("arxiv_eprints") else "inspire"
            print(f'- **{m["titles"][0]["title"]}**\n\n  ```yaml\n  - {field}: "{ids[0]}"\n    topic: rare   # rare, dark, ml or detectors\n  ```')


# ── LHCb talks on the CERN Document Server ───────────────────────────────────

def cds(**params):
    """One request to the CDS harvesting interface (OAI-PMH), which allows one every two seconds."""
    for attempt in range(6):
        time.sleep(2.5)
        req = urllib.request.Request(CDS + "?" + urllib.parse.urlencode(params),
                                     headers={"User-Agent": "personal-site-build (python-urllib)"})
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                return ET.fromstring(r.read())
        except urllib.error.HTTPError as e:
            if e.code != 503:
                raise
            time.sleep(5 * (attempt + 1))
    raise RuntimeError("CDS is busy")


def read_talk(xml, author):
    """The talk in one CDS record, or None if it is not an LHCb talk by this author."""
    fields = {}
    for f in xml.iter("{http://www.loc.gov/MARC21/slim}datafield"):
        fields.setdefault(f.get("tag"), []).append({s.get("code"): (s.text or "").strip() for s in f})
    first = lambda tag, code: next((d[code] for d in fields.get(tag, []) if d.get(code)), "")
    if "LHCbTALK" not in [d.get("a") for d in fields.get("690", [])] or first("100", "a") != author:
        return None
    return {"cds": int(xml.find(".//{http://www.loc.gov/MARC21/slim}controlfield[@tag='001']").text),
            "when": (first("269", "c") or first("260", "c"))[:7], "title": first("245", "a"),
            "event": first("111", "a"), "place": first("111", "c")}


def refresh_talks(data):
    """Look at the records added to CDS since the last time and keep the LHCb talks by this person."""
    state = json.loads(CDS_CACHE.read_text(encoding="utf-8"))
    first, _, last = data["person"]["name"].rpartition(" ")
    author, new, seen = f"{last}, {first}", [], state["last_record"]
    try:
        ids, args = set(), {"metadataPrefix": "marcxml", "set": "cerncds:FULLTEXT", "from": state["checked"]}
        while args:
            xml = cds(verb="ListIdentifiers", **args)
            ns = "{http://www.openarchives.org/OAI/2.0/}"
            ids |= {int(e.text.rsplit(":", 1)[1]) for e in xml.iter(ns + "identifier")}
            token = xml.find(f".//{ns}resumptionToken")
            args = {"resumptionToken": token.text} if token is not None and token.text else None
        for i in sorted(i for i in ids if i > state["last_record"])[:1500]:
            talk = read_talk(cds(verb="GetRecord", metadataPrefix="marcxml", identifier=f"oai:cds.cern.ch:{i}"), author)
            if talk:
                new.append(talk)
                print("  new talk on CDS:", talk["title"])
            seen = i
        state["checked"] = (dt.date.today() - dt.timedelta(days=2)).isoformat()      # small overlap, to be safe
        print(f"CDS checked, {len(new)} new talks")
    except Exception as e:                                     # the site is still built with what is known
        print(f"CDS could not be read completely, will continue next time ({e})", file=sys.stderr)
    state.update(last_record=max(seen, state["last_record"]), talks=new + state["talks"])
    CDS_CACHE.write_text(json.dumps(state, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def all_talks(data):
    """Talks from cv.yaml, plus those found on CDS that are not there yet, newest first."""
    known = {t.get("cds") for t in data["talks"]}
    found = json.loads(CDS_CACHE.read_text(encoding="utf-8"))["talks"] if CDS_CACHE.exists() else []
    return sorted(data["talks"] + [t for t in found if t["cds"] not in known], key=lambda t: str(t["when"]), reverse=True)


# ── putting it together ──────────────────────────────────────────────────────

def person_name(full):
    last, _, first = full.partition(", ")
    return " ".join(w[0] + "." for w in re.split(r"[ .]+", first) if w) + " " + last if first else full


def prepare_papers(data, cache):
    me = person_name("Borsato, Martino")
    out = []
    for p in data["papers"]:
        c = cache["papers"].get(key(p))
        if not c:
            sys.exit(f"{key(p)} is not in cache/inspire.json yet: run  python build.py --refresh")
        if p.get("authors"):
            authors = p["authors"]
        elif c["collaboration"]:
            authors = {"en": f'{c["collaboration"]} Collaboration', "it": f'Collaborazione {c["collaboration"]}'}
        else:
            first = person_name(c["first_author"])
            authors = f"{me} et al." if first == me else f"{first}, {me} et al."
        doi = c["doi"] if c["journal"] else ""
        out.append({**c, **p, "title": p.get("title") or c["title"], "authors": authors,
                    "ref": c["journal"] or p.get("status", ""), "arxiv": c["arxiv"],
                    "url": f"https://doi.org/{doi}" if doi else
                           (f'https://arxiv.org/abs/{c["arxiv"]}' if c["arxiv"] else
                            f'https://inspirehep.net/literature?q=texkey%20{c["texkey"]}')})
    return sorted(out, key=lambda p: (p["year"], p["date"]), reverse=True)


def compile_tex(source, target):
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for f in (ROOT / "static" / "fonts").glob("*.otf"):
            shutil.copy(f, tmp)
        (tmp / "cv.tex").write_text(source, encoding="utf-8")
        for _ in range(2):
            r = subprocess.run(["xelatex", "-interaction=nonstopmode", "-halt-on-error", "cv.tex"],
                               cwd=tmp, capture_output=True, text=True, errors="replace")
            if r.returncode:
                sys.exit("LaTeX stopped:\n" + "\n".join(r.stdout.splitlines()[-30:]))
        shutil.copy(tmp / "cv.pdf", target)


def build(data, cache, pdf=True):
    papers = prepare_papers(data, cache)
    today = dt.date.today()
    if DIST.exists():
        shutil.rmtree(DIST)
    shutil.copytree(ROOT / "static", DIST / "static", ignore=shutil.ignore_patterns("*.otf"))
    (DIST / "cv").mkdir()

    data = {**data, "talks": all_talks(data)}
    levels = ("phd", "master", "bachelor")
    supervised = {k: len(data["students"][k]) for k in levels}
    supervised["now"] = sum(s.get("year") == "now" for k in levels for s in data["students"][k])
    # a new address for the style sheet and script when they change, so browsers do not use an old copy
    version = hashlib.md5(b"".join((ROOT / "static" / f).read_bytes() for f in ("style.css", "detector.js"))).hexdigest()[:8]
    common = {**data, "papers": papers, "supervised": supervised, "version": version, "ui_all": UI, "totals": cache["totals"],
              "n_talks": len(data["talks"]), "n_seminars": len(data.get("seminars") or []),
              "pdfs": PDFS}

    # website
    for lang in ("en", "it"):
        env = jinja2.Environment(loader=jinja2.FileSystemLoader(ROOT / "templates"), autoescape=True,
                                 trim_blocks=True, lstrip_blocks=True)
        env.filters["t"] = lambda v, lang=lang: pick(v, lang)
        env.filters["h"] = lambda v, lang=lang: Markup(to_html(pick(v, lang)))
        env.filters["when"] = lambda v, lang=lang: when(v, lang)
        env.filters["place"] = lambda v, lang=lang: place(v, lang)
        folder = DIST if lang == "en" else DIST / "it"
        folder.mkdir(exist_ok=True)
        for page in PAGES:
            text = env.get_template(f"{page}.html").render(
                **common, ui=UI[lang], lang=lang, page=page,
                root="" if lang == "en" else "../", other="it/" if lang == "en" else "../",
                updated=f"{MONTHS_LONG[lang][today.month - 1]} {today.year}")
            (folder / f"{page}.html").write_text(text, encoding="utf-8")
    base = f'https://{data["site"]["domain"]}'
    urls = [f"{base}/{d}{'' if p == 'index' else p}" for d in ("", "it/") for p in PAGES]
    (DIST / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                                      + "".join(f"<url><loc>{u}</loc></url>" for u in urls) + "</urlset>\n")
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap.xml\n")
    print("website built")

    # PDFs
    if pdf:
        private = ROOT / "private.yaml"                        # never published, see README
        extra = yaml.safe_load(private.read_text(encoding="utf-8")) if private.exists() else {}
        for (lang, short), name in PDFS.items():
            tex = jinja2.Environment(loader=jinja2.FileSystemLoader(ROOT / "templates"),
                                     block_start_string="<%", block_end_string="%>", variable_start_string="<<",
                                     variable_end_string=">>", comment_start_string="<#", comment_end_string="#>",
                                     trim_blocks=True, lstrip_blocks=True)
            tex.filters["x"] = lambda v, lang=lang: to_tex(pick(v, lang))
            tex.filters["place"] = lambda v, lang=lang: place(v, lang)
            tex.filters["when"] = lambda v, lang=lang: when(v, lang)
            source = tex.get_template("cv.tex").render(
                **common, ui=UI[lang], lang=lang, short=short, private=extra or {},
                updated=f"{MONTHS_LONG[lang][today.month - 1]} {today.year}")
            compile_tex(source, DIST / "cv" / name)
            print("built", name)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-pdf", action="store_true")
    ap.add_argument("--refresh", action="store_true")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    content = yaml.safe_load((ROOT / "cv.yaml").read_text(encoding="utf-8"))
    if args.check:
        missing(content)
    else:
        if args.refresh:
            refresh(content)
            refresh_talks(content)
        build(content, json.loads(CACHE.read_text(encoding="utf-8")), pdf=not args.no_pdf)
