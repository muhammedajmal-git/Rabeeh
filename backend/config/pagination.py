"""Pagination helpers for list endpoints."""
import math


def parse_pagination(request, default_limit=20, max_limit=200):
    """Extract safe (page, limit, skip) tuple from query params."""
    try:
        page = max(1, int(request.query_params.get('page', 1)))
    except (TypeError, ValueError):
        page = 1
    try:
        limit = int(request.query_params.get('limit', default_limit))
    except (TypeError, ValueError):
        limit = default_limit
    limit = max(1, min(limit, max_limit))
    skip = (page - 1) * limit
    return page, limit, skip


def pagination_meta(total, page, limit):
    """Return pagination metadata dictionary."""
    total_pages = max(1, math.ceil(total / limit)) if limit else 1
    return {
        'total': total,
        'page': page,
        'limit': limit,
        'total_pages': total_pages,
        'has_next': page < total_pages,
        'has_prev': page > 1,
    }
