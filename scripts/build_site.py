#!/usr/bin/env python3
"""Build the static Hillforts Map site into dist/."""

from __future__ import annotations

import html
import json
import math
import shutil
from collections import defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
DATA = ROOT / "data" / "sites.json"
ACCESS = ROOT / "data" / "access.json"
PHOTOS = ROOT / "data" / "photos.json"
FEATURED = ROOT / "data" / "featured_forts.json"
TITLE_META = ROOT / "data" / "title_meta.json"
VISITOR = ROOT / "data" / "visitor_info.json"
DIST = ROOT / "dist"
BASE = "https://hillfortsmap.co.uk"
GA_MEASUREMENT_ID = "G-3QGXKPZ9XK"
CONSENT_STORAGE_KEY = "hillforts_consent"
PRIVACY_EMAIL = "privacy@hillfortsmap.co.uk"
POLICY_UPDATED = "26 October 2026"
INFO_PAGES = ("about", "privacy", "cookies", "terms")
HOME_TITLE = "Map of Hillforts in Britain and Ireland"
PINNED_COUNTY_SLUG = "dorset"
PINNED_FORT_SLUG = "en3598-maiden-castle-winterborne-st-martin"
TITLE_BRAND = " | Hillforts Map"
# Title forms that are not Atlas alternative names. Walbury Hill is used in
# the title only. The meta description does not call it an alias.
APPROVED_TITLE_ALIASES = {
    "EN0097": "Walbury Hill",
}
TITLE_META_KEYS = {
    "alias",
    "aliasIn",
    "aliasOf",
    "aliasStyle",
    "also",
    "alsoAll",
    "mentionAliases",
    "titleLead",
    "place",
    "country",
    "morph",
    "types",
    "topo",
    "enclosed",
    "altitude",
    "ramparts",
    "aspect",
    "parking",
}
# Homepage county hubs. Counts follow where the best-to-visit lists are
# deepest, and still leave a link into every nation.
HIGHLIGHT_COUNTY_SLOTS = {
    "scotland": 3,
    "england": 4,
    "wales": 2,
    "republic-of-ireland": 1,
    "northern-ireland": 1,
    "isle-of-man": 1,
}

NATION_ORDER = [
    ("Scotland", "scotland"),
    ("England", "england"),
    ("Wales", "wales"),
    ("Republic of Ireland", "republic-of-ireland"),
    ("Northern Ireland", "northern-ireland"),
    ("Isle of Man", "isle-of-man"),
]

TYPE_LABELS = {
    "contour": "contour fort",
    "partial-contour": "partial contour fort",
    "promontory": "promontory fort",
    "hillslope": "hillslope fort",
    "level": "level-terrain fort",
    "marsh": "marsh fort",
    "multiple": "multiple enclosure",
}

CONDITION_LABELS = {
    "extant": "Extant",
    "cropmark": "Cropmark",
    "destroyed": "Likely destroyed",
}

MORPH_LABELS = {
    "univallate": "univallate",
    "partial-univallate": "partial univallate",
    "bivallate": "bivallate",
    "partial-bivallate": "partial bivallate",
    "multivallate": "multivallate",
    "partial-multivallate": "partial multivallate",
    "unknown": "unknown",
}

PERIOD_LABELS = {
    "pre-1200": "before 1200 BC",
    "1200-800": "1200–800 BC",
    "800-400": "800–400 BC",
    "400-ad50": "400 BC–AD 50",
    "ad50-400": "AD 50–400",
    "ad400-800": "AD 400–800",
    "post-800": "after AD 800",
    "unknown": "undated",
}

TOPO_LABELS = {
    "hilltop": "hilltop",
    "coastal-promontory": "coastal promontory",
    "inland-promontory": "inland promontory",
    "valley-bottom": "valley bottom",
    "knoll": "knoll or outcrop",
    "ridge": "ridge",
    "scarp": "cliff, plateau edge, or scarp",
    "hillslope": "hillslope",
    "lowland": "lowland",
    "spur": "spur",
}

ASPECT_LABELS = {
    "north": "north",
    "northeast": "northeast",
    "east": "east",
    "southeast": "southeast",
    "south": "south",
    "southwest": "southwest",
    "west": "west",
    "northwest": "northwest",
    "level": "level",
}

LANDUSE_LABELS = {
    "woodland": "woodland",
    "forestry": "commercial forestry",
    "parkland": "parkland",
    "pasture": "pasture",
    "arable": "arable",
    "scrub": "scrub or bracken",
    "outcrop": "bare outcrop",
    "moorland": "heather moorland",
    "heath": "heath",
    "built-up": "built-up land",
    "coastal-grassland": "coastal grassland",
}

SURFACE_LABELS = {
    "earthen-bank": "earthen bank",
    "stone-wall": "stone wall",
    "rubble": "rubble",
    "wall-walk": "wall-walk",
    "timber": "timber",
    "vitrification": "vitrification",
    "burning": "other burning",
    "palisade": "palisade",
    "counterscarp": "counterscarp bank",
    "berm": "berm",
    "unfinished": "unfinished work",
}

EXCAVATED_LABELS = {
    "earthen-bank": "earthen bank",
    "stone-wall": "stone wall",
    "murus-duplex": "murus duplex",
    "timber-framed": "timber-framed wall",
    "timber-laced": "timber-laced wall",
    "vitrification": "vitrification",
    "burning": "other burning",
    "palisade": "palisade",
    "counterscarp": "counterscarp bank",
    "berm": "berm",
    "unfinished": "unfinished work",
}

INTERIOR_LABELS = {
    "round-stone": "round stone structures",
    "rectangular-stone": "rectangular stone structures",
    "platforms": "curvilinear platforms",
    "roundhouses": "other roundhouse evidence",
    "pits": "pits",
    "quarry-hollows": "quarry hollows",
}

INTERIOR_EX_LABELS = {
    "pits": "pits",
    "postholes": "postholes",
    "roundhouses": "roundhouses",
    "rectangular": "rectangular structures",
    "roads": "roads or tracks",
    "quarry-hollows": "quarry hollows",
}

FINDS_LABELS = {
    "pottery": "pottery",
    "metal": "metal",
    "metalworking": "metalworking",
    "human-bones": "human bones",
    "animal-bones": "animal bones",
    "lithics": "lithics",
    "environmental": "environmental material",
}

WATER_LABELS = {
    "spring": "spring",
    "stream": "stream",
    "pool": "pool",
    "flush": "flush",
    "well": "well or cistern",
}

FLAG_LABELS = {
    "guard-chambers": "guard chambers",
    "chevaux-de-frise": "chevaux de frise",
    "annex": "annex",
    "multi-period": "multi-period enclosure system",
    "pre-activity": "pre-hillfort activity",
    "post-activity": "later activity",
    "ditches": "ditches",
    "gang-working": "gang working",
}

FILTERS = """
<form class="filters" data-filters>
  <div class="filter-search">
    <label for="q">Search</label>
    <input id="q" name="q" type="search" placeholder="Name, parish, or Atlas number" autocomplete="off">
  </div>
  <fieldset>
    <legend>Type</legend>
    <label><input type="checkbox" name="type" value="contour"> Contour</label>
    <label><input type="checkbox" name="type" value="partial-contour"> Partial contour</label>
    <label><input type="checkbox" name="type" value="promontory"> Promontory</label>
    <label><input type="checkbox" name="type" value="hillslope"> Hillslope</label>
    <label><input type="checkbox" name="type" value="level"> Level terrain</label>
    <label><input type="checkbox" name="type" value="marsh"> Marsh</label>
    <label><input type="checkbox" name="type" value="multiple"> Multiple enclosure</label>
  </fieldset>
  <fieldset>
    <legend>Condition</legend>
    <label><input type="checkbox" name="condition" value="extant"> Extant</label>
    <label><input type="checkbox" name="condition" value="cropmark"> Cropmark</label>
    <label><input type="checkbox" name="condition" value="destroyed"> Likely destroyed</label>
  </fieldset>
  <fieldset>
    <legend>Morphology</legend>
    <label><input type="checkbox" name="morph" value="univallate"> Univallate</label>
    <label><input type="checkbox" name="morph" value="bivallate"> Bivallate</label>
    <label><input type="checkbox" name="morph" value="multivallate"> Multivallate</label>
  </fieldset>
  <fieldset>
    <legend>Scheduled monument</legend>
    <label><input type="radio" name="scheduled" value="" checked> Any</label>
    <label><input type="radio" name="scheduled" value="yes"> Yes</label>
    <label><input type="radio" name="scheduled" value="no"> No</label>
  </fieldset>
  <button type="reset">Clear</button>
</form>
"""


def esc(value) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def join_and(items) -> str:
    items = [item for item in items if item]
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    if len(items) == 2:
        return f"{items[0]} and {items[1]}"
    return ", ".join(items[:-1]) + ", and " + items[-1]


def article(label: str) -> str:
    return ("an " if label[:1].lower() in "aeiou" else "a ") + label


def format_number(value) -> str:
    if isinstance(value, float):
        return f"{value:.3f}".rstrip("0").rstrip(".")
    return str(value)


def format_coord(value) -> str:
    return f"{float(value):.5f}"


def labels(codes, table):
    return [table[code] for code in codes or [] if code in table]


def morph_parents(codes):
    parents = []
    for code in codes or []:
        parent = None
        if "multivallate" in code:
            parent = "multivallate"
        elif "bivallate" in code:
            parent = "bivallate"
        elif "univallate" in code:
            parent = "univallate"
        if parent and parent not in parents:
            parents.append(parent)
    return parents


def search_text(site) -> str:
    parts = [
        site.get("name") or "",
        site.get("code") or "",
        site.get("county") or "",
        site.get("parish") or "",
        site.get("historic") or "",
    ]
    parts.extend(site.get("alt") or [])
    return " ".join(parts).lower()


def place_phrase(site) -> str:
    parts = []
    parish = site.get("parish")
    county = site.get("county")
    if parish and parish != county:
        parts.append(parish)
    if county:
        parts.append(county)
    if site.get("country"):
        parts.append(site["country"])
    return ", ".join(parts)


def visitor_copy(site) -> list[str]:
    """Original visitor text built only from structured flags and measurements."""
    sentences = []
    type_labels = labels(site.get("types"), TYPE_LABELS)
    if type_labels:
        kind = join_and(article(label) for label in type_labels)
    else:
        kind = "a hillfort"
    sentences.append(f"{site['name']} is {kind} in {place_phrase(site)}.")
    if site.get("alt"):
        sentences.append("Other names on the record: " + join_and(site["alt"]) + ".")

    condition = set(site.get("condition") or [])
    extant = "extant" in condition
    destroyed = "destroyed" in condition
    cropmark = "cropmark" in condition
    if extant and destroyed:
        status = "It is recorded as both extant and likely destroyed"
        visible = "Survival on the ground may be uneven."
    elif extant and cropmark:
        status = "It is recorded as extant, with cropmark evidence as well"
        visible = "Banks or ramparts are the remains most likely to be visible."
    elif extant:
        status = "It is recorded as extant"
        visible = "Banks or ramparts are the remains most likely to be visible."
    elif cropmark:
        status = "It is recorded as a cropmark"
        visible = "The enclosure is more likely to show from the air than as standing earthworks."
    elif destroyed:
        status = "It is recorded as likely destroyed"
        visible = "Surface remains may be slight or absent."
    else:
        status = "No condition flag is set on the record"
        visible = ""

    detail = []
    morphs = [label for label in labels(site.get("morph"), MORPH_LABELS) if label != "unknown"]
    if morphs:
        detail.append("a " + join_and(morphs) + " rampart form")
    if site.get("surface"):
        detail.append("surface evidence of " + join_and(labels(site["surface"], SURFACE_LABELS)))
    if site.get("enclosed"):
        detail.append(f"an enclosed area of {format_number(site['enclosed'])} hectares")
    if detail:
        sentences.append(status + ", with " + join_and(detail) + ".")
    else:
        sentences.append(status + ".")
    if visible:
        sentences.append(visible)

    topo = site.get("topo") or []
    landscape = []
    if topo:
        places = []
        for code in topo:
            label = TOPO_LABELS[code]
            if code == "lowland":
                places.append("lowland")
            else:
                places.append(article(label))
        if topo == ["lowland"]:
            landscape.append("in a lowland setting")
        else:
            landscape.append("on " + join_and(places))
    if site.get("altitude") is not None:
        landscape.append(f"at {format_number(site['altitude'])} m")
    aspects = site.get("aspect") or []
    directions = [ASPECT_LABELS[code] for code in aspects if code != "level"]
    if directions:
        landscape.append("facing " + join_and(directions))
    if landscape:
        sentences.append("The topographic record places it " + join_and(landscape) + ".")
    if "level" in aspects and not directions:
        sentences.append("The aspect is recorded as level.")
    if site.get("landuse"):
        sentences.append(
            "Recorded land use includes " + join_and(labels(site["landuse"], LANDUSE_LABELS)) + "."
        )

    periods = [PERIOD_LABELS[code] for code in site.get("periods") or [] if code != "unknown"]
    methods = site.get("dating") or []
    if periods or methods:
        dating = "Dating evidence is recorded"
        if periods:
            dating += " for " + join_and(periods)
        if methods:
            dating += " (" + join_and(methods) + ")"
        reliability = site.get("datingReliability")
        if reliability and reliability != "D - None":
            dating += f". Reliability is recorded as {reliability}"
        sentences.append(dating + ".")
    if site.get("scheduled"):
        sentences.append(f"A scheduled monument number is recorded ({site['scheduled']}).")
    return sentences


