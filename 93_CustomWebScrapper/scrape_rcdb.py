import csv
import time
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://rcdb.com/"
LIST_URL = "https://rcdb.com/r.htm"
HEADERS = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"}


def scrape_page(session: requests.Session, page: int) -> list[dict[str, str]]:
    resp = session.get(
        LIST_URL,
        params={"ot": "2", "page": str(page)},
        headers=HEADERS,
        timeout=15,
    )
    resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "lxml")
    tables = soup.find_all("table")
    if len(tables) < 2:
        return []

    data_table = tables[1]
    rows = []
    for tr in data_table.find_all("tr")[1:]:
        cells = tr.find_all("td")
        if len(cells) < 7:
            continue

        coaster_cell = cells[1]
        link = coaster_cell.find("a")
        coaster_url = urljoin(BASE_URL, link["href"]) if link and link.get("href") else ""

        rows.append(
            {
                "Roller Coaster": coaster_cell.get_text(strip=True),
                "Amusement Park": cells[2].get_text(strip=True),
                "Type": cells[3].get_text(strip=True),
                "Design": cells[4].get_text(strip=True),
                "Status": cells[5].get_text(strip=True),
                "Opened": cells[6].get_text(strip=True),
                "URL": coaster_url,
            }
        )
    return rows


def main(num_pages: int = 5, output_path: str = "roller_coasters.csv") -> None:
    all_rows: list[dict[str, str]] = []
    with requests.Session() as session:
        for page in range(1, num_pages + 1):
            page_rows = scrape_page(session, page)
            all_rows.extend(page_rows)
            print(f"Page {page}: scraped {len(page_rows)} roller coasters")
            if page < num_pages:
                time.sleep(0.5)

    fieldnames = [
        "Roller Coaster",
        "Amusement Park",
        "Type",
        "Design",
        "Status",
        "Opened",
        "URL",
    ]
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(all_rows)

    print(f"Saved {len(all_rows)} rows to {output_path}")


if __name__ == "__main__":
    main()
