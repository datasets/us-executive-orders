"""Build data/*.csv from archive/ (run scripts/fetch.sh first).

Executive orders signed before 1994 come from NARA's disposition tables (one
HTML page per year), those from 1994 on from the Federal Register API. Each
order is assigned to the president in office on its signing date.
"""
import csv, glob, html, json, os, re
from collections import Counter, defaultdict
from datetime import date, datetime

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
A = os.path.join(ROOT, "archive")
D = os.path.join(ROOT, "data")

# (start of term, president, party); a term ends where the next begins
PRESIDENTS = [
    ("1933-03-04", "Franklin D. Roosevelt", "Democratic"),
    ("1945-04-12", "Harry S. Truman", "Democratic"),
    ("1953-01-20", "Dwight D. Eisenhower", "Republican"),
    ("1961-01-20", "John F. Kennedy", "Democratic"),
    ("1963-11-22", "Lyndon B. Johnson", "Democratic"),
    ("1969-01-20", "Richard Nixon", "Republican"),
    ("1974-08-09", "Gerald R. Ford", "Republican"),
    ("1977-01-20", "Jimmy Carter", "Democratic"),
    ("1981-01-20", "Ronald Reagan", "Republican"),
    ("1989-01-20", "George H. W. Bush", "Republican"),
    ("1993-01-20", "Bill Clinton", "Democratic"),
    ("2001-01-20", "George W. Bush", "Republican"),
    ("2009-01-20", "Barack Obama", "Democratic"),
    ("2017-01-20", "Donald Trump (first term)", "Republican"),
    ("2021-01-20", "Joe Biden", "Democratic"),
    ("2025-01-20", "Donald Trump (second term)", "Republican"),
]


def president_on(d):
    cur = None
    for start, name, party in PRESIDENTS:
        if d >= start:
            cur = (start, name, party)
    return cur


def text_of(path):
    t = open(path, encoding="utf-8", errors="replace").read()
    t = re.sub(r"<script.*?</script>|<style.*?</style>|<head.*?</head>", " ", t, flags=re.S | re.I)
    t = re.sub(r"<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", html.unescape(t)).replace(" ", " ")


MONTH = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?"
# each entry starts with a bold heading such as
# <strong>Executive Order <a name="10096"></a>10096</strong>
HEAD = re.compile(r'<strong>\s*(?:<a [^>]*>)?\s*Executive\s+Order\s+(?:No\.\s*)?(?:<a name="[^"]*"></a>)?\s*'
                  r'(\d+(?:-?[A-Za-z])?)\s*(?:</a>)?\s*</strong>')
# lenient: the tables have typos such as "June 291955", "November 29. 1945", "January 31, 950"
SIGNED = re.compile(r"Signed:.{0,20}?(" + MONTH + r")\s*(\d{1,2})[\s.,]*(\d{3,4})")


def plain(s):
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", html.unescape(s)).replace("\u00a0", " ").strip()


problems = []
orders = {}
for path in sorted(glob.glob(os.path.join(A, "nara", "[12]*.html"))):
    page = os.path.basename(path)[:-5]
    year = int(page[:4])
    body = open(path, encoding="utf-8", errors="replace").read()
    body = body[body.find("<body"):]
    heads = list(HEAD.finditer(body))
    assert heads, page
    entries = [(m.group(1).upper().replace("A", "-A") if re.fullmatch(r"\d+A", m.group(1)) else m.group(1).upper(),
                body[m.end():heads[i + 1].start() if i + 1 < len(heads) else len(body)], "")
               for i, m in enumerate(heads)]
    # On a few pages the year's first entry has lost its heading and sits
    # straight after the page title: its number is one before the next entry's.
    h1 = body.find("</h1>")
    lead = plain(body[h1:heads[0].start()]) if h1 > 0 else ""
    if SIGNED.search(lead):
        entries.insert(0, (str(int(re.match(r"\d+", entries[0][0]).group()) - 1), body[h1 + 5:heads[0].start()],
                           "heading missing in the NARA table; number inferred from the next entry"))
    for num, raw, note in entries:
        seg = plain(raw)
        # a letter suffix printed outside the heading (10571-A)
        suffix = re.match(r"-([A-Z])\s+", seg)
        if suffix:
            num, seg = f"{num}-{suffix.group(1)}", seg[suffix.end():]
        nodate = re.search(r"Signed:\s*(" + MONTH + r")\s+(\d{4})\b", seg)
        s = SIGNED.search(seg)
        if not s:
            problems.append((page, num, seg[:300]))
            continue
        title = seg[:s.start()].strip()
        # page furniture before a headingless first entry (1989-reagan)
        title = re.sub(r"^.*Disposition Tables\s+", "", title) if note.startswith("heading missing") else title
        # a stray "Executive Order No." left before the title on some 1943 and 1946 pages
        title = re.sub(r"^Executive Order(?: No\.)?\s+(?=\D)", "", title)
        mon, day, yr = s.group(1), int(s.group(2)), int(s.group(3))
        if nodate:  # "Signed: August 1966": month and year only
            mon, day, yr = nodate.group(1), 1, int(nodate.group(2))
            note = f"NARA table gives no day ({nodate.group(1)} {yr}); the 1st is used"
        elif yr < 1000:  # a dropped digit
            note = f"NARA table reads \"{seg[s.start():].split(' Federal Register')[0].split(' Note:')[0].strip()[:52]}\"; year taken from the table's page ({year})"
            yr = year
        d = f"{yr:04d}-{datetime.strptime(mon[:3], '%b').month:02d}-{day:02d}"
        date.fromisoformat(d)
        if abs(int(d[:4]) - year) > 1:
            # a typo in the table's signing year: the page (arranged by year of
            # signature) gives the year
            note = f"NARA table reads \"{seg[s.start():].split(' Federal Register')[0].split(' Note:')[0].strip()[:52]}\"; year taken from the table's page ({year})"
            d = f"{year}{d[4:]}"
            print(f"note: EO {num}: {note}")
        if d >= "1994-01-01":
            continue
        if num in orders:
            # the only repeat in the tables is EO 8889, listed twice on the 1941 page
            assert orders[num]["title"] == title, (num, orders[num]["title"], title)
            continue
        orders[num] = {"number": num, "signed": d, "title": title, "source": "NARA disposition tables", "page": page, "note": note}