def source_links(site):
    links = [("Atlas of Hillforts record", site["atlas"])]
    if site.get("wikipedia"):
        links.append(("Wikipedia", site["wikipedia"]))
    if site.get("wiki"):
        links.append(("Wikidata", f"https://www.wikidata.org/wiki/{site['wiki']}"))
    if site.get("nmrUrl"):
        links.append(("Canmore", site["nmrUrl"]))
    scheduled = str(site.get("scheduled") or "")
    monument = str(site.get("nmrMonument") or "")
    if site["country"] == "England" and scheduled.isdigit():
        links.append((
            "Historic England list entry",
            f"https://historicengland.org.uk/listing/the-list/list-entry/{scheduled}",
        ))
    if site["country"] == "England" and monument.isdigit():
        links.append((
            "Historic England research record",
            f"https://heritagegateway.org.uk/Gateway/Results_Single.aspx?uid={monument}&resourceID=19191",
        ))
    if site["country"] == "Scotland" and scheduled.isdigit():
        links.append((
            "Historic Environment Scotland designation",
            f"https://www.trove.scot/designation/SM{scheduled}",
        ))
    if site["country"] == "Wales" and monument.isdigit():
        links.append(("Coflein", f"https://coflein.gov.uk/en/site/{monument}/"))
    if site["country"] == "Republic of Ireland" and site.get("herId"):
        links.append((
            "Archaeological Survey of Ireland",
            "https://maps.archaeology.ie/HistoricEnvironment/",
        ))
    if site["country"] == "Northern Ireland" and site.get("herId"):
        links.append((
            "Northern Ireland Sites and Monuments Record",
            "https://apps.communities-ni.gov.uk/NISMR-PUBLIC/Default.aspx",
        ))
    return links


def fact_rows(site):
    sections = []

    location = [
        ("Atlas number", f"{site['code']} ({site['id']})"),
        ("Country", site.get("country")),
        ("Current county or unitary authority", site.get("county")),
    ]
    if site.get("historic") and site.get("historic") != site.get("county"):
        location.append(("Historic county", site["historic"]))
    elif site.get("historic"):
        location.append(("Historic county", site["historic"]))
    if site.get("parish"):
        location.append(("Parish, community, or townland", site["parish"]))
    if site.get("secondCounty"):
        location.append(("Also recorded in", site["secondCounty"]))
    if site.get("ngr"):
        location.append(("National Grid reference", site["ngr"]))
    location.append(("Latitude", format_coord(site["lat"])))
    location.append(("Longitude", format_coord(site["lon"])))
    if site.get("altitude") is not None:
        location.append(("Altitude", f"{format_number(site['altitude'])} m"))
    sections.append(("Location", location))

    classification = []
    if site.get("types"):
        classification.append(("Type", join_and(labels(site["types"], TYPE_LABELS))))
    if site.get("condition"):
        classification.append(("Condition", join_and(labels(site["condition"], CONDITION_LABELS))))
    morphs = [label for label in labels(site.get("morph"), MORPH_LABELS) if label != "unknown"]
    if morphs:
        classification.append(("Morphology", join_and(morphs)))
    if "circuit" in site:
        classification.append(("Complete rampart circuit", "Yes" if site["circuit"] else "No"))
    if site.get("ramparts") is not None:
        classification.append(("Number of ramparts", format_number(site["ramparts"])))
    quadrants = site.get("quadrants") or {}
    if quadrants and len(set(quadrants.values())) > 1:
        order = [("ne", "NE"), ("se", "SE"), ("sw", "SW"), ("nw", "NW")]
        text = ", ".join(f"{label} {format_number(quadrants[key])}" for key, label in order if key in quadrants)
        classification.append(("Ramparts by quadrant", text))
    if site.get("ditchCount") is not None:
        classification.append(("Number of ditches", format_number(site["ditchCount"])))
    if site.get("entrances") is not None:
        classification.append(("Possible original entrances", format_number(site["entrances"])))
    if site.get("breaks") is not None:
        classification.append(("Breaks through the ramparts", format_number(site["breaks"])))
    if site.get("enclosed") is not None:
        classification.append(("Enclosed area", f"{format_number(site['enclosed'])} ha"))
    if site.get("areas"):
        classification.append((
            "Enclosure areas",
            ", ".join(f"{format_number(area)} ha" for area in site["areas"]),
        ))
    if site.get("footprint") is not None:
        classification.append(("Footprint", f"{format_number(site['footprint'])} ha"))
    if site.get("surface"):
        classification.append(("Enclosing works, as visible", join_and(labels(site["surface"], SURFACE_LABELS))))
    if site.get("excavated"):
        classification.append(("Enclosing works, excavated", join_and(labels(site["excavated"], EXCAVATED_LABELS))))
    if site.get("flags"):
        classification.append(("Also recorded", join_and(labels(site["flags"], FLAG_LABELS))))
    if site.get("entranceForms"):
        classification.append(("Entrance forms", "; ".join(site["entranceForms"])))
    if classification:
        sections.append(("Form and condition", classification))

    landscape = []
    if site.get("topo"):
        landscape.append(("Topographic position", join_and(labels(site["topo"], TOPO_LABELS))))
    if site.get("aspect"):
        landscape.append(("Aspect", join_and(labels(site["aspect"], ASPECT_LABELS))))
    if site.get("landuse"):
        landscape.append(("Land use", join_and(labels(site["landuse"], LANDUSE_LABELS))))
    if site.get("water"):
        landscape.append(("Water source", join_and(labels(site["water"], WATER_LABELS))))
    if landscape:
        sections.append(("Landscape", landscape))

    dating = []
    periods = labels(site.get("periods"), PERIOD_LABELS)
    if periods:
        dating.append(("Dating", join_and(periods)))
    if site.get("dating"):
        dating.append(("Dating evidence", join_and(site["dating"])))
    if site.get("datingReliability"):
        dating.append(("Dating reliability", site["datingReliability"]))
    if dating:
        sections.append(("Dating", dating))

    interior = []
    if site.get("interior"):
        interior.append(("Interior surface", join_and(labels(site["interior"], INTERIOR_LABELS))))
    if site.get("interiorExcavation"):
        interior.append(("Interior excavation", join_and(labels(site["interiorExcavation"], INTERIOR_EX_LABELS))))
    if site.get("finds"):
        interior.append(("Finds", join_and(labels(site["finds"], FINDS_LABELS))))
    if site.get("investigations"):
        interior.append(("Investigations", "; ".join(site["investigations"])))
    if interior:
        sections.append(("Interior and investigation", interior))

    identifiers = []
    if site.get("scheduled"):
        identifiers.append(("Scheduled monument number", site["scheduled"]))
    if site.get("herName") or site.get("herId"):
        her = " ".join(part for part in (site.get("herName"), site.get("herId")) if part)
        if site.get("herAlt"):
            her += f" (second identifier {site['herAlt']})"
        identifiers.append(("HER", her))
    nmr_bits = []
    if site.get("nmrRecord"):
        nmr_bits.append(f"record {site['nmrRecord']}")
    if site.get("nmrMonument"):
        nmr_bits.append(f"monument {site['nmrMonument']}")
    if nmr_bits:
        identifiers.append(("National record", "; ".join(nmr_bits)))
    if site.get("wiki"):
        identifiers.append(("Wikidata", site["wiki"]))
    if identifiers:
        sections.append(("Identifiers", identifiers))
    return sections


def attribution() -> str:
    return """<footer class="site-footer"><div class="wrap"><nav class="footer-nav" aria-label="Information"><a href="/about/">About</a><a href="/privacy/">Privacy</a><a href="/cookies/">Cookies</a><a href="/terms/">Terms</a><button type="button" class="cookie-settings" data-cookie-settings>Cookie settings</button></nav><p>Lock &amp; Ralston, Atlas of Hillforts of Britain and Ireland. <a href="https://doi.org/10.5284/1118744">https://doi.org/10.5284/1118744</a>. <a href="https://hillforts.arch.ox.ac.uk">hillforts.arch.ox.ac.uk</a>. Licence <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>. Map data and access notes &copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>, <a href="https://opendatacommons.org/licenses/odbl/1-0/">ODbL</a>.</p></div></footer>"""


def header(active=None) -> str:
    links = ['<a href="/#map">Map</a>']
    for name, slug in NATION_ORDER:
        current = ' aria-current="page"' if active == slug else ""
        links.append(f'<a href="/nations/{slug}/"{current}>{esc(name)}</a>')
    about_current = ' aria-current="page"' if active == "about" else ""
    links.append(f'<a href="/about/"{about_current}>About</a>')
    return f"""<a class="skip" href="#content">Skip to content</a>
<header class="site-header"><div class="wrap"><a class="brand" href="/"><img src="/assets/logo.svg" alt="Hillforts Map" width="306" height="50"></a><nav aria-label="Main">{''.join(links)}</nav></div></header>"""


def analytics_head() -> str:
    return f"""<script>
window.dataLayer = window.dataLayer || [];
function gtag(){{dataLayer.push(arguments);}}
gtag('consent', 'default', {{
  'analytics_storage': 'denied',
  'ad_storage': 'denied',
  'ad_user_data': 'denied',
  'ad_personalization': 'denied'
}});
try {{
  if (localStorage.getItem('{CONSENT_STORAGE_KEY}') === 'accepted') {{
    gtag('consent', 'update', {{'analytics_storage': 'granted'}});
  }}
}} catch (e) {{}}
</script>
<script async src="https://www.googletagmanager.com/gtag/js?id={GA_MEASUREMENT_ID}"></script>
<script>
gtag('js', new Date());
try {{
  if (localStorage.getItem('{CONSENT_STORAGE_KEY}') === 'accepted') {{
    gtag('config', '{GA_MEASUREMENT_ID}');
  }}
}} catch (e) {{}}
</script>"""


def cookie_banner() -> str:
    return f"""<div id="cookie-banner" class="cookie-banner" role="region" aria-labelledby="cookie-banner-title" aria-describedby="cookie-banner-text" hidden tabindex="-1" data-consent-key="{CONSENT_STORAGE_KEY}" data-measurement-id="{GA_MEASUREMENT_ID}">
<div class="wrap cookie-banner-inner">
<div class="cookie-banner-copy">
<p id="cookie-banner-title" class="cookie-banner-title">Cookies</p>
<p id="cookie-banner-text">Google Analytics stays off unless you accept. It tells us which pages are used. <a href="/cookies/">Cookie policy</a></p>
</div>
<div class="cookie-banner-actions">
<button type="button" class="cookie-choice" id="cookie-reject">Reject</button>
<button type="button" class="cookie-choice" id="cookie-accept">Accept</button>
</div>
</div>
</div>"""


