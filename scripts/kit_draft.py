"""Create a private Kit draft from an explicitly selected RSS edition."""

import argparse
import asyncio
import json
import os
import xml.etree.ElementTree as ET
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from fastapi import Request as ASGIRequest

from app.api.feed import rss_feed
from app.config import settings

KIT_BROADCASTS_URL = "https://api.kit.com/v4/broadcasts"
RSS_CONTENT = "{http://purl.org/rss/1.0/modules/content/}encoded"


def read_edition(number: int) -> tuple[str, str]:
    response = asyncio.run(rss_feed(ASGIRequest({"type": "http", "headers": []})))
    feed = ET.fromstring(response.body)

    edition_url = f"{settings.site_url}/editions/{number}"
    matches = [
        item
        for item in feed.findall("./channel/item")
        if item.findtext("link") == edition_url
    ]
    if len(matches) != 1:
        raise ValueError(f"Expected exactly one RSS entry for edition #{number}.")

    item = matches[0]
    title = item.findtext("title", "").strip()
    content = item.findtext(RSS_CONTENT, "").strip()
    if not title or not content:
        raise ValueError(f"Edition #{number} is missing its title or full HTML.")
    return title, content


def kit_request(api_key, *, query=None, payload=None):
    url = KIT_BROADCASTS_URL
    if query:
        url = f"{url}?{urlencode(query)}"

    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request = Request(
        url,
        data=data,
        headers={"X-Kit-Api-Key": api_key, "Content-Type": "application/json"},
    )
    with urlopen(request, timeout=20) as response:
        return json.load(response)


def find_existing_broadcast(api_key: str, description: str) -> int | None:
    query = {"per_page": 100}
    while True:
        page = kit_request(api_key, query=query)
        for broadcast in page["broadcasts"]:
            if broadcast["description"] == description:
                return broadcast["id"]
        if not page["pagination"]["has_next_page"]:
            return None
        query["after"] = page["pagination"]["end_cursor"]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "edition", type=int, help="Published Core Dispatch edition number"
    )
    parser.add_argument(
        "--create-draft", action="store_true", help="Save a private draft in Kit"
    )
    args = parser.parse_args()
    if args.edition < 1:
        parser.error("edition must be a positive number")

    try:
        title, content = read_edition(args.edition)
        print(f"Found {title} in RSS ({len(content.encode('utf-8')):,} bytes of HTML).")
        if not args.create_draft:
            return

        api_key = os.environ.get("KIT_API_KEY")
        if not api_key:
            raise ValueError(
                "Set the KIT_API_KEY GitHub Actions secret to create a draft."
            )

        description = f"Core Dispatch edition #{args.edition}"
        existing_id = find_existing_broadcast(api_key, description)
        if existing_id is not None:
            print(
                f"Kit broadcast {existing_id} already exists for edition #{args.edition}."
            )
            return

        result = kit_request(
            api_key,
            payload={
                "subject": title,
                "content": content,
                "description": description,
                "public": False,
                "published_at": None,
                "send_at": None,
                "preview_text": "",
            },
        )
        broadcast = result["broadcast"]
        if (
            broadcast["status"] != "draft"
            or broadcast["public"] is not False
            or broadcast["send_at"] is not None
        ):
            raise ValueError(
                f"Check broadcast {broadcast['id']} in Kit before retrying."
            )
        print(f"Created private Kit draft {broadcast['id']}.")
    except HTTPError as exc:
        raise SystemExit(
            f"Request to {exc.url.split('?')[0]} failed (HTTP {exc.code})."
        ) from None
    except (URLError, TimeoutError, ET.ParseError, ValueError, KeyError) as exc:
        raise SystemExit(f"Could not prepare Kit draft: {exc}") from None


if __name__ == "__main__":
    main()
