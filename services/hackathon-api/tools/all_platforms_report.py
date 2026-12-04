import requests
import json
import re
import html
import time
from datetime import datetime
from urllib.parse import urljoin
from html.parser import HTMLParser

# =========================================================
# HACKATHON SCRAPER - ALL PLATFORMS IN ONE PYTHON FILE
# Output: all_hackathons.txt
# =========================================================

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36",
    "Accept": "application/json, text/html, */*",
    "Referer": "https://www.google.com/"
}

TIMEOUT = 25
MAX_PAGES = 100
ALL_EVENTS = []
SOURCE_STATUS = {}


# =========================================================
# COMMON HELPERS
# =========================================================

def clean_text(value):
    if value is None:
        return "Not provided"

    if isinstance(value, (dict, list)):
        value = json.dumps(value, ensure_ascii=False)

    value = html.unescape(str(value))
    value = re.sub(r"<[^>]+>", " ", value)
    value = re.sub(r"\s+", " ", value)

    value = value.strip()
    if value.lower() in ("none", "null"):
        return "Not provided"

    return value or "Not provided"


def get_value(data, possible_keys):
    if isinstance(data, dict):
        for key in possible_keys:
            if key in data and data[key] not in (None, "", [], {}):
                return data[key]

        for value in data.values():
            result = get_value(value, possible_keys)
            if result not in (None, "", [], {}):
                return result

    elif isinstance(data, list):
        for item in data:
            result = get_value(item, possible_keys)
            if result not in (None, "", [], {}):
                return result

    return None


def make_event(source: str, title: object, organizer: object = "Not provided",
               location: object = "Not provided", mode: object = "Not provided",
               start_date: object = "Not provided", deadline: object = "Not provided",
               prize: object = "Not provided", team_size: object = "Not provided",
               eligibility: object = "Not provided", description: object = "Not provided",
               url: object = "Not provided", external_id: object = "Not provided",
               registration_start: object = "Not provided", event_end_date: object = "Not provided"):

    return {
        "source": source,
        "title": clean_text(title),
        "organizer": clean_text(organizer),
        "location": clean_text(location),
        "mode": clean_text(mode),
        "start_date": clean_text(start_date),
        "registration_start": clean_text(registration_start),
        "registration_deadline": clean_text(deadline),
        "event_end_date": clean_text(event_end_date),
        "prize": clean_text(prize),
        "team_size": clean_text(team_size),
        "eligibility": clean_text(eligibility),
        "description": clean_text(description),
        "event_url": clean_text(url),
        "external_id": clean_text(external_id)
    }


def add_event(event):
    title = event.get("title", "")

    if title in ("", "Not provided", "None"):
        return

    ALL_EVENTS.append(event)


def request_page(url, params=None):
    response = requests.get(
        url,
        headers=HEADERS,
        params=params,
        timeout=TIMEOUT
    )
    response.raise_for_status()
    return response


def find_event_list(data):
    """Find a list of event-like dictionaries inside nested API data."""

    if isinstance(data, list):
        if data and any(isinstance(x, dict) for x in data):
            return data

        for item in data:
            result = find_event_list(item)
            if result:
                return result

    elif isinstance(data, dict):
        preferred_keys = [
            "data", "results", "opportunities",
            "hackathons", "items", "content"
        ]

        for key in preferred_keys:
            if key in data:
                result = find_event_list(data[key])
                if result:
                    return result

        for value in data.values():
            result = find_event_list(value)
            if result:
                return result

    return []


def mark_status(source, count, message="Success"):
    SOURCE_STATUS[source] = {
        "count": count,
        "message": message
    }


# =========================================================
# 1. UNSTOP
# =========================================================

