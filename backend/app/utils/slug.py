"""Slug generator utility."""
import re
from python_slugify import slugify as py_slugify


def generate_slug(text: str) -> str:
    """Generate a URL-safe slug from any text."""
    return py_slugify(text, max_length=100, word_boundary=True)