for p in problems:
    print("PROBLEM", p)
fr = []
for path in sorted(glob.glob(os.path.join(A, "federal-register-*.json"))):
    fr += json.load(open(path))["results"]
skipped = 0
for r in fr:
    if not r["executive_order_number"]:
        skipped += 1  # corrections and other unnumbered documents filed as executive orders
        continue
    num = str(r["executive_order_number"])
    if num in orders:
        continue
    orders[num] = {"number": num, "signed": r["signing_date"], "title": r["title"].strip(),
                   "source": "Federal Register API", "page": r["document_number"],
                   "citation": r.get("citation") or "", "url": r.get("html_url") or "", "note": ""}


def key(n):
    m = re.match(r"(\d+)(.*)", n)
    return (int(m.group(1)), m.group(2))


rows = []
for num in sorted(orders, key=key):
    o = orders[num]
    start, name, party = president_on(o["signed"])
    o.update(president=name, party=party)
    rows.append(o)
os.makedirs(D, exist_ok=True)
with open(os.path.join(D, "executive-orders.csv"), "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["eo_number", "signing_date", "year", "president", "party", "title", "source", "note"])
    for o in rows:
        w.writerow([o["number"], o["signed"], o["signed"][:4], o["president"], o["party"], o["title"], o["source"], o["note"]])
print("executive-orders.csv", len(rows))

# per year and president, in order of term start
by_year_pres = Counter((o["signed"][:4], o["president"]) for o in rows)
order_of = {name: i for i, (_, name, _) in enumerate(PRESIDENTS)}
party_of = {name: party for _, name, party in PRESIDENTS}
with open(os.path.join(D, "orders-by-year.csv"), "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["year", "president", "party", "orders", "year_total"])
    year_total = Counter(o["signed"][:4] for o in rows)
    for (y, p), n in sorted(by_year_pres.items(), key=lambda kv: (kv[0][0], order_of[kv[0][1]])):
        w.writerow([y, p, party_of[p], n, year_total[y]])

# per president: totals, days in office covered, orders per year in office
last = max(o["signed"] for o in rows)
retrieved = date.fromtimestamp(os.path.getmtime(glob.glob(os.path.join(A, "federal-register-*.json"))[0])).isoformat()
by_pres = defaultdict(list)
for o in rows:
    by_pres[o["president"]].append(o)
with open(os.path.join(D, "orders-by-president.csv"), "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["president", "party", "term_start", "term_end", "orders", "years_in_office", "orders_per_year", "first_eo", "last_eo"])
    for i, (start, name, party) in enumerate(PRESIDENTS):
        os_ = by_pres[name]
        s = max(start, "1937-01-08")  # the tables start with the order of 8 January 1937
        e = PRESIDENTS[i + 1][0] if i + 1 < len(PRESIDENTS) else retrieved
        yrs = (date.fromisoformat(e) - date.fromisoformat(s)).days / 365.25
        nums = sorted((o["number"] for o in os_), key=key)
        w.writerow([name, party, s, "" if i + 1 == len(PRESIDENTS) else e, len(os_), f"{yrs:.2f}", f"{len(os_) / yrs:.1f}", nums[0], nums[-1]])
print("latest order signed", last, "; unnumbered Federal Register entries skipped:", skipped)
