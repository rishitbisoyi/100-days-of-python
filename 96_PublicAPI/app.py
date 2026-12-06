from flask import Flask, render_template, request
import requests

app = Flask(__name__)

API_BASE = "https://api.openbrewerydb.org/v1/breweries"
PER_PAGE = 12
BREWERY_TYPES = [
    "micro",
    "nano",
    "regional",
    "brewpub",
    "large",
    "planning",
    "bar",
    "contract",
    "proprietor",
]


def format_address(brewery: dict) -> str:
    """Format a brewery's address fields into a single readable string."""
    parts = [
        brewery.get("address_1") or brewery.get("street"),
        brewery.get("city"),
        brewery.get("state_province") or brewery.get("state"),
        brewery.get("postal_code"),
        brewery.get("country"),
    ]
    cleaned = [p for p in parts if p]
    return ", ".join(cleaned) if cleaned else "Address not listed"


def fetch_breweries(name: str, city: str, brewery_type: str, page: int) -> list[dict]:
    """Fetch breweries from Open Brewery DB using query parameters."""
    params = {"page": page, "per_page": PER_PAGE}
    if name:
        params["by_name"] = name
    if city:
        params["by_city"] = city
    if brewery_type:
        params["by_type"] = brewery_type

    resp = requests.get(API_BASE, params=params, timeout=10)
    resp.raise_for_status()
    return resp.json()


def fetch_random_breweries(size: int = 3) -> list[dict]:
    """Fetch random breweries from Open Brewery DB."""
    resp = requests.get(f"{API_BASE}/random", params={"size": size}, timeout=10)
    resp.raise_for_status()
    return resp.json()


@app.route("/")
def index():
    name = request.args.get("name", "").strip()
    city = request.args.get("city", "").strip()
    brewery_type = request.args.get("type", "").strip()
    is_random = request.args.get("random") == "1"

    try:
        page = max(1, int(request.args.get("page", 1)))
    except ValueError:
        page = 1

    breweries = []
    error = None

    try:
        if is_random:
            breweries = fetch_random_breweries(3)
        else:
            breweries = fetch_breweries(name, city, brewery_type, page)

        for b in breweries:
            b["formatted_address"] = format_address(b)
    except requests.RequestException as exc:
        error = f"Failed to fetch breweries: {exc}"

    return render_template(
        "index.html",
        breweries=breweries,
        brewery_types=BREWERY_TYPES,
        name=name,
        city=city,
        selected_type=brewery_type,
        page=page,
        per_page=PER_PAGE,
        is_random=is_random,
        error=error,
    )


if __name__ == "__main__":
    app.run(debug=True, port=5000)