def shell(title, description, robots, canonical, body, active=None, json_ld=None, include_map=True, og_image=None, og_alt=None) -> str:
    if isinstance(json_ld, list):
        blocks = [block for block in json_ld if block]
    elif json_ld:
        blocks = [json_ld]
    else:
        blocks = []
    ld = ""
    for block in blocks:
        payload = json.dumps(block, ensure_ascii=False).replace("<", "\\u003c")
        ld += f'<script type="application/ld+json">{payload}</script>'
    map_head = ""
    map_scripts = ""
    image = og_image or f"{BASE}/assets/og.png"
    image_alt = og_alt or "Hillforts Map"
    twitter_image = f'\n<meta name="twitter:image" content="{esc(image)}">' if og_image else ""
    if include_map:
        map_head = """<link rel="stylesheet" href="/assets/vendor/leaflet.css">
<link rel="stylesheet" href="/assets/vendor/MarkerCluster.css">
<link rel="stylesheet" href="/assets/vendor/MarkerCluster.Default.css">"""
        map_scripts = """<script src="/assets/vendor/leaflet.js"></script>
<script src="/assets/vendor/leaflet.markercluster.js"></script>
<script src="/assets/directory.js"></script>"""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
{analytics_head()}
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<meta name="robots" content="{robots}">
<link rel="canonical" href="{esc(canonical)}">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/assets/favicon-32.png" type="image/png" sizes="32x32">
<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png" sizes="180x180">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{esc(canonical)}">
<meta property="og:image" content="{esc(image)}">
<meta property="og:image:alt" content="{esc(image_alt)}">
<meta name="twitter:card" content="summary_large_image">{twitter_image}
{map_head}
<link rel="stylesheet" href="/assets/site.css">
{ld}
</head>
<body>
{header(active)}
{cookie_banner()}
<main id="content">{body}</main>
{attribution()}
{map_scripts}
<script src="/assets/consent.js"></script>
</body>
</html>
"""


def write(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def render_facts(site) -> str:
    blocks = []
    for heading, rows in fact_rows(site):
        body = "".join(f"<dt>{esc(label)}</dt><dd>{esc(value)}</dd>" for label, value in rows if value)
        blocks.append(f"<h3>{esc(heading)}</h3><dl class=\"facts\">{body}</dl>")
    return "".join(blocks)


def render_links(site) -> str:
    items = "".join(
        f'<li><a href="{esc(url)}" rel="noopener noreferrer">{esc(label)}</a></li>'
        for label, url in source_links(site)
    )
    return f"<h3>Sources</h3><ul class=\"links\">{items}</ul>"


def render_refs(site) -> str:
    refs = site.get("refs") or []
    if not refs:
        return ""
    items = "".join(f"<li>{esc(ref)}</li>" for ref in refs)
    return f"<h3>References</h3><ol class=\"refs\">{items}</ol>"


def list_item(site) -> str:
    type_bits = [TYPE_LABELS[code] for code in (site.get("types") or [])[:2]]
    meta = [bit for bit in [site.get("county")] if bit]
    meta.extend(labels(site.get("condition"), CONDITION_LABELS))
    meta.extend(bit[:1].upper() + bit[1:] for bit in type_bits)
    return (
        f'<li data-site data-slug="{esc(site["slug"])}" '
        f'data-types="{" ".join(site.get("types") or [])}" '
        f'data-condition="{" ".join(site.get("condition") or [])}" '
        f'data-morph="{" ".join(morph_parents(site.get("morph")))}" '
        f'data-scheduled="{"1" if site.get("scheduled") else "0"}" '
        f'data-search="{esc(search_text(site))}">'
        f'<a href="/sites/{esc(site["slug"])}/">{esc(site["name"])}</a>'
        f'<span>{esc(" · ".join(meta))}</span></li>'
    )


METRES_PER_MILE = 1609.344
YARDS_PER_METRE = 1 / 0.9144
# Yards under about a quarter of a mile. The cutoff is 0.3 miles so a walk
# of roughly 400–480 metres stays in yards rather than reading as "0.3 miles".
YARD_LIMIT_METRES = 0.3 * METRES_PER_MILE


def travel_distance(metres) -> str:
    metres = int(metres)
    if metres < YARD_LIMIT_METRES:
        yards = max(10, int(round(metres * YARDS_PER_METRE / 10.0) * 10))
        return f"{yards} yards"
    text = f"{metres / METRES_PER_MILE:.1f}"
    if text.endswith(".0"):
        text = text[:-2]
    unit = "mile" if text == "1" else "miles"
    return f"{text} {unit}"


def compass(lat1, lon1, lat2, lon2) -> str:
    dlon = math.radians(lon2 - lon1)
    lat1r = math.radians(lat1)
    lat2r = math.radians(lat2)
    easting = math.sin(dlon) * math.cos(lat2r)
    northing = math.cos(lat1r) * math.sin(lat2r) - math.sin(lat1r) * math.cos(lat2r) * math.cos(dlon)
    bearing = (math.degrees(math.atan2(easting, northing)) + 360) % 360
    names = ["north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west"]
    return names[int((bearing + 22.5) // 45) % 8]


def haversine_m(lat1, lon1, lat2, lon2) -> float:
    radius = 6371000
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlng = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlng / 2) ** 2
    return 2 * radius * math.asin(math.sqrt(a))


def nearest_hillforts(sites):
    cell = 0.1
    grid = defaultdict(list)
    for index, site in enumerate(sites):
        grid[(math.floor(site["lat"] / cell), math.floor(site["lon"] / cell))].append(index)
    found = {}
    for index, site in enumerate(sites):
        chosen = []
        cx = math.floor(site["lat"] / cell)
        cy = math.floor(site["lon"] / cell)
        for span in (1, 2, 4, 8, 16):
            candidates = []
            for dx in range(-span, span + 1):
                for dy in range(-span, span + 1):
                    for other_index in grid.get((cx + dx, cy + dy), ()):
                        if other_index == index:
                            continue
                        other = sites[other_index]
                        metres = haversine_m(site["lat"], site["lon"], other["lat"], other["lon"])
                        candidates.append((metres, other_index))
            candidates.sort()
            if len(candidates) >= 5:
                limit = span * cell * 90000 * math.cos(math.radians(site["lat"]))
                if candidates[4][0] <= limit or span == 16:
                    chosen = candidates[:5]
                    break
        neighbors = []
        for metres, other_index in chosen:
            other = sites[other_index]
            neighbors.append({
                "slug": other["slug"],
                "name": other["name"],
                "metres": int(round(metres)),
                "bearing": compass(site["lat"], site["lon"], other["lat"], other["lon"]),
            })
        found[site["slug"]] = neighbors
    return found


def load_featured(sites):
    """Atlas codes for forts people search by name. Notes in the file are not published."""
    if not FEATURED.is_file():
        raise SystemExit("data/featured_forts.json is missing")
    payload = json.loads(FEATURED.read_text(encoding="utf-8"))
    queries = payload.get("queries")
    if not isinstance(queries, list):
        raise SystemExit("data/featured_forts.json needs a queries list")
    by_code = {site["code"]: site for site in sites}
    ordered = []
    seen = set()
    for entry in queries:
        ids = entry.get("ids")
        if not isinstance(ids, list):
            raise SystemExit(f"featured query {entry.get('query')!r} needs an ids list")
        for code in ids:
            if not isinstance(code, str) or code not in by_code:
                raise SystemExit(f"featured fort {code!r} is not an Atlas code")
            if code in seen:
                continue
            seen.add(code)
            ordered.append(by_code[code])
    return ordered


def featured_in(group, featured):
    slugs = {site["slug"] for site in group}
    return [site for site in featured if site.get("index") and site["slug"] in slugs]


def indexed_visit_targets(sites, neighbors):
    """Two to four indexed forts, skipping any already among the five nearest."""
    indexed = [site for site in sites if site.get("index")]
    indexed_slugs = {site["slug"] for site in indexed}
    found = {}
    for site in sites:
        near = neighbors.get(site["slug"]) or []
        already = [item for item in near if item["slug"] in indexed_slugs]
        if len(already) >= 2:
            found[site["slug"]] = []
            continue
        taken = {item["slug"] for item in near}
        taken.add(site["slug"])
        ranked = []
        for other in indexed:
            if other["slug"] in taken:
                continue
            metres = haversine_m(site["lat"], site["lon"], other["lat"], other["lon"])
            ranked.append((metres, other["code"], other))
        ranked.sort()
        chosen = []
        for metres, _code, other in ranked[: 3 - len(already)]:
            chosen.append({
                "slug": other["slug"],
                "name": other["name"],
                "metres": int(round(metres)),
                "bearing": compass(site["lat"], site["lon"], other["lat"], other["lon"]),
            })
        found[site["slug"]] = chosen
    return found


WAY_PHRASE = {
    "public-footpath": "public footpath",
    "public-bridleway": "public bridleway",
    "footway": "footpath",
    "path": "path",
    "track": "track",
}


def fort_link_labels(groups, by_slug, by_name) -> dict:
    """Anchor text for nearby forts, disambiguated when names collide."""
    import hub_copy

    context = []
    seen = set()
    for group in groups:
        for item in group or []:
            other = by_slug.get(item["slug"])
            if other is None or other["code"] in seen:
                continue
            context.append(other)
            seen.add(other["code"])
    labels = {}
    for other in context:
        peers = hub_copy.label_context(other, context, by_name)
        labels[other["slug"]] = hub_copy.public_label(other, peers)
    return labels


def getting_there(site, record, neighbors, indexed_extra=None, labels=None) -> str:
    record = record or {}
    items = []
    for index, park in enumerate(record.get("parking") or []):
        bearing = compass(site["lat"], site["lon"], park["lat"], park["lon"])
        distance = travel_distance(park["metres"])
        label = "Nearest car park" if index == 0 else "Next closest car park"
        name = (park.get("name") or "").strip()
        if name:
            sentence = f"{label}: {name}, {distance} to the {bearing}."
        else:
            sentence = f"{label}: {distance} to the {bearing}."
        url = f"https://www.google.com/maps/dir/?api=1&destination={park['lat']:.5f},{park['lon']:.5f}"
        items.append(
            f"<li>{esc(sentence)} <a href=\"{esc(url)}\" rel=\"noopener noreferrer\">Directions</a></li>"
        )
    way = record.get("way")
    if way and way.get("kind") in WAY_PHRASE:
        noun = WAY_PHRASE[way["kind"]]
        distance = travel_distance(way["metres"])
        name = (way.get("name") or "").strip()
        if name:
            sentence = f"Closest {noun}: {name}, within {distance}."
        else:
            sentence = f"Closest {noun}: within {distance}."
        items.append(f"<li>{esc(sentence)}</li>")
    place = record.get("place")
    if place and place.get("name") and place.get("kind") in {"town", "village"}:
        bearing = compass(site["lat"], site["lon"], place["lat"], place["lon"])
        distance = travel_distance(place["metres"])
        sentence = f"Nearest {place['kind']}: {place['name']}, {distance} to the {bearing}."
        items.append(f"<li>{esc(sentence)}</li>")
    parts = []
    if items:
        parts.append(f"<h3>Getting there</h3><ul class=\"getting-there\">{''.join(items)}</ul>")
    if neighbors:
        entries = []
        for other in neighbors:
            link = f'<a href="/sites/{esc(other["slug"])}/">{esc((labels or {}).get(other["slug"], other["name"]))}</a>'
            distance = esc(travel_distance(other["metres"]))
            bearing = esc(other["bearing"])
            entries.append(f'<li class="nearby-fort">{link} is {distance} to the {bearing}.</li>')
        parts.append(f"<h3>Other hill forts nearby</h3><ul class=\"nearby-forts\">{''.join(entries)}</ul>")
    if indexed_extra:
        entries = []
        for other in indexed_extra:
            link = f'<a href="/sites/{esc(other["slug"])}/">{esc((labels or {}).get(other["slug"], other["name"]))}</a>'
            distance = esc(travel_distance(other["metres"]))
            bearing = esc(other["bearing"])
            entries.append(f'<li class="visit-nearby">{link} is {distance} to the {bearing}.</li>')
        parts.append(f"<h3>Hillforts to visit nearby</h3><ul class=\"visit-nearby\">{''.join(entries)}</ul>")
    return "".join(parts)


NEARBY_INDEXED_MIN = 6
NEARBY_INDEXED_MAX = 8
VISITOR_KEYS = {"parking", "summit", "walk", "routes", "rightsOfWay"}
PARKING_KEYS = {"name", "lat", "lon", "ele", "operator", "osmType", "osmId"}
SUMMIT_KEYS = {"name", "lat", "lon", "ele", "osmType", "osmId"}
WALK_KEYS = {
    "from",
    "pathMetres",
    "approachMetres",
    "wayKinds",
    "nearFortMetres",
    "nearSummitMetres",
}
ROUTE_KEYS = {"name", "withinMetres"}
ROW_KEYS = {"kind", "ref", "withinMetres"}
OSM_TYPES = {"node", "way", "relation"}
WALK_KIND_PHRASE = {
    "public-footpath": "a public footpath",
    "public-bridleway": "a public bridleway",
    "bridleway": "a bridleway",
    "footway": "footways",
    "steps": "steps",
    "path": "paths",
    "track": "tracks",
}

_OS_PAIRS = [
    ["SV", "SW", "SX", "SY", "SZ", "TV", "TW"],
    ["SQ", "SR", "SS", "ST", "SU", "TQ", "TR"],
    ["SL", "SM", "SN", "SO", "SP", "TL", "TM"],
    ["SF", "SG", "SH", "SJ", "SK", "TF", "TG"],
    ["SA", "SB", "SC", "SD", "SE", "TA", "TB"],
    ["NV", "NW", "NX", "NY", "NZ", "OV", "OW"],
    ["NQ", "NR", "NS", "NT", "NU", "OQ", "OR"],
    ["NL", "NM", "NN", "NO", "NP", "OL", "OM"],
    ["NF", "NG", "NH", "NJ", "NK", "OF", "OG"],
    ["NA", "NB", "NC", "ND", "NE", "OA", "OB"],
    ["HV", "HW", "HX", "HY", "HZ"],
    ["HQ", "HR", "HS", "HT", "HU"],
    ["HL", "HM", "HN", "HO", "HP"],
]


def _require_keys(code, label, payload, allowed):
    if not isinstance(payload, dict):
        raise SystemExit(f"{code} {label} must be an object")
    unknown = sorted(set(payload) - allowed)
    if unknown:
        raise SystemExit(f"{code} {label} has unknown keys: {', '.join(unknown)}")


def _finite_number(code, label, value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise SystemExit(f"{code} {label} must be a number")
    number = float(value)
    if not math.isfinite(number):
        raise SystemExit(f"{code} {label} must be a finite number")
    return number


def _osm_id(code, label, payload):
    osm_type = payload.get("osmType")
    osm_id = payload.get("osmId")
    if (osm_type is None) != (osm_id is None):
        raise SystemExit(f"{code} {label} osmType and osmId must be set together")
    if osm_type is None:
        return
    if osm_type not in OSM_TYPES:
        raise SystemExit(f"{code} {label} osmType {osm_type!r} is not node, way, or relation")
    if isinstance(osm_id, bool) or not isinstance(osm_id, int) or osm_id <= 0:
        raise SystemExit(f"{code} {label} osmId must be a positive integer")


def os_grid_ref(lat, lon) -> str:
    """Six-figure National Grid reference for a WGS84 coordinate."""
    easting, northing = _wgs84_to_osgb(lat, lon)
    east_square = int(math.floor(easting / 100000))
    north_square = int(math.floor(northing / 100000))
    east_fig = int(round((easting - east_square * 100000) / 100))
    north_fig = int(round((northing - north_square * 100000) / 100))
    if east_fig == 1000:
        east_fig = 0
        east_square += 1
    if north_fig == 1000:
        north_fig = 0
        north_square += 1
    if not (0 <= north_square < len(_OS_PAIRS)):
        raise SystemExit(f"grid northing {northing:.0f} is outside the letter grid")
    row = _OS_PAIRS[north_square]
    if not (0 <= east_square < len(row)):
        raise SystemExit(f"grid easting {easting:.0f} is outside the letter grid")
    return f"{row[east_square]} {east_fig:03d}{north_fig:03d}"


def _wgs84_to_osgb(lat, lon, height=0.0):
    lat_r = math.radians(lat)
    lon_r = math.radians(lon)
    major, minor = 6378137.0, 6356752.3142
    eccentricity = (major * major - minor * minor) / (major * major)
    nu = major / math.sqrt(1 - eccentricity * math.sin(lat_r) ** 2)
    x = (nu + height) * math.cos(lat_r) * math.cos(lon_r)
    y = (nu + height) * math.cos(lat_r) * math.sin(lon_r)
    z = ((1 - eccentricity) * nu + height) * math.sin(lat_r)
    tx, ty, tz = -446.448, 125.157, -542.060
    rx = math.radians(-0.1502 / 3600)
    ry = math.radians(-0.2470 / 3600)
    rz = math.radians(-0.8421 / 3600)
    scale = 20.4894e-6
    x2 = tx + (1 + scale) * x - rz * y + ry * z
    y2 = ty + rz * x + (1 + scale) * y - rx * z
    z2 = tz - ry * x + rx * y + (1 + scale) * z
    airy_a, airy_b = 6377563.396, 6356256.909
    airy_e = (airy_a * airy_a - airy_b * airy_b) / (airy_a * airy_a)
    plan = math.hypot(x2, y2)
    lat2 = math.atan2(z2, plan * (1 - airy_e))
    for _ in range(6):
        nu2 = airy_a / math.sqrt(1 - airy_e * math.sin(lat2) ** 2)
        lat2 = math.atan2(z2 + airy_e * nu2 * math.sin(lat2), plan)
    lon2 = math.atan2(y2, x2)
    scale_factor = 0.9996012717
    lat0 = math.radians(49)
    lon0 = math.radians(-2)
    north0, east0 = -100000.0, 400000.0
    n = (airy_a - airy_b) / (airy_a + airy_b)
    n2, n3 = n * n, n * n * n
    nu = airy_a * scale_factor / math.sqrt(1 - airy_e * math.sin(lat2) ** 2)
    rho = airy_a * scale_factor * (1 - airy_e) / (1 - airy_e * math.sin(lat2) ** 2) ** 1.5
    eta2 = nu / rho - 1
    meridian = airy_b * scale_factor * (
        (1 + n + 5 / 4 * n2 + 5 / 4 * n3) * (lat2 - lat0)
        - (3 * n + 3 * n2 + 21 / 8 * n3) * math.sin(lat2 - lat0) * math.cos(lat2 + lat0)
        + (15 / 8 * n2 + 15 / 8 * n3) * math.sin(2 * (lat2 - lat0)) * math.cos(2 * (lat2 + lat0))
        - (35 / 24 * n3) * math.sin(3 * (lat2 - lat0)) * math.cos(3 * (lat2 + lat0))
    )
    one = meridian + north0
    two = nu / 2 * math.sin(lat2) * math.cos(lat2)
    three = nu / 24 * math.sin(lat2) * math.cos(lat2) ** 3 * (5 - math.tan(lat2) ** 2 + 9 * eta2)
    three_a = nu / 720 * math.sin(lat2) * math.cos(lat2) ** 5 * (
        61 - 58 * math.tan(lat2) ** 2 + math.tan(lat2) ** 4
    )
    four = nu * math.cos(lat2)
    five = nu / 6 * math.cos(lat2) ** 3 * (nu / rho - math.tan(lat2) ** 2)
    six = nu / 120 * math.cos(lat2) ** 5 * (
        5 - 18 * math.tan(lat2) ** 2 + math.tan(lat2) ** 4 + 14 * eta2 - 58 * math.tan(lat2) ** 2 * eta2
    )
    delta = lon2 - lon0
    north = one + two * delta ** 2 + three * delta ** 4 + three_a * delta ** 6
    east = east0 + four * delta + five * delta ** 3 + six * delta ** 5
    return east, north


def descriptive_anchor(site) -> str:
    """Name plus the single Atlas alternative, when the record has one."""
    alts = _alts(site)
    if len(alts) == 1 and alts[0].casefold() not in site["name"].casefold():
        return f"{site['name']} ({alts[0]})"
    return site["name"]


def load_visitor_info(sites) -> dict:
    """Per-fort visitor facts. The file holds measurements, not page sentences."""
    if not VISITOR.is_file():
        return {}
    payload = json.loads(VISITOR.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise SystemExit("data/visitor_info.json needs a map of Atlas codes")
    by_code = {site["code"]: site for site in sites}
    for code, info in payload.items():
        site = by_code.get(code)
        if site is None:
            raise SystemExit(f"visitor info {code} is not an Atlas code")
        if not site.get("index"):
            raise SystemExit(f"visitor info {code} is not an indexed fort")
        _require_keys(code, "visitor info", info, VISITOR_KEYS)
        parks = info.get("parking") or []
        if not isinstance(parks, list) or not parks:
            raise SystemExit(f"{code} visitor info needs a parking list")
        names = []
        for park in parks:
            _require_keys(code, "parking", park, PARKING_KEYS)
            name = park.get("name") or ""
            if not isinstance(name, str) or not name.strip():
                raise SystemExit(f"{code} parking needs the OpenStreetMap name")
            if name in names:
                raise SystemExit(f"{code} repeats parking name {name}")
            names.append(name)
            lat = _finite_number(code, f"{name} latitude", park.get("lat"))
            lon = _finite_number(code, f"{name} longitude", park.get("lon"))
            if haversine_m(site["lat"], site["lon"], lat, lon) > 5000:
                raise SystemExit(f"{code} parking {name} is more than 5 km from the fort")
            if "ele" in park:
                ele = _finite_number(code, f"{name} elevation", park["ele"])
                if not 0 <= ele <= 1500:
                    raise SystemExit(f"{code} parking {name} elevation is out of range")
            operator = park.get("operator")
            if operator is not None and (not isinstance(operator, str) or not operator.strip()):
                raise SystemExit(f"{code} parking {name} operator must be text")
            _osm_id(code, name, park)
        summit = info.get("summit")
        if summit is not None:
            _require_keys(code, "summit", summit, SUMMIT_KEYS)
            summit_name = summit.get("name") or ""
            if summit_name not in _alts(site) and summit_name != site["name"]:
                raise SystemExit(f"{code} summit name {summit_name!r} is not the Atlas name or an alternative")
            _finite_number(code, "summit latitude", summit.get("lat"))
            _finite_number(code, "summit longitude", summit.get("lon"))
            ele = _finite_number(code, "summit elevation", summit.get("ele"))
            if site.get("altitude") is not None and int(round(ele)) != int(round(float(site["altitude"]))):
                raise SystemExit(
                    f"{code} summit elevation {ele} does not match the Atlas altitude {site['altitude']}"
                )
            _osm_id(code, "summit", summit)
        walk = info.get("walk")
        if walk is not None:
            _require_keys(code, "walk", walk, WALK_KEYS)
            if walk.get("from") not in names:
                raise SystemExit(f"{code} walk does not start at a listed car park")
            for label in ("pathMetres", "nearFortMetres", "nearSummitMetres"):
                metres = _finite_number(code, label, walk.get(label))
                if not 0 <= metres <= 20000:
                    raise SystemExit(f"{code} {label} is out of range")
            if "approachMetres" in walk:
                approach = _finite_number(code, "approachMetres", walk["approachMetres"])
                if not 0 <= approach <= 500:
                    raise SystemExit(f"{code} approachMetres is out of range")
            kinds = walk.get("wayKinds")
            if not isinstance(kinds, list) or not kinds:
                raise SystemExit(f"{code} walk needs wayKinds")
            for kind in kinds:
                if kind not in WALK_KIND_PHRASE:
                    raise SystemExit(f"{code} walk kind {kind!r} is not supported")
        for label, rows, allowed in (
            ("route", info.get("routes") or [], ROUTE_KEYS),
            ("right of way", info.get("rightsOfWay") or [], ROW_KEYS),
        ):
            if not isinstance(rows, list):
                raise SystemExit(f"{code} {label} list must be a list")
            for row in rows:
                _require_keys(code, label, row, allowed)
                row_name = row.get("name") or row.get("ref") or row.get("kind")
                if not isinstance(row_name, str) or not row_name.strip():
                    raise SystemExit(f"{code} {label} needs a name")
                if label == "right of way" and row.get("kind") not in WAY_PHRASE:
                    raise SystemExit(f"{code} right of way kind {row.get('kind')!r} is not supported")
                metres = _finite_number(code, f"{row_name} distance", row.get("withinMetres"))
                if not 0 <= metres <= 5000:
                    raise SystemExit(f"{code} {row_name} distance is out of range")
    return payload


def nearest_indexed_forts(site, sites, limit=NEARBY_INDEXED_MAX):
    """Nearest indexed forts, excluding the fort itself and every noindexed page."""
    ranked = []
    for other in sites:
        if other["code"] == site["code"] or not other.get("index"):
            continue
        metres = haversine_m(site["lat"], site["lon"], other["lat"], other["lon"])
        ranked.append((metres, other["code"], other))
    ranked.sort()
    chosen = []
    for metres, _code, other in ranked[:limit]:
        chosen.append({
            "slug": other["slug"],
            "name": other["name"],
            "metres": int(round(metres)),
            "bearing": compass(site["lat"], site["lon"], other["lat"], other["lon"]),
            "site": other,
        })
    return chosen


def _count_phrase(value, singular, plural) -> str:
    number = format_number(value)
    word = singular if value == 1 else plural
    return f"{number} {word}"


def history_parts(site):
    """Factual history lines from structured Atlas fields. No narrative columns."""
    dating = ""
    periods = [PERIOD_LABELS[code] for code in site.get("periods") or [] if code != "unknown" and code in PERIOD_LABELS]
    methods = [item for item in (site.get("dating") or []) if item]
    if periods or methods:
        dating = "Dating evidence is recorded"
        if periods:
            dating += " for " + join_and(periods)
        if methods:
            dating += " (" + join_and(methods) + ")"
        reliability = site.get("datingReliability")
        if reliability and reliability != "D - None":
            dating += f". Reliability is recorded as {reliability}"
        dating += "."
    sentences = []
    alts = _alts(site)
    if alts:
        sentences.append("Other names on the record: " + join_and(alts) + ".")
    condition = labels(site.get("condition"), CONDITION_LABELS)
    if condition:
        sentences.append("Condition is recorded as " + join_and(condition) + ".")
    defence = []
    if site.get("ramparts") is not None:
        defence.append(_count_phrase(site["ramparts"], "rampart", "ramparts"))
    morphs = [label for label in labels(site.get("morph"), MORPH_LABELS) if label != "unknown"]
    if morphs:
        defence.append("a " + join_and(morphs) + " form")
    if "circuit" in site:
        defence.append("a complete rampart circuit" if site["circuit"] else "no complete rampart circuit")
    if site.get("ditchCount") is not None:
        defence.append(_count_phrase(site["ditchCount"], "ditch", "ditches"))
    quadrants = site.get("quadrants") or {}
    if quadrants:
        order = [("ne", "NE"), ("se", "SE"), ("sw", "SW"), ("nw", "NW")]
        text = ", ".join(
            f"{label} {format_number(quadrants[key])}" for key, label in order if key in quadrants
        )
        defence.append("ramparts by quadrant " + text)
    if defence:
        sentences.append("Defences recorded: " + join_and(defence) + ".")
    if site.get("enclosed") is not None:
        sentences.append(f"The enclosed area is {format_number(site['enclosed'])} hectares.")
    if site.get("areas"):
        sentences.append(
            "Enclosure areas on the record: "
            + join_and(f"{format_number(area)} hectares" for area in site["areas"])
            + "."
        )
    if site.get("footprint") is not None:
        sentences.append(f"The footprint is {format_number(site['footprint'])} hectares.")
    if site.get("surface"):
        sentences.append(
            "Enclosing works visible on the surface: "
            + join_and(labels(site["surface"], SURFACE_LABELS))
            + "."
        )
    if site.get("excavated"):
        sentences.append(
            "Enclosing works recorded from excavation: "
            + join_and(labels(site["excavated"], EXCAVATED_LABELS))
            + "."
        )
    entrances = []
    if site.get("entrances") is not None:
        entrances.append(_count_phrase(site["entrances"], "possible original entrance", "possible original entrances"))
    if site.get("breaks") is not None:
        entrances.append(_count_phrase(site["breaks"], "break through the ramparts", "breaks through the ramparts"))
    if entrances:
        line = join_and(entrances)
        verb = "is" if len(entrances) == 1 else "are"
        sentences.append(line[:1].upper() + line[1:] + f" {verb} recorded.")
    if site.get("entranceForms"):
        sentences.append("Entrance forms recorded: " + "; ".join(site["entranceForms"]) + ".")
    if site.get("flags"):
        sentences.append("Also recorded: " + join_and(labels(site["flags"], FLAG_LABELS)) + ".")
    if site.get("investigations"):
        sentences.append("Investigations recorded: " + "; ".join(site["investigations"]) + ".")
    if site.get("finds"):
        sentences.append("Finds recorded: " + join_and(labels(site["finds"], FINDS_LABELS)) + ".")
    if site.get("interior"):
        sentences.append(
            "Interior surface evidence: " + join_and(labels(site["interior"], INTERIOR_LABELS)) + "."
        )
    if site.get("interiorExcavation"):
        sentences.append(
            "Interior excavation: " + join_and(labels(site["interiorExcavation"], INTERIOR_EX_LABELS)) + "."
        )
    return dating, sentences


def _about_climb(summit, park) -> str:
    if not summit or "ele" not in park:
        return ""
    climb = float(summit["ele"]) - float(park["ele"])
    if climb <= 0:
        return ""
    rounded = int(round(climb / 10.0) * 10)
    if rounded <= 0:
        return ""
    return f"about {rounded} metres"


def _parking_sentence(site, park) -> str:
    bearing = compass(site["lat"], site["lon"], park["lat"], park["lon"])
    metres = int(round(haversine_m(site["lat"], site["lon"], park["lat"], park["lon"])))
    distance = travel_distance(metres)
    name = park["name"]
    operator = (park.get("operator") or "").strip()
    if operator and operator.casefold() not in name.casefold():
        name = f"{name} ({operator})"
    grid = os_grid_ref(park["lat"], park["lon"])
    point = f"{format_coord(park['lat'])}, {format_coord(park['lon'])}"
    return f"{name} is {distance} to the {bearing}, at {point} ({grid})."


def _directions_url(lat, lon) -> str:
    return f"https://www.openstreetmap.org/directions?to={float(lat):.5f}%2C{float(lon):.5f}"


def osm_credit() -> str:
    return (
        '<p class="osm-credit">© <a href="https://www.openstreetmap.org/copyright">'
        "OpenStreetMap contributors</a>, "
        '<a href="https://opendatacommons.org/licenses/odbl/1-0/">ODbL</a>.</p>'
    )


def _walk_paragraphs(site, info) -> list[str]:
    walk = info.get("walk")
    if not walk:
        return []
    parks = {park["name"]: park for park in info.get("parking") or []}
    park = parks[walk["from"]]
    kinds = join_and(WALK_KIND_PHRASE[kind] for kind in walk["wayKinds"])
    distance = travel_distance(walk["pathMetres"])
    sentence = (
        f"From {park['name']}, the mapped route to the summit uses {kinds}. "
        f"The distance along them is about {distance}"
    )
    climb = _about_climb(info.get("summit"), park)
    if climb:
        sentence += f", with a climb of {climb}"
    sentence += "."
    paragraphs = [sentence]
    extra = []
    if "approachMetres" in walk:
        extra.append(f"The car park is {travel_distance(walk['approachMetres'])} from the start of that path")
    if walk.get("nearFortMetres") is not None:
        extra.append(
            f"a path passes within {travel_distance(walk['nearFortMetres'])} of the recorded position"
        )
    summit = info.get("summit") or {}
    if walk.get("nearSummitMetres") is not None and summit.get("name"):
        extra.append(
            "the route reaches within "
            f"{travel_distance(walk['nearSummitMetres'])} of the {summit['name']} summit"
        )
    for sentence in extra:
        paragraphs.append(sentence[:1].upper() + sentence[1:] + ".")
    return paragraphs


def _route_sentences(info) -> list[str]:
    sentences = []
    for route in info.get("routes") or []:
        distance = travel_distance(route["withinMetres"])
        sentences.append(f"The {route['name']} passes within {distance} of the recorded position.")
    for row in info.get("rightsOfWay") or []:
        noun = WAY_PHRASE[row["kind"]]
        distance = travel_distance(row["withinMetres"])
        ref = (row.get("ref") or "").strip()
        if ref:
            sentences.append(f"A {noun}, {ref}, passes within {distance} of the recorded position.")
        else:
            sentences.append(f"A {noun} passes within {distance} of the recorded position.")
    return sentences


def visitor_faq(site, info) -> list[tuple[str, str]]:
    """Question and plain-text answer pairs. Every answer is built from stored facts."""
    pairs = []
    parks = sorted(
        info.get("parking") or [],
        key=lambda park: haversine_m(site["lat"], site["lon"], park["lat"], park["lon"]),
    )
    if parks:
        pairs.append((
            f"Where to park for {site['name']}",
            " ".join(_parking_sentence(site, park) for park in parks),
        ))
    paragraphs = _walk_paragraphs(site, info)
    if paragraphs:
        pairs.append((f"How long is the walk up {site['name']}?", paragraphs[0]))
    dating, _others = history_parts(site)
    if dating:
        pairs.append((f"What dating is recorded for {site['name']}?", dating))
    return pairs


def render_visitor(site, info, indexed_near, county_slugs) -> str:
    parts = ['<div class="visitor">']
    parks = sorted(
        info.get("parking") or [],
        key=lambda park: haversine_m(site["lat"], site["lon"], park["lat"], park["lon"]),
    )
    if parks:
        items = []
        for park in parks:
            url = _directions_url(park["lat"], park["lon"])
            items.append(
                f"<li>{esc(_parking_sentence(site, park))} "
                f'<a href="{esc(url)}" rel="noopener noreferrer">Directions</a></li>'
            )
        parts.append(f"<h3>Where to park for {esc(site['name'])}</h3>")
        parts.append(f'<ul class="visitor-parking">{"".join(items)}</ul>')
    walk_paragraphs = _walk_paragraphs(site, info)
    route_lines = _route_sentences(info)
    if walk_paragraphs or route_lines:
        parts.append(f"<h3>How long is the walk up {esc(site['name'])}?</h3>")
        parts.extend(f"<p>{esc(paragraph)}</p>" for paragraph in walk_paragraphs)
        if route_lines:
            items = "".join(f"<li>{esc(line)}</li>" for line in route_lines)
            parts.append(f'<ul class="visitor-walks">{items}</ul>')
    if parks or walk_paragraphs or route_lines:
        parts.append(osm_credit())
    dating, history = history_parts(site)
    if dating:
        parts.append(f"<h3>What dating is recorded for {esc(site['name'])}?</h3>")
        parts.append(f"<p>{esc(dating)}</p>")
    if history:
        items = "".join(f"<li>{esc(line)}</li>" for line in history)
        parts.append("<h3>History</h3>")
        parts.append(f'<ul class="history-facts">{items}</ul>')
    if indexed_near:
        import hub_copy

        peers = [item["site"] for item in indexed_near]
        entries = []
        for item in indexed_near:
            label = hub_copy.public_label(item["site"], peers)
            link = f'<a href="/sites/{esc(item["slug"])}/">{esc(label)}</a>'
            entries.append(
                f'<li>{link} is {esc(travel_distance(item["metres"]))} to the {esc(item["bearing"])}.</li>'
            )
        parts.append("<h3>Nearby hillforts</h3>")
        parts.append(f'<ul class="indexed-nearby">{"".join(entries)}</ul>')
        county_href = f'/counties/{esc(site["countySlug"])}/'
        nation_href = f'/nations/{esc(site["nation"])}/'
        sentence = (
            f'More hillforts in <a href="{county_href}">{esc(site["county"])}</a> '
            f'and <a href="{nation_href}">{esc(site["country"])}</a>.'
        )
        second = site.get("secondCounty")
        second_slug = (county_slugs or {}).get(second)
        if second and second_slug and second_slug != site["countySlug"]:
            sentence += (
                f' Also recorded in <a href="/counties/{esc(second_slug)}/">{esc(second)}</a>.'
            )
        parts.append(f'<p class="hub-links">{sentence}</p>')
    parts.append("</div>")
    return "".join(parts)


def render_backlinks(backlinks) -> str:
    if not backlinks:
        return ""
    entries = []
    for item in backlinks:
        link = f'<a href="/sites/{esc(item["slug"])}/">{esc(item["anchor"])}</a>'
        entries.append(
            f'<li>{link} is {esc(travel_distance(item["metres"]))} to the {esc(item["bearing"])}.</li>'
        )
    return (
        '<div class="visitor"><h3>Nearby hillforts</h3>'
        f'<ul class="indexed-nearby">{"".join(entries)}</ul></div>'
    )


def visitor_hub_html(county_slug, visitor_info, by_code) -> str:
    items = []
    for code in visitor_info:
        site = by_code[code]
        if site.get("countySlug") != county_slug or not site.get("index"):
            continue
        items.append(
            f'<li><a href="/sites/{esc(site["slug"])}/">{esc(descriptive_anchor(site))}</a></li>'
        )
    if not items:
        return ""
    return f'<h2>Parking and walks</h2><ul class="county-grid visitor-forts">{"".join(items)}</ul>'


def faq_json(pairs) -> dict:
    return {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": question,
                "acceptedAnswer": {"@type": "Answer", "text": answer},
            }
            for question, answer in pairs
        ],
    }


def render_photo(site, photo) -> str:
    slug = site["slug"]
    alt = f"{site['name']} hillfort"
    wide_w = int(photo["wideWidth"])
    wide_h = int(photo["wideHeight"])
    src = f"/assets/photos/{slug}-1200.webp"
    narrow_w = int(photo.get("narrowWidth") or 0)
    srcset = ""
    if narrow_w:
        narrow = f"/assets/photos/{slug}-600.webp"
        srcset = (
            f' srcset="{narrow} {narrow_w}w, {src} {wide_w}w"'
            ' sizes="(max-width: 736px) 100vw, 736px"'
        )
    author = photo.get("author") or "Unknown"
    caption = (
        f'Photo: {esc(author)}, '
        f'<a href="{esc(photo["licenceUrl"])}" rel="noopener noreferrer">{esc(photo["licence"])}</a>, '
        f'via <a href="{esc(photo["page"])}" rel="noopener noreferrer">{esc(photo["via"])}</a>'
    )
    return (
        '<figure class="fort-photo">'
        f'<img src="{src}"{srcset} width="{wide_w}" height="{wide_h}" '
        f'alt="{esc(alt)}" loading="lazy" decoding="async">'
        f"<figcaption>{caption}</figcaption>"
        "</figure>"
    )


def default_title(site) -> str:
    return f"{site['name']}, {site.get('county')}{TITLE_BRAND}"


def default_description(site) -> str:
    description = (
        f"Atlas of Hillforts record {site['code']}, {site['name']}, "
        f"{site.get('county')}, {site.get('country')}."
    )
    if site.get("index"):
        description = visitor_copy(site)[0]
        if len(description) > 180:
            description = description[:177].rstrip() + "..."
    return description


def _alts(site) -> list:
    return [item for item in (site.get("alt") or []) if isinstance(item, str) and item]


def load_title_meta() -> dict:
    """Atlas-code overrides for the title and meta description.

    The file chooses which structured fact or alias to surface. Wording is
    assembled here from the site record and the access cache. Notes are not
    a permitted key, and nothing in the file is printed on its own.
    """
    if not TITLE_META.is_file():
        raise SystemExit("data/title_meta.json is missing")
    payload = json.loads(TITLE_META.read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or not payload:
        raise SystemExit("data/title_meta.json needs a map of Atlas codes")
    for code, spec in payload.items():
        if not isinstance(code, str) or not isinstance(spec, dict):
            raise SystemExit(f"title meta {code!r} must be an object")
        unknown = sorted(set(spec) - TITLE_META_KEYS)
        if unknown:
            raise SystemExit(f"{code} has unknown title meta keys: {', '.join(unknown)}")
    return payload


def _check_alias(site, spec) -> None:
    alias = spec.get("alias")
    alias_in = spec.get("aliasIn")
    if bool(alias) != bool(alias_in):
        raise SystemExit(f"{site['code']} alias and aliasIn must be set together")
    if spec.get("aliasOf") and alias_in != "alt-form":
        raise SystemExit(f"{site['code']} aliasOf is only for an alt-form")
    if spec.get("aliasStyle") not in (None, "paren"):
        raise SystemExit(f"{site['code']} aliasStyle must be paren")
    if spec.get("aliasStyle") == "paren" and (spec.get("also") or spec.get("alsoAll")):
        raise SystemExit(f"{site['code']} paren title form cannot also list aliases in the opening")
    if spec.get("mentionAliases") and (spec.get("also") or spec.get("alsoAll") or spec.get("aliasStyle") == "paren"):
        raise SystemExit(f"{site['code']} mentionAliases already lists the alternative names")
    alts = _alts(site)
    if not alias:
        return
    if alias_in == "alt":
        if alias not in alts:
            raise SystemExit(f"{site['code']} alias {alias!r} is not an Atlas alternative name")
    elif alias_in == "alt-form":
        source = spec.get("aliasOf") or ""
        if source not in alts or not source.startswith(alias + " "):
            raise SystemExit(f"{site['code']} alias {alias!r} is not a form of an Atlas alternative name")
    elif alias_in == "name":
        folded = " ".join(site["name"].replace("-", " ").split()).lower()
        form = " ".join(str(alias).replace("-", " ").split()).lower()
        if not form or form not in folded:
            raise SystemExit(f"{site['code']} alias {alias!r} is not a form of the Atlas name")
    elif alias_in == "approved":
        if APPROVED_TITLE_ALIASES.get(site["code"]) != alias:
            raise SystemExit(f"{site['code']} alias {alias!r} is not an approved title form")
    else:
        raise SystemExit(f"{site['code']} unknown aliasIn {alias_in!r}")
    also = spec.get("also")
    if also is not None and also not in alts:
        raise SystemExit(f"{site['code']} also-name {also!r} is not an Atlas alternative name")


def seo_title(site, spec) -> str:
    if spec.get("titleLead") and (spec.get("place") or spec.get("alias")):
        raise SystemExit(f"{site['code']} title lead cannot be combined with a place or alias")
    if spec.get("place") and spec.get("alias"):
        raise SystemExit(f"{site['code']} title cannot take both a place and an alias")
    county = site.get("county") or ""
    if not county:
        raise SystemExit(f"{site['code']} has no county for the title")
    if spec.get("titleLead"):
        head = f"{spec['titleLead']}, {county}"
    elif spec.get("place"):
        head = f"{site['name']}, {spec['place']}, {county}"
    elif spec.get("alias"):
        head = f"{site['name']} ({spec['alias']}), {county}"
    else:
        head = f"{site['name']}, {county}"
    if "|" in head:
        raise SystemExit(f"{site['code']} title head must leave the brand suffix to the builder")
    return head + TITLE_BRAND


def _subject(site, spec) -> str:
    name = site["name"]
    if spec.get("mentionAliases"):
        return name
    if spec.get("aliasStyle") == "paren":
        return f"{name} ({spec['alias']})"
    if spec.get("alsoAll"):
        also_items = _alts(site)
        if not also_items:
            raise SystemExit(f"{site['code']} has no alternative names to list")
    elif spec.get("also"):
        also_items = [spec["also"]]
    elif spec.get("alias") and spec.get("aliasIn") == "alt":
        also_items = [spec["alias"]]
    else:
        also_items = []
    if also_items:
        return f"{name}, also {join_and(also_items)},"
    return name


def _kind_phrase(site, spec) -> str:
    type_labels = labels(site.get("types"), TYPE_LABELS)
    mode = spec.get("types") or "all"
    if not type_labels:
        kind = "hillfort"
    elif mode == "first":
        kind = type_labels[0]
    elif mode == "all":
        kind = join_and(type_labels)
    else:
        raise SystemExit(f"{site['code']} unknown types mode {mode!r}")
    if not spec.get("morph"):
        return kind
    morphs = [label for label in labels(site.get("morph"), MORPH_LABELS) if label != "unknown"]
    if len(morphs) != 1:
        raise SystemExit(f"{site['code']} meta morphology needs exactly one rampart form")
    return f"{morphs[0]} {kind}"


def _topo_phrase(site, spec) -> str:
    wanted = spec.get("topo")
    if not wanted:
        return ""
    recorded = site.get("topo") or []
    if wanted is True:
        chosen = list(recorded)
    elif isinstance(wanted, list):
        missing = [code for code in wanted if code not in recorded]
        if missing:
            raise SystemExit(f"{site['code']} topographic code {missing[0]} is not on the record")
        chosen = list(wanted)
    else:
        raise SystemExit(f"{site['code']} topo must be true or a list of codes")
    if not chosen:
        raise SystemExit(f"{site['code']} has no topographic position to mention")
    places = []
    for code in chosen:
        label = TOPO_LABELS.get(code)
        if not label:
            raise SystemExit(f"{site['code']} unknown topographic code {code}")
        places.append("lowland" if code == "lowland" else article(label))
    if chosen == ["lowland"]:
        return "in a lowland setting"
    return "on " + join_and(places)


def _where_phrase(site, spec) -> str:
    parts = []
    parish = site.get("parish") or ""
    county = site.get("county") or ""
    if parish and parish != county:
        parts.append(parish)
    if county:
        parts.append(county)
    if spec.get("country"):
        country = site.get("country") or ""
        if not country:
            raise SystemExit(f"{site['code']} has no country")
        parts.append(country)
    if not parts:
        raise SystemExit(f"{site['code']} has no place for the meta description")
    return ", ".join(parts)


def seo_description(site, spec, access_record) -> str:
    """Meta description from structured fields, aliases, and cached access."""
    if "extant" not in (site.get("condition") or []):
        raise SystemExit(f"{site['code']} meta copy expects the extant condition flag")
    sentence = f"{_subject(site, spec)} is an extant {_kind_phrase(site, spec)}"
    topo = _topo_phrase(site, spec)
    if topo:
        sentence += f" {topo}"
    sentence += f" in {_where_phrase(site, spec)}"
    enclosed = bool(spec.get("enclosed"))
    altitude = bool(spec.get("altitude"))
    if enclosed and site.get("enclosed") is None:
        raise SystemExit(f"{site['code']} has no enclosed area")
    if altitude and site.get("altitude") is None:
        raise SystemExit(f"{site['code']} has no altitude")
    if enclosed and altitude:
        sentence += (
            f", enclosing {format_number(site['enclosed'])} hectares"
            f" at {format_number(site['altitude'])} m"
        )
    elif enclosed:
        sentence += f", enclosing {format_number(site['enclosed'])} hectares"
    elif altitude:
        sentence += f", at {format_number(site['altitude'])} m"
    if spec.get("ramparts"):
        count = site.get("ramparts")
        if isinstance(count, float) and not count.is_integer():
            raise SystemExit(f"{site['code']} rampart count is not a whole number")
        if not isinstance(count, (int, float)):
            raise SystemExit(f"{site['code']} has no rampart count")
        count = int(count)
        word = "rampart" if count == 1 else "ramparts"
        number = {1: "one", 2: "two", 3: "three", 4: "four"}.get(count, str(count))
        sentence += f", with {number} {word}"
    if spec.get("aspect"):
        directions = [
            ASPECT_LABELS[code]
            for code in site.get("aspect") or []
            if code != "level" and code in ASPECT_LABELS
        ]
        if not directions:
            raise SystemExit(f"{site['code']} has no facing to put in the meta description")
        sentence += f", facing {join_and(directions)}"
    sentence += "."
    if spec.get("mentionAliases"):
        alts = _alts(site)
        if not alts:
            raise SystemExit(f"{site['code']} has no alternative names to mention")
        sentence += " Other names on the record: " + join_and(alts) + "."
    if spec.get("parking"):
        parks = (access_record or {}).get("parking") or []
        if not parks:
            raise SystemExit(f"{site['code']} has no car park to put in the meta description")
        nearest = parks[0]
        bearing = compass(site["lat"], site["lon"], nearest["lat"], nearest["lon"])
        distance = travel_distance(nearest["metres"])
        sentence += f" Nearest car park: {distance} to the {bearing}."
    return sentence


def validate_title_meta(sites, access, specs=None) -> dict:
    specs = load_title_meta() if specs is None else specs
    by_code = {site["code"]: site for site in sites}
    for code, spec in specs.items():
        site = by_code.get(code)
        if site is None:
            raise SystemExit(f"title meta {code} is not an Atlas code")
        _check_alias(site, spec)
        if spec.get("place") and spec["place"] != site.get("parish"):
            raise SystemExit(f"{code} place {spec['place']!r} is not the Atlas parish")
        if spec.get("titleLead") and spec["titleLead"] != f"{site['name']} Hillfort":
            raise SystemExit(f"{code} title lead must be the Atlas name plus Hillfort")
        if spec.get("alsoAll") and not _alts(site):
            raise SystemExit(f"{code} alsoAll needs alternative names")
        title = seo_title(site, spec)
        description = seo_description(site, spec, access.get(site["slug"]))
        if len(title) > 70:
            raise SystemExit(f"{code} title is {len(title)} characters: {title}")
        if not 100 <= len(description) <= 165:
            raise SystemExit(f"{code} description is {len(description)} characters: {description}")
        if code == "EN0005" and not 140 <= len(description) <= 155:
            raise SystemExit(f"{code} description is {len(description)} characters; expected 140–155")
        if code == "EN0097" and "Walbury Hill" in description:
            raise SystemExit("Walbury Hill stays in the title only")
        lowered = description.lower()
        if "macbeth" in lowered and "Macbeth's Castle" not in description:
            raise SystemExit(f"{code} mentions Macbeth beyond the Atlas alias")
        for banned in ("shakespeare", "birnam"):
            if banned in lowered:
                raise SystemExit(f"{code} meta description adds lore: {banned}")
        if title == default_title(site) and description == default_description(site):
            raise SystemExit(f"{code} title meta does not change the title or description")
    return specs


def site_page(
    site,
    access,
    neighbors,
    photo=None,
    indexed_extra=None,
    labels=None,
    title_meta=None,
    visitor=None,
    indexed_near=None,
    backlinks=None,
    county_slugs=None,
) -> str:
    indexed = bool(site.get("index"))
    robots = "index,follow" if indexed else "noindex,follow"
    crumbs = (
        f'<p class="crumbs"><a href="/">Home</a> / '
        f'<a href="/nations/{esc(site["nation"])}/">{esc(site["country"])}</a> / '
        f'<a href="/counties/{esc(site["countySlug"])}/">{esc(site["county"])}</a> / '
        f'{esc(site["name"])}</p>'
    )
    lede = ""
    description = default_description(site)
    if indexed:
        paragraphs = visitor_copy(site)
        lede = '<div class="lede">' + "".join(f"<p>{esc(paragraph)}</p>" for paragraph in paragraphs) + "</div>"
    photo_html = ""
    og_image = None
    og_alt = None
    json_ld = None
    faq = None
    visitor_html = ""
    if visitor:
        visitor_html = render_visitor(site, visitor, indexed_near, county_slugs)
        pairs = visitor_faq(site, visitor)
        if pairs:
            faq = faq_json(pairs)
    elif backlinks:
        visitor_html = render_backlinks(backlinks)
    if indexed:
        json_ld = {
            "@context": "https://schema.org",
            "@type": "Place",
            "name": site["name"],
            "url": f"{BASE}/sites/{site['slug']}/",
            "geo": {
                "@type": "GeoCoordinates",
                "latitude": site["lat"],
                "longitude": site["lon"],
            },
            "address": {
                "@type": "PostalAddress",
                "addressRegion": site.get("county"),
                "addressCountry": "IE" if site["country"] == "Republic of Ireland" else ("IM" if site["country"] == "Isle of Man" else "GB"),
            },
        }
        if photo:
            photo_html = render_photo(site, photo)
            og_image = f"{BASE}/assets/photos/{site['slug']}-1200.webp"
            og_alt = f"{site['name']} hillfort"
            json_ld["image"] = og_image
    body = f"""<div class="wrap">
{crumbs}
<h1>{esc(site["name"])}</h1>
<p class="meta">{esc(site.get("county") or "")}, {esc(site.get("country") or "")} · Atlas {esc(site["code"])}</p>
{photo_html}
{lede}
<div class="layout">
<article class="panel">{visitor_html}{render_facts(site)}{getting_there(site, access, neighbors, indexed_extra, labels)}{render_links(site)}{render_refs(site)}</article>
<aside class="panel">
<div id="map" class="map site-map" data-mode="site" data-lat="{site["lat"]}" data-lon="{site["lon"]}" data-name="{esc(site["name"])}" role="region" aria-label="Map of {esc(site["name"])}"></div>
</aside>
</div>
</div>"""
    title = default_title(site)
    spec = (title_meta or {}).get(site["code"])
    if spec:
        title = seo_title(site, spec)
        description = seo_description(site, spec, access)
    linked_data = [block for block in (json_ld, faq) if block]
    return shell(
        title,
        description,
        robots,
        f"{BASE}/sites/{site['slug']}/",
        body,
        active=site["nation"],
        json_ld=linked_data or None,
        og_image=og_image,
        og_alt=og_alt,
    )


def hub_page(title, description, canonical, active, intro, extra, country, county, items, json_ld=None) -> str:
    results = "".join(list_item(site) for site in items)
    body = f"""<div class="wrap">
{intro}
{extra}
{FILTERS}
<p class="count" data-count></p>
<div id="map" class="map" data-mode="hub" data-scroll="1" data-country="{esc(country)}" data-county="{esc(county)}" role="region" aria-label="Map"></div>
<h2>Sites</h2>
<noscript><p class="note">The map needs JavaScript. The list below works without it.</p></noscript>
<ul class="site-list" id="results">{results}</ul>
</div>"""
    return shell(title, description, "index,follow", canonical, body, active=active, json_ld=json_ld)


def comma(value: int) -> str:
    return f"{value:,}"


def info_page(slug, title, description, body, active=None) -> None:
    write(
        DIST / slug / "index.html",
        shell(
            f"{title} | Hillforts Map",
            description,
            "index,follow",
            f"{BASE}/{slug}/",
            f'<div class="wrap prose">{body}</div>',
            active=active,
            include_map=False,
        ),
    )


def write_info_pages(site_count: int) -> None:
    ga_cookie = "_ga_" + GA_MEASUREMENT_ID.split("-", 1)[1]
    about = f"""<h1>About</h1>
