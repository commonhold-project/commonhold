#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Write the files of level 0 from an existing website.

    python3 generate.py https://salon.example/ --out files

It takes over what the website says about its provider in schema.org terms. What
else it finds is only a suggestion: it goes into files/answers.json, where the
provider confirms, corrects and completes it. The second run uses the answers:

    python3 generate.py https://salon.example/ --out files --answers files/answers.json
"""

import argparse
import html
import json
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import check
from check import as_list, domain, filled, objects, plain, read_website

OFFERS = 50  # offers to take over or suggest
LINE = 160  # characters; a longer line is running text and not looked at
CATALOGUE = "/.well-known/ai-catalog.json"
DESCRIPTION = "/business.jsonld"
CONTEXT = "https://schema.org"

# Organization and everything below it in schema.org, read on 2026-12-30.
ORGANISATIONS = frozenset(
    """
    AccountingService AdultEntertainment Airline AmusementPark AnimalShelter ArchiveOrganization
    ArtGallery Attorney Audiology AutoBodyShop AutoDealer AutoPartsStore AutoRental AutoRepair
    AutoWash AutomatedTeller AutomotiveBusiness Bakery BankOrCreditUnion BarOrPub BeautySalon
    BedAndBreakfast BikeStore BookStore BowlingAlley Brewery CafeOrCoffeeShop Campground Casino
    ChildCare ClothingStore CollegeOrUniversity ComedyClub CommunityHealth ComputerStore
    Consortium ConvenienceStore Cooperative Corporation CovidTestingFacility DanceGroup DaySpa
    Dentist DepartmentStore Dermatology DiagnosticLab DietNutrition Distillery
    DryCleaningOrLaundry EducationalOrganization Electrician ElectronicsStore ElementarySchool
    Emergency EmergencyService EmploymentAgency EntertainmentBusiness ExerciseGym
    FastFoodRestaurant FinancialService FireStation Florist FoodEstablishment FundingAgency
    FundingScheme FurnitureStore GardenStore GasStation GeneralContractor Geriatric GolfCourse
    GovernmentOffice GovernmentOrganization GroceryStore Gynecologic HVACBusiness HairSalon
    HardwareStore HealthAndBeautyBusiness HealthClub HighSchool HobbyShop
    HomeAndConstructionBusiness HomeGoodsStore Hospital Hostel Hotel HousePainter IceCreamShop
    IndividualPhysician InsuranceAgency InternetCafe JewelryStore LegalService Library
    LibrarySystem LiquorStore LocalBusiness Locksmith LodgingBusiness MedicalBusiness
    MedicalClinic MedicalOrganization MensClothingStore MiddleSchool Midwifery MobilePhoneStore
    Motel MotorcycleDealer MotorcycleRepair MovieRentalStore MovieTheater MovingCompany
    MusicGroup MusicStore NGO NailSalon NewsMediaOrganization NightClub Notary Nursing Obstetric
    OfficeEquipmentStore Oncologic OnlineBusiness OnlineMarketplace OnlineStore Ophthalmology
    Optician Optometric Organization Otolaryngologic OutletStore PawnShop Pediatric
    PerformingGroup PetStore Pharmacy Physician PhysiciansOffice Physiotherapy PlasticSurgery
    Plumber Podiatric PoliceStation PoliticalParty PostOffice Preschool PrimaryCare
    ProfessionalService Project Psychiatric PublicHealth PublicSwimmingPool RadioStation
    RealEstateAgent RecyclingCenter ResearchOrganization ResearchProject Resort Restaurant
    RoofingContractor School SearchRescueOrganization SelfStorage ShoeStore ShoppingCenter
    SkiResort SportingGoodsStore SportsActivityLocation SportsClub SportsOrganization SportsTeam
    StadiumOrArena Store TattooParlor TelevisionStation TennisComplex TheaterGroup TireShop
    TouristInformationCenter ToyStore TravelAgency VacationRental VeterinaryCare WholesaleStore
    Winery WorkersUnion
    """.split()
)

BLOCKS = frozenset(
    "address article aside blockquote br div dl dt fieldset figcaption figure footer form h1 h2 h3 h4 h5 h6 "
    "header hr li main nav ol option p pre section table tbody tfoot thead title tr ul".split()
)
CELLS = frozenset(("td", "th", "dd"))  # stay on one line with what they belong to
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
# Endings of web addresses that stand for a country where a postal code has four or five digits.
COUNTRIES = frozenset("at be bg ch cy de dk ee es fi fr hr hu it lt lu lv no pl pt si".split())
CURRENCIES = {"€": "EUR", "£": "GBP"}  # $ stands for more than one currency
AMOUNT = re.compile(
    r"(?P<before>€|£|\b(?:EUR|CHF|USD|GBP)\b)\s*(?P<a>\d[\d.,']*)|(?P<b>\d[\d.,']*)(?:\s*[-–—])?\s*(?P<after>€|£|(?:EURO?|[Ee]uro|CHF|USD|GBP)\b)"
)
FROM = re.compile(r"\b(?:ab|von|from|starting|desde|dès|da|vanaf|à partir de)\W*$", re.I)


# --- Reading the website ----------------------------------------------------


class Page(check.Page):
    """A page with its lines, its title and its structured data."""

    def __init__(self, text, url):
        self.data, self.site_name, self.script, self.title = [], None, None, None
        super().__init__(text, url)
        lines = (" ".join(line.split()) for line in "".join(self.words).split("\n"))
        self.lines = [line for line in lines if 0 < len(line) <= LINE]

    def handle_starttag(self, tag, attrs):
        super().handle_starttag(tag, attrs)
        attrs = {name: value or "" for name, value in attrs}
        if tag in BLOCKS or tag in CELLS:
            self.words.append("\n" if tag in BLOCKS else " ")
        if tag == "title" and self.title is None:
            self.title = []
        if tag == "script" and attrs.get("type", "").strip().lower() == "application/ld+json":
            self.script = []
        if tag == "meta" and attrs.get("property") == "og:site_name":
            self.site_name = attrs.get("content")

    def handle_endtag(self, tag):
        super().handle_endtag(tag)
        if tag in BLOCKS:
            self.words.append("\n")
        if tag == "script" and self.script is not None:
            try:
                self.data.append(unescape(json.loads("".join(self.script), strict=False)))
            except (ValueError, RecursionError):
                pass
            self.script = None

    def handle_data(self, data):
        super().handle_data(data)
        if self.script is not None:
            self.script.append(data)
        if self.title is not None and self.lasttag == "title":
            self.title.append(data)


def unescape(value):
    """Some websites write &amp; in their structured data, where it does not belong."""
    if isinstance(value, dict):
        return {key: unescape(item) for key, item in value.items()}
    if isinstance(value, list):
        return [unescape(item) for item in value]
    return html.unescape(value) if isinstance(value, str) else value


# --- What the website says in schema.org terms -------------------------------


def types(node):
    return [str(kind).rsplit("/", 1)[-1].removeprefix("schema:") for kind in as_list(node.get("@type"))]


def top_nodes(pages):
    """The objects at the top of the structured data, and what a page is about."""
    for page in pages:
        for document in page.data:
            for top in objects(document):
                for node in objects(top["@graph"]) if "@graph" in top else [top]:
                    yield node
                    for key in ("about", "mainEntity", "publisher", "provider"):
                        yield from objects(node.get(key))


def provider_nodes(nodes, host):
    """The objects that describe the provider: an organisation of this website."""
    found = []
    for node in nodes:
        if not set(types(node)) & ORGANISATIONS:
            continue
        places = [domain(node[key]) for key in ("url", "@id") if domain(node.get(key))]
        if (not places or host in places) and filled(node.get("name")):
            found.append(node)
    # A page can also name a partner without an address on the web. The provider
    # is the one that the pages describe most fully, under one name.
    if not found:
        return []
    weights = Counter()
    for node in found:
        weights[plain(node["name"])] += len(node)
    name = weights.most_common(1)[0][0]
    return [node for node in found if plain(node["name"]) == name]


def from_structured_data(nodes, host):
    """The fields of the profile, as far as the website states them in schema.org terms."""
    nodes = list(nodes)
    own = provider_nodes(nodes, host)
    result = {}
    if not own:
        return result
    kinds = [kind for node in own for kind in types(node) if kind in ORGANISATIONS]
    special = [kind for kind in kinds if kind not in ("Organization", "LocalBusiness")]
    result["@type"] = (special or sorted(kinds))[0]
    result["name"] = own[0]["name"].strip()
    ids = [node["@id"] for node in own if domain(node.get("@id")) == host]
    if ids:
        result["@id"] = ids[0]
    for node in own:
        for address in objects(node.get("address")):
            country = address.get("addressCountry")
            country = objects(country)[0].get("name") if objects(country) else country
            wanted = {"addressLocality": address.get("addressLocality"), "addressCountry": country}
            if all(map(filled, wanted.values())):
                result.setdefault("address", {"@type": "PostalAddress", **wanted})
        points = [node, *objects(node.get("contactPoint"))]
        for key in ("email", "telephone"):
            for value in (value for point in points for value in as_list(point.get(key))):
                if filled(value):
                    result.setdefault(key, value.strip().removeprefix("mailto:"))
        hours = [*map(clean_hours, objects(node.get("openingHoursSpecification"))), *text_hours(node.get("openingHours"))]
        if hours and None not in hours:
            result.setdefault("openingHoursSpecification", hours)
        for key in ("areaServed", "vatID", "knowsLanguage"):
            if node.get(key):
                result.setdefault(key, node[key])
    offers = [offer for node in own for offer in clean_offers(node)]
    for node in nodes:
        if set(types(node)) & {"Service", "Product"}:
            offers += clean_offers({"makesOffer": [{**offer, "itemOffered": node} for offer in objects(node.get("offers"))] or {"itemOffered": node}})
    unique = {json.dumps(offer, sort_keys=True): offer for offer in offers}
    if unique:
        result["makesOffer"] = list(unique.values())[:OFFERS]
    return result


def clean_time(value):
    match = re.fullmatch(r"(\d{1,2}):(\d\d)(?::\d\d)?\s*([AaPp][Mm])?", str(value).strip())
    if not match:
        return None
    hour = int(match[1])
    if match[3]:
        hour = hour % 12 + (12 if match[3].lower() == "pm" else 0)
    time = f"{hour:02}:{match[2]}"
    return time if check.is_time(time) else None


def clean_hours(item):
    days = [str(day).rsplit("/", 1)[-1].removeprefix("schema:") for day in as_list(item.get("dayOfWeek"))]
    opens, closes = clean_time(item.get("opens")), clean_time(item.get("closes"))
    if not days or not set(days) <= {*DAYS, "PublicHolidays"} or not opens or not closes:
        return None
    period = {key: item[key] for key in ("validFrom", "validThrough") if filled(item.get(key))}
    return {"@type": "OpeningHoursSpecification", "dayOfWeek": days, "opens": opens, "closes": closes, **period}


def text_hours(value):
    """openingHours as schema.org defines it: "Mo-Fr 09:00-18:00"."""
    found = []
    for text in as_list(value):
        text = " ".join(str(text)[:LINE].split())
        match = re.fullmatch(r"([A-Za-z, -]+?) ?(\d{1,2}:\d\d) ?- ?(\d{1,2}:\d\d)", text)
        days = []
        for part in match[1].split(",") if match else []:
            ends = [[day for day in DAYS if len(end.strip()) > 1 and day.lower().startswith(end.strip().lower())] for end in part.split("-")]
            if len(ends) > 2 or not all(ends):
                return [None]
            first, last = DAYS.index(ends[0][0]), DAYS.index(ends[-1][0])
            days += DAYS[first : last + 1] if first <= last else DAYS[first:] + DAYS[: last + 1]
        found.append(clean_hours({"dayOfWeek": days, "opens": match[2], "closes": match[3]}) if match else None)
    return found


def clean_offers(node):
    """Offers in one form, from makesOffer and from an offer catalogue."""
    found = []

    def add(item, depth=0):
        if depth > 5:
            return
        kinds = types(item)
        if set(kinds) & {"OfferCatalog", "ItemList", "ListItem"}:
            for part in [*objects(item.get("itemListElement")), *objects(item.get("item"))]:
                add(part, depth + 1)
            return
        if "itemOffered" not in item and set(kinds) & {"Service", "Product"}:
            item = {"itemOffered": item}
        for thing in objects(item.get("itemOffered")):
            name = thing.get("name") or item.get("name")
            if not filled(name):
                continue
            kind = next((kind for kind in types(thing) if kind), "Service")
            offer = {"@type": "Offer", "itemOffered": {"@type": kind, "name": name.strip()}}
            for source in [item, *objects(item.get("priceSpecification"))]:
                price, currency = str(source.get("price", "")), source.get("priceCurrency") or item.get("priceCurrency")
                if re.fullmatch(r"[0-9]+(\.[0-9]+)?", price) and re.fullmatch(r"[A-Z]{3}", str(currency)):
                    offer |= {"price": price, "priceCurrency": currency}
                    break
            found.append(offer)

    for item in [*objects(node.get("makesOffer")), *objects(node.get("hasOfferCatalog"))]:
        add(item)
    return found


# --- What a person has to confirm --------------------------------------------


def suggestions(pages):
    """What the text of the pages seems to say. Every value can be wrong."""
    result = {"@type": ""}
    names = [page.site_name for page in pages if filled(page.site_name)]
    title = re.split(r" [|–—·-] ", " ".join("".join(pages[0].title or []).split()))[0]
    result["name"] = " ".join((names or [title])[0].split())
    towns, mails, phones, offers = Counter(), Counter(), Counter(), {}
    vague = Counter()
    for page in pages:
        for href, _ in page.links:
            scheme, _, value = href.partition(":")
            value = value.split("?")[0].strip()
            if scheme.lower() == "mailto" and "@" in value:
                mails[value.lower()] += 1
            if scheme.lower() == "tel" and check.digits(value):
                phones[value] += 1
        for line in page.lines:
            if not re.search(r"©|\(c\)|copyright", line, re.I):
                code = r"(?:^|[\s,])(?:[A-Z]{1,2}[- ])?\d{4,5} "
                town = re.search(code + r"([A-ZÀ-Þ][^\d,;:|()]{1,40})(?:$|[,;:|(])", line)
                word = re.search(code + r"([A-ZÀ-Þ][\w'’-]+)", line)
                towns.update([town[1].strip()] if town else [])
                vague.update([word[1]] if word else [])
        # One amount on a page is more often a voucher than a price.
        priced = [offer for offer in map(suggest_offer, join_amounts(page.lines)) if offer]
        for offer in priced if len(priced) > 1 else []:
            offers.setdefault(plain(offer["itemOffered"]["name"]), offer)
    top = domain(pages[0].url).rsplit(".", 1)[-1]
    country = top.upper() if top in COUNTRIES else ""
    best = lambda counter: counter.most_common(1)[0][0] if counter else ""
    result["address"] = {"@type": "PostalAddress", "addressLocality": best(towns or vague), "addressCountry": country}
    result["email"], result["telephone"] = best(mails), best(phones)
    empty = {"@type": "Offer", "itemOffered": {"@type": "Service", "name": ""}, "price": "", "priceCurrency": ""}
    result["makesOffer"] = list(offers.values())[:OFFERS] or [empty]
    return result


def join_amounts(lines):
    """Put an amount that stands alone on a line behind the line before it."""
    joined = []
    for line in lines:
        if joined and AMOUNT.search(line) and sum(letter.isalpha() for letter in AMOUNT.sub("", line)) < 5:
            if not AMOUNT.search(joined[-1]):
                line = joined.pop() + " " + line
        joined.append(line)
    return joined


def suggest_offer(line):
    """An offer from a line such as "Haircut, short hair: 32 €"."""
    amounts = list(AMOUNT.finditer(line))
    if len(amounts) != 1 or len(line) > 120:
        return None
    before, after = line[: amounts[0].start()], line[amounts[0].end() :]
    starting = FROM.search(before)
    name = (before[: starting.start()] if starting else before).strip(" .:·•|–—-(")
    if sum(letter.isalpha() for letter in name) < 3 or len(after) > 30:
        return None
    offer = {"@type": "Offer", "itemOffered": {"@type": "Service", "name": name}}
    value = (amounts[0]["a"] or amounts[0]["b"]).rstrip(".,'")
    if not re.search(r"[1-9]", value):
        return None
    # 1.250 and 1,250 are thousands; 12.50 and 12,50 are not.
    match = re.fullmatch(r"(\d{1,3}(?:[.,']\d{3})*|\d+)(?:[.,](\d{1,2}))?", value)
    if match and not starting:
        price = re.sub(r"\D", "", match[1]) + (f".{match[2]:0<2}" if match[2] else ".00")
        sign = amounts[0]["before"] or amounts[0]["after"]
        offer |= {"price": price, "priceCurrency": CURRENCIES.get(sign, sign[:3].upper())}
    return offer


# --- Writing the files --------------------------------------------------------


def without_blanks(value):
    """What was filled in, without empty values and objects that say nothing."""

    def says_something(item):
        return item not in ("", None, [], {}) and not (isinstance(item, dict) and set(item) == {"@type"})

    if isinstance(value, dict):
        kept = {key: without_blanks(item) for key, item in value.items()}
        return {key: item for key, item in kept.items() if says_something(item)}
    if isinstance(value, list):
        return list(filter(says_something, map(without_blanks, value)))
    return value.strip() if isinstance(value, str) else value


def describe(found, answers, website):
    """The description. An answer replaces what was found on the website."""
    home = f"https://{urlsplit(website).netloc}/"
    merged = {**found, **answers}
    first = {"@context": CONTEXT, "@type": merged.get("@type"), "@id": merged.get("@id") or home + "#business"}
    first |= {"name": merged.get("name"), "url": merged.get("url") or home}
    rest = {key: value for key, value in merged.items() if key not in first}
    return {key: value for key, value in {**first, **rest}.items() if value}


def example_queries(description):
    """Search phrases in the provider's own words, and so in its own language."""
    towns = [address.get("addressLocality") for address in objects(description.get("address"))]
    town = next(filter(filled, towns), "")
    names = [name for offer in objects(description.get("makesOffer")) for name in check.offer_names(offer)]
    return [f"{name} {town}".strip() for name in dict.fromkeys(filter(filled, [*names[:4], description.get("name")]))]


