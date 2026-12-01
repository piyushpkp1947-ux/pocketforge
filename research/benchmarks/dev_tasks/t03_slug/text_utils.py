import re


def slugify(text):
    """Convert text to a lowercase hyphen-separated URL slug."""
    text = text.lower().strip()
    return re.sub(r"\s+", "-", text)