<p>Hillforts Map is a map and directory of {comma(site_count)} hillforts across Britain and Ireland. It is built on the Atlas of Hillforts of Britain and Ireland.</p>
<p>The map clusters every fort. Zoom in and the groups separate until a single site is in view. You can also browse by nation and then by county or unitary authority: Scotland, England, Wales, the Republic of Ireland, Northern Ireland, and the Isle of Man. Lists and maps can be filtered by type of fort, condition, rampart layout, and whether a scheduled monument number is recorded. You can search by name, parish, or Atlas number.</p>
<p>Each site page sets out the key facts for that record, including where it is, the type and condition, and the identifiers and links held for it. Where a short introduction is shown, it was written for this site from those facts.</p>
<p><a href="/#map">Open the map</a></p>
<h2>Visiting responsibly</h2>
<p>Many hillforts are on private land, and many are scheduled monuments. A page on this site is not permission to visit. Check access before you set out, keep to public rights of way and other land you are allowed to use, and follow signs on the ground. Do not disturb the earthworks.</p>
<h2>Data source</h2>
<p>The records come from Lock &amp; Ralston, Atlas of Hillforts of Britain and Ireland. <a href="https://doi.org/10.5284/1118744">https://doi.org/10.5284/1118744</a>. <a href="https://hillforts.arch.ox.ac.uk">hillforts.arch.ox.ac.uk</a>. Licence <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>.</p>
<p>This site is shared under the same licence. Keep that attribution if you reuse the data.</p>"""
    privacy = f"""<h1>Privacy policy</h1>
