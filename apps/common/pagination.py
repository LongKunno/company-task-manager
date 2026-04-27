PAGE_SIZE_CHOICES = (10, 25, 50, 100)


def get_page_size(params, default_size, choices=PAGE_SIZE_CHOICES):
    try:
        requested_size = int(params.get("page_size", default_size))
    except (TypeError, ValueError):
        requested_size = default_size

    return requested_size if requested_size in choices else default_size


def query_params_without(params, *keys):
    excluded = set(keys)
    pairs = []
    for key, values in params.lists():
        if key in excluded:
            continue
        pairs.extend((key, value) for value in values)
    return pairs


class CountlessPage:
    def __init__(self, object_list, number, paginator, has_next):
        self.object_list = object_list
        self.number = number
        self.paginator = paginator
        self._has_next = has_next

    def __iter__(self):
        return iter(self.object_list)

    def __len__(self):
        return len(self.object_list)

    def has_next(self):
        return self._has_next

    def has_previous(self):
        return self.number > 1

    def has_other_pages(self):
        return self.has_previous() or self.has_next()

    def next_page_number(self):
        return self.number + 1

    def previous_page_number(self):
        return self.number - 1


class CountlessPaginator:
    unknown_total = True
    count = None
    num_pages = None

    def __init__(self, object_list, per_page):
        self.object_list = object_list
        self.per_page = per_page

    def page(self, number):
        try:
            number = int(number)
        except (TypeError, ValueError):
            number = 1
        if number < 1:
            number = 1

        bottom = (number - 1) * self.per_page
        top = bottom + self.per_page + 1
        rows = list(self.object_list[bottom:top])
        has_next = len(rows) > self.per_page
        return CountlessPage(rows[: self.per_page], number, self, has_next)