def list_entry(description, website, queries, updated, inline):
    host = domain(website)
    entry = {
        "identifier": f"urn:air:{host}:business",
        "displayName": description.get("name", ""),
        "type": "application/ld+json",
        **({"data": description} if inline else {"url": urljoin(website, DESCRIPTION)}),
        "updatedAt": updated,
        "representativeQueries": queries or example_queries(description),
    }
    return {"specVersion": "0.9", "host": {"displayName": entry["displayName"]}, "entries": [entry]}


class WithFiles:
    """The website as it will be once the files are on it."""

    def __init__(self, source, files):
        self.source, self.files = source, files

    def read(self, url):
        if url in self.files:
            return json.dumps(self.files[url]), url, []
        return self.source.read(url)


def load(path):
    try:
        value = json.loads(path.read_text("utf-8"))
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode("utf-8", "replace"))
    print(f"wrote {path}")


def generate(website, source, folder, answers=None, queries=(), inline=False, now=None):
    """Write the files, or the questions that are still open. True if complete."""
    now = now or datetime.now(timezone.utc)
    pages = read_website(source, website, Page)
    website = pages[0].url
    found = from_structured_data(top_nodes(pages), domain(website))
    description = describe(found, without_blanks(answers or {}), website)

    updated = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    catalogue = list_entry(description, website, list(queries), updated, inline)
    # updatedAt says when the entry changed, not when this program ran.
    before = load(folder / CATALOGUE.lstrip("/"))
    earlier = next(iter(objects(before.get("entries"))), {})
    same = {**earlier, "updatedAt": updated} == catalogue["entries"][0]
    same = same and (inline or load(folder / DESCRIPTION.lstrip("/")) == description)
    if same and filled(earlier.get("updatedAt")):
        catalogue["entries"][0]["updatedAt"] = earlier["updatedAt"]

    files = {urljoin(website, CATALOGUE): catalogue}
    if not inline:
        files[urljoin(website, DESCRIPTION)] = description
    # The website may lead to another catalogue already; check the new one.
    checked = check.Check(website, WithFiles(source, files), now)
    checked.domain = domain(website)
    findings = checked.check_entry(catalogue["entries"][0], urljoin(website, CATALOGUE), " ".join(page.text for page in pages))
    errors = [finding for finding in findings if finding[0] == "error"]

    print(f"read {len(pages)} pages; taken from their structured data: " + (", ".join(found) or "nothing"))
    for level, requirement, detail in findings:
        print(f"{level}: {requirement}. Not met: {(check.ERRORS | check.WARNINGS)[requirement]}" + (f" ({detail})" if detail else ""))
    hours = re.compile(r"\d[:.]\d\d\s*(?:Uhr|h|[ap]\.?m\.?)?\s*(?:[-–—]|bis|to)\s*\d", re.I)
    no_hours = not check.opening_hours(description) and any(hours.search(page.text) for page in pages)
    if no_hours:
        print("note: the website seems to state hours, and the description has none")

    if errors:
        path = folder / "answers.json"
        if path.exists():
            print(f"not complete; {path} exists and was left as it is")
        else:
            open_fields = {"@context": CONTEXT}
            for key, value in suggestions(pages).items():
                has_contact = key in ("email", "telephone") and check.contacts(description)
                if not has_contact and key not in description:
                    open_fields[key] = value
            if no_hours:
                times = {"dayOfWeek": [], "opens": "", "closes": ""}
                open_fields["openingHoursSpecification"] = [{"@type": "OpeningHoursSpecification", **times}]
            save(path, open_fields)
            print("Check every value in it, fill in the empty ones, delete what is wrong and run again with --answers.")
        return False
    for url, value in files.items():
        save(folder / urlsplit(url).path.lstrip("/"), value)
    print("Put the files on the website under the same paths and add this line to the head of the home page:")
    print(f'<link rel="ai-catalog" href="{CATALOGUE}">')
    try:
        others = [entry for entry in objects(check.parse(source.read(urljoin(website, CATALOGUE))[0]).get("entries"))]
        if any(entry.get("identifier") != catalogue["entries"][0]["identifier"] for entry in others):
            print("note: the website already has a catalogue with other entries; add the new entry to it, do not replace it")
    except (check.Unreadable, ValueError, AttributeError):
        pass
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("website", help="address of the website, starting with https://")
    parser.add_argument("--out", required=True, type=Path, help="folder for the files")
    parser.add_argument("--answers", type=Path, help="the completed answers.json")
    parser.add_argument("--query", action="append", default=[], help="a question that the entry answers; two to five times")
    parser.add_argument("--inline", action="store_true", help="put the description into the catalogue, for a single file")
    parser.add_argument("--dir", help="read the website's files from this folder")
    options = parser.parse_args()
    answers = None
    if options.answers:
        try:
            answers = check.parse(options.answers.read_text("utf-8"))
        except (OSError, ValueError) as error:
            parser.error(f"{options.answers}: {error}")
        if not isinstance(answers, dict):
            parser.error(f"{options.answers} is not a JSON object")
    source = check.Folder(options.dir, options.website) if options.dir else check.Web()
    try:
        return 0 if generate(options.website, source, options.out, answers, options.query, options.inline) else 1
    except check.Unreadable as error:
        print(f"stopped: {check.printable(error)}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(check.within_deadline(main))