def scrape_unstop():

    source = "Unstop"
    print("\nFetching Unstop...")

    try:
        api_url = "https://unstop.com/api/public/opportunity/search-result"

        page = 1
        total_added = 0
        seen = set()

        while page <= MAX_PAGES:

            params = {
                "opportunity": "hackathons",
                "per_page": 20,
                "oppstatus": "open",
                "page": page
            }

            response = request_page(api_url, params=params)
            data = response.json()

            items = find_event_list(data)

            if not items:
                break

            page_added = 0

            for item in items:

                title = get_value(item, [
                    "title", "name", "opportunity_title"
                ])

                if not title:
                    continue

                event_id = get_value(item, ["id", "opportunity_id"])
                unique_key = str(event_id).lower() if event_id is not None else None

                if unique_key and unique_key in seen:
                    continue

                if unique_key:
                    seen.add(unique_key)

                organizer = get_value(item, [
                    "organisation_name", "organization_name",
                    "organizer_name", "organisation", "organization"
                ])

                location = get_value(item, [
                    "location", "locations", "venue", "city"
                ])

                mode = get_value(item, [
                    "mode", "event_mode", "participation_mode"
                ])

                start_date = get_value(item, [
                    "start_date", "event_start_date"
                ])

                registration_start = get_value(item, [
                    "registration_open_time", "registration_start",
                    "registration_start_time", "registration_open_date"
                ])

                deadline = get_value(item, [
                    "registration_end_date", "reg_end_date",
                    "registration_deadline", "deadline"
                ])

                event_end_date = get_value(item, ["event_end_date"])

                prize = get_value(item, [
                    "prizes", "prize_pool", "total_prize",
                    "prize_amount"
                ])

                team_size = get_value(item, [
                    "team_size", "teamSize", "max_team_size",
                    "min_team_size", "participation_limit"
                ])

                eligibility = get_value(item, [
                    "eligibility", "eligible_for",
                    "eligibility_criteria"
                ])

                description = get_value(item, [
                    "description", "about", "details"
                ])

                event_url = get_value(item, [
                    "public_url", "url", "seo_url",
                    "opportunity_url"
                ])

                if event_url and not str(event_url).startswith("http"):
                    event_url = urljoin("https://unstop.com/", str(event_url))

                event = make_event(
                    source,
                    title,
                    organizer,
                    location,
                    mode,
                    start_date,
                    deadline,
                    prize,
                    team_size,
                    eligibility,
                    description,
                    event_url,
                    external_id=event_id,
                    registration_start=registration_start,
                    event_end_date=event_end_date
                )

                add_event(event)
                page_added += 1
                total_added += 1

            print("Unstop page", page, ":", page_added, "events")

            if page_added == 0 or len(items) < 20:
                break

            page += 1
            time.sleep(1)

        mark_status(source, total_added)

    except Exception as error:
        mark_status(source, 0, "Failed: " + str(error))
        print("Unstop error:", error)


# =========================================================
# HTML LINK EXTRACTOR
# Used by platforms whose listing pages need HTML parsing.
# =========================================================

class LinkParser(HTMLParser):

    def __init__(self):
        super().__init__()
        self.links = []
        self.current_href = None
        self.current_text = ""

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            attrs = dict(attrs)
            self.current_href = attrs.get("href")
            self.current_text = ""

    def handle_data(self, data):
        if self.current_href:
            self.current_text += " " + data

    def handle_endtag(self, tag):
        if tag == "a" and self.current_href:
            self.links.append((
                self.current_text.strip(),
                self.current_href
            ))
            self.current_href = None
            self.current_text = ""


def scrape_html_listing(source, urls, allowed_domains=None):

    print("\nFetching", source, "...")
    total_added = 0
    seen = set()

    try:
        for page_url in urls:

            try:
                response = request_page(page_url)
                parser = LinkParser()
                parser.feed(response.text)

                for title, link in parser.links:

                    title = clean_text(title)

                    if len(title) < 5:
                        continue

                    full_url = urljoin(page_url, link)

                    if allowed_domains and not any(
                        domain in full_url for domain in allowed_domains
                    ):
                        continue

                    title_lower = title.lower()

                    # Avoid navigation links and unrelated page links.
                    if title_lower.startswith("skip to") or title_lower in {
                        "dashboard", "my dashboard", "your hackathons", "all open hackathons",
                        "for enterprise", "sales query", "initiatives", "my events",
                        "explore more...", "corporate hackathons", "community hackathons",
                        "hackathon guide", "upcoming hackathons", "prizes & freebies",
                        "blogs", "learn", "practice", "compete", "resume builder",
                        "ai interviews", "leaderboard", "support", "career",
                        "become academic partner", "brand guidelines", "cookie policy"
                    } or any(word in title_lower for word in [
                        "login", "sign up", "privacy", "terms",
                        "contact", "about us", "register now",
                        "view all", "learn more", "home"
                    ]):
                        continue

                    if full_url in seen:
                        continue

                    seen.add(full_url)

                    # Keep only links that look like event listings.
                    if not any(word in full_url.lower() for word in [
                        "hack", "event", "challenge", "explore"
                    ]):
                        continue

                    event = make_event(
                        source=source,
                        title=title,
                        url=full_url
                    )

                    add_event(event)
                    total_added += 1

            except Exception as page_error:
                print("Page error:", page_url, page_error)

            time.sleep(1)

        message = "Success" if total_added else "No event links detected; page structure may need updating"
        mark_status(source, total_added, message)

    except Exception as error:
        mark_status(source, total_added, "Failed: " + str(error))