<p class="meta">Last updated {POLICY_UPDATED}</p>
<p>Hillforts Map publishes this website at <a href="{BASE}/">{BASE}/</a>. This policy explains what information is processed when you use the site.</p>
<h2>Who we are</h2>
<p>Hillforts Map is the controller for this site. To contact us about privacy, email <a href="mailto:{PRIVACY_EMAIL}">{PRIVACY_EMAIL}</a>.</p>
<h2>What this site does</h2>
<p>Hillforts Map is a static directory and map. There are no accounts, no forms, no comments, no newsletter, and no advertisements.</p>
<h2>Hosting</h2>
<p>The site is hosted on GitHub Pages. When you open a page, GitHub receives the request and keeps server logs. Those logs can include your IP address, the date and time, the page address, and basic details of your browser. GitHub describes this in the <a href="https://docs.github.com/en/site-policy/privacy-policies/github-privacy-statement">GitHub Privacy Statement</a>.</p>
<h2>Map tiles</h2>
<p>Pages with a map load tiles from OpenStreetMap (<a href="https://tile.openstreetmap.org/">tile.openstreetmap.org</a>). Your browser requests those images directly from OpenStreetMap, so OpenStreetMap receives your IP address and the tile request. The <a href="https://osmfoundation.org/wiki/Privacy_Policy">OpenStreetMap Foundation privacy policy</a> describes that processing.</p>
<h2>Analytics</h2>
<p>Hillforts Map uses Google Analytics 4, measurement ID {GA_MEASUREMENT_ID}, to see which pages are used. The tag loads with analytics storage denied. The measurement itself runs, and analytics cookies are stored, only after you accept. If you have not chosen, or if you reject, analytics storage stays denied, the measurement is not sent, and analytics cookies are not set.</p>
<p>Loading the tag contacts Google, so Google receives your IP address with that script request. After you accept, Google Analytics can store cookies and measure the visit. You can change your mind at any time with Cookie settings in the footer. Rejecting leaves analytics storage denied and clears analytics cookies already stored for this site.</p>
<p>Google's handling of this information is described in the <a href="https://policies.google.com/privacy">Google Privacy Policy</a>. The site does not show ads. Advertising storage, and the related advertising choices, stay denied.</p>
<h2>Consent record</h2>
<p>Your Accept or Reject choice is stored in this browser under the localStorage key <code>{CONSENT_STORAGE_KEY}</code>. It is not sent to a Hillforts Map server. It stays on your device until you change it or clear site data. The <a href="/cookies/">cookie policy</a> lists each cookie and this storage item, with its purpose and lifetime.</p>
<h2>Why this information is used</h2>
<p>Analytics cookies are used only with your consent, under the UK GDPR and the Privacy and Electronic Communications Regulations (PECR). The consent record is stored so the site can follow that choice. Hosting logs and map tiles are part of showing you the pages and maps. GitHub and the OpenStreetMap Foundation receive those technical requests and describe them in the policies linked above.</p>
<h2>How long it is kept</h2>
<p>The consent record remains in your browser until you change it or delete site data. Google Analytics cookies last up to 2 years and are stored only after you accept. How long Google, GitHub, and the OpenStreetMap Foundation keep information they receive is set out in their own policies. Hillforts Map does not keep a separate database of visitors.</p>
<h2>Your rights</h2>
<p>Under the UK GDPR you have:</p>
<ul>
<li>the right to be informed</li>
<li>the right of access</li>
<li>the right to rectification</li>
<li>the right to erasure</li>
<li>the right to restrict processing</li>
<li>the right to data portability</li>
<li>the right to object</li>
<li>rights related to automated decision-making and profiling</li>
</ul>
<p>Hillforts Map does not make automated decisions about you that have a legal or similarly significant effect.</p>
<p>The site does not run accounts or hold a visitor database. The information above sits in your browser, or with Google if you accept analytics, with GitHub for hosting logs, and with the OpenStreetMap Foundation for map tiles. You can reject analytics, change your choice through Cookie settings, and clear cookies and site data in your browser. The policies linked above explain how those organisations handle requests about information they hold.</p>
<p>To exercise these rights with Hillforts Map, email <a href="mailto:{PRIVACY_EMAIL}">{PRIVACY_EMAIL}</a>.</p>
<p>You have the right to complain to the Information Commissioner's Office (ICO), the UK supervisory authority for data protection: <a href="https://ico.org.uk/make-a-complaint/">https://ico.org.uk/make-a-complaint/</a>.</p>
<h2>Changes</h2>
<p>If this policy changes, the date at the top will change with it.</p>"""
    cookies = f"""<h1>Cookie policy</h1>
