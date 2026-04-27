from urllib.parse import urlencode


def apply_sorting(queryset, params, allowed_fields, default_sort):
    sort = params.get("sort") or default_sort.lstrip("-")
    direction = params.get("direction") or ("desc" if default_sort.startswith("-") else "asc")

    if sort not in allowed_fields:
        sort = default_sort.lstrip("-")
        direction = "desc" if default_sort.startswith("-") else "asc"

    prefix = "-" if direction == "desc" else ""
    return queryset.order_by(f"{prefix}{allowed_fields[sort]}", "-id"), sort, direction


def querystring_without(params, *keys):
    data = params.copy()
    for key in keys:
        data.pop(key, None)
    return data.urlencode()


def build_sort_urls(params, fields, current_sort, current_direction):
    urls = {}
    for field in fields:
        data = params.copy()
        data["sort"] = field
        data["direction"] = "desc" if current_sort == field and current_direction == "asc" else "asc"
        data.pop("page", None)
        urls[field] = f"?{urlencode(data, doseq=True)}"
    return urls