# =========================================================
# 2. DEVPOST
# Public listing endpoint
# =========================================================

def scrape_devpost():

    source = "Devpost"
    print("\nFetching Devpost...")

    try:
        api_url = "https://devpost.com/api/hackathons"

        total_added = 0
        page = 1
        seen = set()

        while page <= MAX_PAGES:

            params = {
                "page": page,
                "per_page": 100
            }

            response = request_page(api_url, params=params)
            data = response.json()

            items = data.get("hackathons", [])

            if not items:
                break

            for item in items:

                title = item.get("title")

                if not title:
                    continue

                event_url = item.get("url", "")
                external_id = item.get("id")
                unique_key = str(external_id).lower() if external_id else (event_url.lower() if event_url else None)

                if unique_key and unique_key in seen:
                    continue

                if unique_key:
                    seen.add(unique_key)

                location_data = item.get("displayed_location", {})
                location = (
                    location_data.get("location")
                    if isinstance(location_data, dict)
                    else location_data
                )

                themes = item.get("themes", [])
                description = ", ".join(
                    theme.get("name", "")
                    for theme in themes
                    if isinstance(theme, dict)
                )

                event = make_event(
                    source=source,
                    title=title,
                    organizer=item.get("organization_name"),
                    location=location,
                    start_date=item.get("submission_period_dates"),
                    deadline=item.get("time_left_to_submission"),
                    prize=item.get("prize_amount"),
                    description=description,
                    url=event_url,
                    external_id=external_id
                )

                add_event(event)
                total_added += 1

            print("Devpost page", page, ":", len(items), "events")

            if len(items) < 100:
                break

            page += 1
            time.sleep(1)

        mark_status(source, total_added)

    except Exception as error:
        mark_status(source, 0, "Failed: " + str(error))
        print("Devpost error:", error)


# =========================================================
# 3. DEVFOLIO
# =========================================================

def scrape_devfolio():

    scrape_html_listing(
        "Devfolio",
        [
            "https://devfolio.co/explore"
        ],
        allowed_domains=["devfolio.co"]
    )


# =========================================================
# 4. HACK2SKILL
# =========================================================

def scrape_hack2skill():

    scrape_html_listing(
        "Hack2Skill",
        [
            "https://hack2skill.com/",
            "https://hack2skill.com/hackathons",
            "https://hack2skill.com/community-hackathons"
        ],
        allowed_domains=["hack2skill.com"]
    )


# =========================================================
# 5. MLH
# =========================================================

def scrape_mlh():

    current_year = datetime.now().year

    scrape_html_listing(
        "MLH",
        [
            "https://mlh.io/seasons/" + str(current_year) + "/events",
            "https://mlh.io/seasons/" + str(current_year + 1) + "/events"
        ],
        allowed_domains=["mlh.io"]
    )


# =========================================================
# 6. HACKEREARTH
# =========================================================

def scrape_hackerearth():

    scrape_html_listing(
        "HackerEarth",
        [
            "https://www.hackerearth.com/challenges/hackathon/"
        ],
        allowed_domains=["hackerearth.com"]
    )


# =========================================================
# REMOVE DUPLICATES
# =========================================================

