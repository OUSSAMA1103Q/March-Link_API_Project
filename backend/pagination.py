"""Shared list pagination for admin stock and intelligence endpoints."""

from validation import ValidationError


def parse_pagination(args, default_size=20, max_size=100):
    page_raw = args.get("page", 1)
    size_raw = args.get("per_page", default_size)
    try:
        page = int(page_raw)
        per_page = int(size_raw)
    except (TypeError, ValueError):
        raise ValidationError("page and per_page must be integers")
    if page < 1:
        raise ValidationError("page must be at least 1")
    if per_page < 1 or per_page > max_size:
        raise ValidationError(f"per_page must be between 1 and {max_size}")
    return page, per_page


def page_payload(items, total, page, per_page):
    return {
        "count": len(items),
        "total": total,
        "page": page,
        "per_page": per_page,
        "pages": (total + per_page - 1) // per_page if per_page else 0,
    }