<p class="meta">Last updated {POLICY_UPDATED}</p>
<p>This page lists the cookies and similar storage used on Hillforts Map. The <a href="/privacy/">privacy policy</a> explains the wider picture.</p>
<h2>Your choice</h2>
<p>On a first visit, a banner asks you to accept or reject analytics cookies. Accept and Reject are stored on your device, and the banner stays closed until you open Cookie settings in the footer.</p>
<p>Analytics cookies are not set before you accept, and the measurement request is not sent until you do. If you reject, analytics storage stays denied. Any analytics cookies already stored for this site are cleared. You can change your choice at any time.</p>
<h2>Storage</h2>
<h3><code>{CONSENT_STORAGE_KEY}</code></h3>
<ul>
<li>Kind: localStorage on your device. It is not a cookie sent to a server.</li>
<li>Purpose: remembers whether you accepted or rejected analytics cookies, so the banner is not shown again and analytics stays off if you rejected.</li>
<li>Lifetime: until you change the choice or clear site data for this website.</li>
<li>Set by: Hillforts Map, when you use the banner.</li>
</ul>
<h3><code>_ga</code></h3>
<ul>
<li>Kind: cookie.</li>
<li>Purpose: used by Google Analytics 4 to distinguish visitors.</li>
<li>Lifetime: 2 years.</li>
<li>Set by: Google, and only after you accept. More detail is in the <a href="https://policies.google.com/privacy">Google Privacy Policy</a>.</li>
</ul>
<h3><code>{ga_cookie}</code></h3>
<ul>
<li>Kind: cookie.</li>
<li>Purpose: used by Google Analytics 4 to keep session state for measurement ID {GA_MEASUREMENT_ID}.</li>
<li>Lifetime: 2 years.</li>
<li>Set by: Google, and only after you accept.</li>
</ul>
<h2>Requests that are not cookies set by this site</h2>
<p>Pages with a map load tiles from OpenStreetMap. That request goes from your browser to OpenStreetMap, which receives your IP address. It is not a cookie set by Hillforts Map. See the <a href="https://osmfoundation.org/wiki/Privacy_Policy">OpenStreetMap Foundation privacy policy</a>.</p>
<p>The site is hosted on GitHub Pages. GitHub keeps server logs of page requests, as described in the <a href="https://docs.github.com/en/site-policy/privacy-policies/github-privacy-statement">GitHub Privacy Statement</a>.</p>
<p>The site does not use advertising cookies. Questions about cookies can go to <a href="mailto:{PRIVACY_EMAIL}">{PRIVACY_EMAIL}</a>.</p>"""
    terms = f"""<h1>Terms of use</h1>