def remove_duplicates():

    unique_events = []
    seen = set()

    for event in ALL_EVENTS:

        source = str(event.get("source", "")).strip().lower()
        url = event.get("event_url", "")
        external_id = event.get("external_id", "")
        identity = external_id if external_id not in ("", "Not provided") else url
        if not source or identity in ("", "Not provided"):
            unique_events.append(event)
            continue
        key = (source, str(identity).strip().lower())

        if key in seen:
            continue

        seen.add(key)
        unique_events.append(event)

    return unique_events


# =========================================================
# TEXT REPORT CREATION
# =========================================================

def create_text_report(events):

    filename = "all_hackathons.txt"

    with open(filename, "w", encoding="utf-8") as file:

        file.write("=" * 90 + "\n")
        file.write("                 COMPLETE HACKATHON COLLECTION REPORT\n")
        file.write("=" * 90 + "\n\n")

        file.write("Generated on : " + datetime.now().strftime(
            "%d-%m-%Y %I:%M:%S %p"
        ) + "\n")

        file.write("Total events  : " + str(len(events)) + "\n")
        file.write("Platforms     : " + str(len(SOURCE_STATUS)) + "\n\n")

        file.write("-" * 90 + "\n")
        file.write("                    PLATFORM FETCH SUMMARY\n")
        file.write("-" * 90 + "\n\n")

        for source, info in SOURCE_STATUS.items():

            file.write("Platform : " + source + "\n")
            file.write("Events   : " + str(info["count"]) + "\n")
            file.write("Status   : " + info["message"] + "\n")
            file.write("-" * 60 + "\n")

        file.write("\n\n")
        file.write("=" * 90 + "\n")
        file.write("                       HACKATHON DETAILS\n")
        file.write("=" * 90 + "\n\n")

        for index, event in enumerate(events, start=1):

            file.write("\n")
            file.write("#" * 90 + "\n")
            file.write("HACKATHON " + str(index) + "\n")
            file.write("#" * 90 + "\n\n")

            file.write("Platform              : " + event["source"] + "\n")
            file.write("Hackathon Name        : " + event["title"] + "\n")
            file.write("Organizer             : " + event["organizer"] + "\n")
            file.write("Location              : " + event["location"] + "\n")
            file.write("Mode                  : " + event["mode"] + "\n")
            file.write("Start Date            : " + event["start_date"] + "\n")
            file.write("Registration Deadline : " + event["registration_deadline"] + "\n")
            file.write("Prize                 : " + event["prize"] + "\n")
            file.write("Team Size             : " + event["team_size"] + "\n")
            file.write("Eligibility           : " + event["eligibility"] + "\n")

            file.write("\nDescription:\n")
            file.write(event["description"] + "\n")

            file.write("\nEvent URL:\n")
            file.write(event["event_url"] + "\n")

            file.write("\n")

        file.write("\n")
        file.write("=" * 90 + "\n")
        file.write("                       END OF REPORT\n")
        file.write("=" * 90 + "\n")

    print("\nText report created:", filename)


# =========================================================
# MAIN FUNCTION
# =========================================================

def scrape_all():

    ALL_EVENTS.clear()
    SOURCE_STATUS.clear()
    scrape_unstop()
    scrape_devfolio()
    scrape_devpost()
    scrape_hack2skill()
    scrape_mlh()
    scrape_hackerearth()
    return remove_duplicates()


def main():

    print("=" * 65)
    print("          MULTI-PLATFORM HACKATHON SCRAPER")
    print("=" * 65)

    # Each platform runs independently; failures are recorded per source.
    final_events = scrape_all()

    create_text_report(final_events)

    print("\n" + "=" * 65)
    print("                  SCRAPING COMPLETED")
    print("=" * 65)

    print("Total unique hackathons:", len(final_events))
    print("\nPlatform-wise results:")

    for source, info in SOURCE_STATUS.items():
        print(
            source,
            "=>",
            info["count"],
            "events |",
            info["message"]
        )

    print("\nOutput file: all_hackathons.txt")
    print("=" * 65)


# =========================================================
# PROGRAM START
# =========================================================

if __name__ == "__main__":
    main()
