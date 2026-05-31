"""Default categorization rules based on common merchant keywords."""

DEFAULT_RULES = {
    # Food & Dining
    "mcdonald": "food",
    "burger king": "food",
    "subway": "food",
    "starbucks": "food",
    "dunkin": "food",
    "pizza": "food",
    "restaurant": "food",
    "doordash": "food",
    "uber eats": "food",
    "grubhub": "food",
    "chipotle": "food",
    "wendy": "food",
    "taco bell": "food",
    "kfc": "food",
    "panera": "food",

    # Groceries
    "walmart": "groceries",
    "target": "groceries",
    "costco": "groceries",
    "kroger": "groceries",
    "safeway": "groceries",
    "whole foods": "groceries",
    "trader joe": "groceries",
    "aldi": "groceries",
    "grocery": "groceries",
    "supermarket": "groceries",

    # Transport
    "uber": "transport",
    "lyft": "transport",
    "gas station": "transport",
    "shell": "transport",
    "chevron": "transport",
    "exxon": "transport",
    "parking": "transport",
    "toll": "transport",

    # Entertainment
    "netflix": "entertainment",
    "spotify": "entertainment",
    "hulu": "entertainment",
    "disney+": "entertainment",
    "youtube": "entertainment",
    "steam": "entertainment",
    "playstation": "entertainment",
    "xbox": "entertainment",
    "cinema": "entertainment",
    "movie": "entertainment",
    "twitch": "entertainment",

    # Shopping
    "amazon": "shopping",
    "ebay": "shopping",
    "etsy": "shopping",
    "best buy": "shopping",
    "apple.com": "shopping",

    # Bills & Utilities
    "electric": "bills",
    "water bill": "bills",
    "internet": "bills",
    "comcast": "bills",
    "verizon": "bills",
    "at&t": "bills",
    "t-mobile": "bills",
    "insurance": "bills",
    "rent": "bills",
    "mortgage": "bills",

    # Health
    "pharmacy": "health",
    "cvs": "health",
    "walgreens": "health",
    "doctor": "health",
    "hospital": "health",
    "dental": "health",
    "gym": "health",
    "fitness": "health",

    # Subscriptions
    "adobe": "subscriptions",
    "microsoft": "subscriptions",
    "github": "subscriptions",
    "dropbox": "subscriptions",
    "icloud": "subscriptions",
    "google storage": "subscriptions",
}


def categorize(description, custom_rules=None):
    """Categorize a transaction description using rules."""
    desc_lower = description.lower()

    # Check custom rules first
    if custom_rules:
        for pattern, category in custom_rules:
            if pattern in desc_lower:
                return category

    # Check default rules
    for pattern, category in DEFAULT_RULES.items():
        if pattern in desc_lower:
            return category

    return "uncategorized"