<p class="meta">Last updated {POLICY_UPDATED}</p>
<p>These terms cover your use of Hillforts Map at <a href="{BASE}/">{BASE}/</a>, published by Hillforts Map. The <a href="/privacy/">privacy policy</a> and <a href="/cookies/">cookie policy</a> sit alongside them. Privacy questions can go to <a href="mailto:{PRIVACY_EMAIL}">{PRIVACY_EMAIL}</a>.</p>
<h2>Disclaimer</h2>
<p>The maps, directories, and site pages are provided as-is. Hillforts Map cannot guarantee that names, locations, condition, access, or any other detail is accurate, complete, or up to date. Records can be wrong or out of date. Check an authoritative source before you rely on a page.</p>
<p>Nothing on this site grants any right of access to a hillfort, a monument, or the land it stands on. Many sites are on private land or are scheduled monuments. Any right to visit comes from the landowner and from the law, not from this website. A coordinate is a guide to the recorded location, not permission to cross land.</p>
<p>Visits are at your own risk. To the extent UK law allows, Hillforts Map is not liable for loss or damage arising from use of the site or from a visit to a place mentioned on it. Nothing in these terms limits liability that cannot be limited under UK law.</p>
<h2>Visiting</h2>
<p>Check access before you travel. Keep to public rights of way and other land you are allowed to use, follow signs, and do not disturb the earthworks.</p>
<h2>Data licence</h2>
<p>The underlying records come from Lock &amp; Ralston, Atlas of Hillforts of Britain and Ireland, <a href="https://doi.org/10.5284/1118744">https://doi.org/10.5284/1118744</a>, <a href="https://hillforts.arch.ox.ac.uk">hillforts.arch.ox.ac.uk</a>. They are used under the Creative Commons Attribution-ShareAlike 4.0 International licence (CC BY-SA 4.0): <a href="https://creativecommons.org/licenses/by-sa/4.0/">https://creativecommons.org/licenses/by-sa/4.0/</a>.</p>
<p>This site is shared under the same licence. If you share or adapt material from it that is covered by that licence, give appropriate credit, link to the licence, and distribute your adaptation under the same licence. A suitable credit line is: Lock &amp; Ralston, Atlas of Hillforts of Britain and Ireland.</p>
<p>Map tiles are loaded from OpenStreetMap. Map data and access notes are &copy; OpenStreetMap contributors, under the <a href="https://opendatacommons.org/licenses/odbl/1-0/">Open Database Licence</a> (ODbL).</p>
<h2>Using the website</h2>
<p>You may browse the site freely. Do not disrupt it, and do not put an unreasonable load on it or on the OpenStreetMap tile servers the maps use.</p>
<h2>Changes</h2>
<p>These terms may be updated. The date at the top is the date of the current version.</p>"""
    info_page(
        "about",
        "About",
        f"Hillforts Map is a directory and map of {comma(site_count)} hillforts across Britain and Ireland, built on the Atlas of Hillforts of Britain and Ireland.",
        about,
        active="about",
    )
    info_page(
        "privacy",
        "Privacy policy",
        "How Hillforts Map handles visitor information, including analytics, map tiles, hosting, and the consent record.",
        privacy,
    )
    info_page(
        "cookies",
        "Cookie policy",
        "Cookies and local storage used on Hillforts Map, including Google Analytics cookies and the consent record.",
        cookies,
    )
    info_page(
        "terms",
        "Terms of use",
        "Terms of use for Hillforts Map, including the disclaimer, visiting, and the CC BY-SA data licence.",
        terms,
    )


def home_description(site_count: int) -> str:
    return (
        f"Interactive map of {comma(site_count)} hillforts across Britain and Ireland. "
        "Browse by nation and county, or search the full directory."
    )


def _indexed_sites(sites) -> list:
    return [site for site in sites if site.get("index")]


def county_highlight_key(county) -> tuple:
    import hub_copy

    best = hub_copy.select_best(county["sites"], "county")
    indexed = _indexed_sites(county["sites"])
    if best:
        strength = sum(hub_copy.visit_score(site) for site in best)
        tier = 1
    else:
        strength = max((hub_copy.visit_score(site) for site in indexed), default=0.0)
        tier = 0
    return (-tier, -strength, -len(indexed), -len(county["sites"]), county["name"].lower())


def highlight_counties(counties: dict) -> list:
    """Flagship county hubs, spread across the nations.

    Ranking uses the hub 'best to visit' list where a county has one, and
    otherwise the strongest indexed hillfort. Every pick has an indexed fort
    page. Dorset stays in the list even if the ranking shifts.
    """
    by_nation = defaultdict(list)
    for county in counties.values():
        if _indexed_sites(county["sites"]):
            by_nation[county["nation"]].append(county)
    chosen = []
    for _name, nation in NATION_ORDER:
        slots = HIGHLIGHT_COUNTY_SLOTS.get(nation, 0)
        if slots <= 0:
            continue
        ranked = sorted(by_nation.get(nation, []), key=county_highlight_key)
        picks = ranked[:slots]
        pinned = next((county for county in ranked if county["slug"] == PINNED_COUNTY_SLUG), None)
        if pinned is not None and pinned not in picks:
            picks = ranked[: max(slots - 1, 0)]
            picks.append(pinned)
            picks.sort(key=county_highlight_key)
        chosen.extend(picks)
    return chosen


def highlight_fort(county) -> dict | None:
    """The county's leading visitable hillfort, or Maiden Castle in Dorset."""
    import hub_copy

    sites = county["sites"]
    if county["slug"] == PINNED_COUNTY_SLUG:
        pinned = next(
            (site for site in sites if site.get("slug") == PINNED_FORT_SLUG and site.get("index")),
            None,
        )
        if pinned is not None:
            return pinned
    best = hub_copy.select_best(sites, "county")
    if best:
        return best[0]
    indexed = _indexed_sites(sites)
    indexed.sort(key=lambda site: (-hub_copy.visit_score(site), site["name"].lower(), site["code"]))
    return indexed[0] if indexed else None


