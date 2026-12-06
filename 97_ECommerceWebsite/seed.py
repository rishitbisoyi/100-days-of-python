from models import Product, db

INITIAL_PRODUCTS = [
    {
        "slug": "life-in-weeks-poster",
        "name": "Your Life in Weeks Poster",
        "subtitle": "24\" × 36\" archival matte print",
        "description": (
            "Every single week of a 90-year human life laid out on one crisp grid. "
            "Frame it, hang it above your desk, and use it as a gentle, slightly "
            "terrifying reminder to make this week count."
        ),
        "price_cents": 2800,
        "category": "Posters",
        "badge": "Bestseller",
        "color_hex": "#2563eb",
        "stock": 40,
    },
    {
        "slug": "instant-gratification-monkey-tee",
        "name": "Instant Gratification Monkey Tee",
        "subtitle": "100% combed ring-spun cotton",
        "description": (
            "For anyone whose Rational Decision-Maker is constantly losing custody "
            "of the wheel to a monkey who only wants to watch one more video. "
            "Ultra-soft unisex fit."
        ),
        "price_cents": 3200,
        "category": "Apparel",
        "badge": "Fan Favorite",
        "color_hex": "#f59e0b",
        "stock": 35,
    },
    {
        "slug": "panic-monster-mug",
        "name": "The Panic Monster Ceramic Mug",
        "subtitle": "12 oz speckled stoneware",
        "description": (
            "He sleeps most of the year, but when a deadline gets too close, "
            "he wakes up and scares the Monkey away. Fuel your last-minute sprint "
            "with 12 ounces of hot coffee."
        ),
        "price_cents": 1900,
        "category": "Mugs",
        "badge": None,
        "color_hex": "#ef4444",
        "stock": 60,
    },
    {
        "slug": "fermi-paradox-hoodie",
        "name": "Where Is Everybody? Hoodie",
        "subtitle": "Heavyweight fleece pullover",
        "description": (
            "A minimalist deep-space navy hoodie pondering the Fermi Paradox. "
            "Warm enough for late-night stargazing and existential dread."
        ),
        "price_cents": 5800,
        "category": "Apparel",
        "badge": "New",
        "color_hex": "#1e293b",
        "stock": 25,
    },
    {
        "slug": "what-if-field-notebook",
        "name": "Big Questions Field Notebook",
        "subtitle": "Dot-grid, 160 pages, lay-flat binding",
        "description": (
            "Designed for rabbit holes, napkin math, and 2 a.m. epiphanies. "
            "Thick 120gsm paper that handles fountain pens without bleeding."
        ),
        "price_cents": 1600,
        "category": "Stationery",
        "badge": None,
        "color_hex": "#10b981",
        "stock": 80,
    },
    {
        "slug": "cosmic-perspective-sticker-pack",
        "name": "Cosmic Perspective Sticker Pack",
        "subtitle": "Set of 6 weatherproof vinyl stickers",
        "description": (
            "Stick them on your laptop, water bottle, or telescope. Includes "
            "tiny Earth, the Monkey, the Panic Monster, and three deep-time icons."
        ),
        "price_cents": 1200,
        "category": "Stickers",
        "badge": "Bundle",
        "color_hex": "#8b5cf6",
        "stock": 120,
    },
]


def seed_products() -> None:
    if Product.query.count() > 0:
        return
    for item in INITIAL_PRODUCTS:
        db.session.add(Product(**item))
    db.session.commit()