def highlight_forts(counties_picked: list) -> list:
    forts = []
    for county in counties_picked:
        fort = highlight_fort(county)
        if fort is not None and fort.get("index"):
            forts.append(fort)
    return forts


def highlight_html(counties_picked, forts) -> str:
    county_items = "".join(
        f'<li><a href="/counties/{esc(county["slug"])}/">{esc(county["name"])}</a>'
        f'<span>{esc(county["country"])}</span></li>'
        for county in counties_picked
    )
    fort_items = "".join(
        f'<li><a href="/sites/{esc(site["slug"])}/">{esc(site["name"])}</a>'
        f'<span>{esc(site["county"])}</span></li>'
        for site in forts
    )
    return (
        '<div class="home-highlights">'
        "<div><h2>Popular counties</h2>"
        f'<ul class="county-grid home-counties">{county_items}</ul></div>'
        "<div><h2>Notable hillforts to visit</h2>"
        f'<ul class="county-grid home-forts">{fort_items}</ul></div>'
        "</div>"
    )


def main():
    import hub_copy

    sites = json.loads(DATA.read_text(encoding="utf-8"))
    if not ACCESS.exists():
        raise SystemExit("data/access.json is missing. Run scripts/fetch_osm_access.py once and commit it.")
    access = json.loads(ACCESS.read_text(encoding="utf-8"))
    title_meta = validate_title_meta(sites, access)
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True)
    shutil.copytree(SRC / "assets", DIST / "assets")

    by_nation = defaultdict(list)
    counties = {}
    for site in sites:
        by_nation[site["nation"]].append(site)
        bucket = counties.setdefault(site["countySlug"], {
            "slug": site["countySlug"],
            "name": site["county"],
            "country": site["country"],
            "nation": site["nation"],
            "sites": [],
        })
        bucket["sites"].append(site)

    photos = {}
    if PHOTOS.exists():
        photos = json.loads(PHOTOS.read_text(encoding="utf-8"))
    photo_dir = SRC / "assets" / "photos"
    for slug, photo in photos.items():
        wide = photo_dir / f"{slug}-1200.webp"
        if not wide.is_file():
            raise SystemExit(f"missing photo {wide}")
        if int(photo.get("narrowWidth") or 0) and not (photo_dir / f"{slug}-600.webp").is_file():
            raise SystemExit(f"missing smaller photo for {slug}")
    neighbors = nearest_hillforts(sites)
    featured = load_featured(sites)
    indexed_extra = indexed_visit_targets(sites, neighbors)
    by_slug = {site["slug"]: site for site in sites}
    by_code = {site["code"]: site for site in sites}
    by_name = defaultdict(list)
    for site in sites:
        by_name[site["name"]].append(site)
    visitor_info = load_visitor_info(sites)
    county_slugs = {}
    for site in sites:
        county_slugs.setdefault(site["county"], site["countySlug"])
    indexed_near = {}
    backlinks = defaultdict(list)
    for code, info in visitor_info.items():
        fort = by_code[code]
        near = nearest_indexed_forts(fort, sites)
        if not NEARBY_INDEXED_MIN <= len(near) <= NEARBY_INDEXED_MAX:
            raise SystemExit(f"{code} has {len(near)} indexed forts nearby; expected 6–8")
        indexed_near[fort["slug"]] = near
        anchor = descriptive_anchor(fort)
        for item in near:
            other = item["site"]
            backlinks[other["slug"]].append({
                "slug": fort["slug"],
                "anchor": anchor,
                "metres": item["metres"],
                "bearing": compass(other["lat"], other["lon"], fort["lat"], fort["lon"]),
            })
    for site in sites:
        photo = photos.get(site["slug"]) if site.get("index") else None
        labels = fort_link_labels(
            [neighbors.get(site["slug"]), indexed_extra.get(site["slug"])],
            by_slug,
            by_name,
        )
        write(
            DIST / "sites" / site["slug"] / "index.html",
            site_page(
                site,
                access.get(site["slug"]),
                neighbors.get(site["slug"]),
                photo,
                indexed_extra.get(site["slug"]),
                labels,
                title_meta,
                visitor_info.get(site["code"]),
                indexed_near.get(site["slug"]),
                backlinks.get(site["slug"]),
                county_slugs,
            ),
        )

    nation_cards = []
    for name, slug in NATION_ORDER:
        group = by_nation[slug]
        nation_cards.append(
            f'<li><a href="/nations/{slug}/">{esc(name)}</a><span>{comma(len(group))} sites</span></li>'
        )
        county_cards = []
        nation_counties = [county for county in counties.values() if county["nation"] == slug]
        nation_counties.sort(key=lambda county: county["name"].lower())
        for county in nation_counties:
            county_cards.append(
                f'<li><a href="/counties/{esc(county["slug"])}/">{esc(county["name"])}</a>'
                f'<span>{comma(len(county["sites"]))} sites</span></li>'
            )
        group_sorted = sorted(group, key=lambda item: item["name"].lower())
        extra = f"<h2>Counties and unitary authorities</h2><ul class=\"county-grid\">{''.join(county_cards)}</ul>"
        canonical = f"{BASE}/nations/{slug}/"
        parts = hub_copy.hub_content(
            group,
            kind="nation",
            name=name,
            country=name,
            slug=slug,
            nation_slug=slug,
            canonical=canonical,
            featured=featured_in(group, featured),
        )
        write(
            DIST / "nations" / slug / "index.html",
            hub_page(
                parts["title"],
                parts["description"],
                canonical,
                slug,
                parts["body"],
                extra,
                name,
                "",
                group_sorted,
                parts["json_ld"],
            ),
        )

    for county in counties.values():
        group_sorted = sorted(county["sites"], key=lambda item: item["name"].lower())
        canonical = f"{BASE}/counties/{county['slug']}/"
        parts = hub_copy.hub_content(
            county["sites"],
            kind="county",
            name=county["name"],
            country=county["country"],
            slug=county["slug"],
            nation_slug=county["nation"],
            canonical=canonical,
            featured=featured_in(county["sites"], featured),
        )
        write(
            DIST / "counties" / county["slug"] / "index.html",
            hub_page(
                parts["title"],
                parts["description"],
                canonical,
                county["nation"],
                parts["body"],
                visitor_hub_html(county["slug"], visitor_info, by_code),
                county["country"],
                county["name"],
                group_sorted,
                parts["json_ld"],
            ),
        )

    featured_counties = highlight_counties(counties)
    featured_forts = highlight_forts(featured_counties)
    home = f"""<div class="wrap">
<h1>Hillforts of Britain and Ireland</h1>
<p class="intro">Hillforts Map is a directory of {comma(len(sites))} hillforts from the Atlas of Hillforts of Britain and Ireland. It covers Scotland, England, Wales, the Republic of Ireland, Northern Ireland, and the Isle of Man. The map clusters every record. Search here, or open a nation for its counties.</p>
<h2>Nations</h2>
<ul class="nation-grid">{''.join(nation_cards)}</ul>
<h2 id="map-heading">Map of all sites</h2>
{FILTERS}
<p class="count" data-count></p>
<div id="map" class="map" data-mode="hub" data-scroll="1" role="region" aria-label="Map of all hillforts"></div>
{highlight_html(featured_counties, featured_forts)}
<h2>Matching sites</h2>
<noscript><p class="note">The master map needs JavaScript. Nation and county pages list their sites without it.</p></noscript>
<ul class="site-list" id="results" data-dynamic="1"></ul>
</div>"""
    write(
        DIST / "index.html",
        shell(
            HOME_TITLE,
            home_description(len(sites)),
            "index,follow",
            f"{BASE}/",
            home,
        ),
    )

    missing = f"""<div class="wrap"><h1>Page not found</h1>
<p>That page is not on Hillforts Map.</p>
<p><a href="/">Back to the map</a></p></div>"""
    write(
        DIST / "404.html",
        shell(
            "Page not found | Hillforts Map",
            "That page is not on Hillforts Map.",
            "noindex,follow",
            f"{BASE}/404.html",
            missing,
            include_map=False,
        ),
    )

    write_info_pages(len(sites))

    map_sites = []
    for site in sites:
        map_sites.append({
            "slug": site["slug"],
            "name": site["name"],
            "lat": site["lat"],
            "lon": site["lon"],
            "country": site["country"],
            "county": site["county"],
            "types": site.get("types") or [],
            "condition": site.get("condition") or [],
            "morph": morph_parents(site.get("morph")),
            "scheduled": bool(site.get("scheduled")),
            "search": search_text(site),
        })
    (DIST / "data").mkdir(parents=True, exist_ok=True)
    (DIST / "data" / "map.json").write_text(
        json.dumps({"sites": map_sites}, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )

    today = date.today().isoformat()
    urls = [f"{BASE}/"]
    urls.extend(f"{BASE}/{slug}/" for slug in INFO_PAGES)
    urls.extend(f"{BASE}/nations/{slug}/" for _name, slug in NATION_ORDER)
    urls.extend(f"{BASE}/counties/{county['slug']}/" for county in sorted(counties.values(), key=lambda item: item["slug"]))
    urls.extend(f"{BASE}/sites/{site['slug']}/" for site in sites if site.get("index"))
    body = ["<?xml version=\"1.0\" encoding=\"UTF-8\"?>", '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for url in urls:
        body.append(f"<url><loc>{esc(url)}</loc><lastmod>{today}</lastmod></url>")
    body.append("</urlset>")
    write(DIST / "sitemap.xml", "\n".join(body) + "\n")
    write(DIST / "robots.txt", "User-agent: *\nAllow: /\n\nSitemap: https://hillfortsmap.co.uk/sitemap.xml\n")
    write(DIST / "CNAME", "hillfortsmap.co.uk\n")
    write(DIST / ".nojekyll", "")
    indexed = sum(1 for site in sites if site.get("index"))
    linked = sum(1 for site in featured if site.get("index"))
    print(f"Built {len(sites)} site pages, {len(counties)} counties, {indexed} indexed sites")
    print(f"Title and meta overrides: {len(title_meta)}")
    print(f"Featured matches: {len(featured)} ({linked} indexed, {len(featured) - linked} not indexed)")
    print(f"Visitor info: {len(visitor_info)}")
    print(f"Sitemap URLs: {len(urls)}")


if __name__ == "__main__":
    main()
