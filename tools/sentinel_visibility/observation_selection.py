"""Resolve exact observation URLs without selecting a replacement record."""


def resolve_request(snapshot, requested):
    """Return (selection, requested, unavailable) for a query parameter mapping.

    A request may identify a record by stable observation ID, or use the legacy
    exact date/grid pair while that pair remains in the current report. Partial,
    duplicate, mismatched, aged-out or unknown requests never choose another row.
    """
    fields = ("observation", "date", "grid")
    if not isinstance(requested, dict) or not any(field in requested for field in fields):
        return None, False, False

    values = {}
    malformed = False
    for field in fields:
        raw = requested.get(field)
        if field not in requested:
            values[field] = None
        elif isinstance(raw, list) and len(raw) == 1 and isinstance(raw[0], str) and raw[0]:
            values[field] = raw[0]
        else:
            values[field] = None
            malformed = True
    if malformed:
        return values, True, True

    available = []
    if snapshot:
        available = [
            {"observation": tile["observation_id"], "date": day["date"].isoformat(), "grid": tile["grid"]}
            for day in snapshot["acquisitions"] for tile in day["tiles"]
        ]
    observation, requested_date, grid = (values[field] for field in fields)
    if "observation" in requested:
        matches = [item for item in available if item["observation"] == observation]
        match = next((item for item in matches
                      if (requested_date is None or item["date"] == requested_date)
                      and (grid is None or item["grid"] == grid)), None)
        return (match, True, match is None)
    if "date" in requested and "grid" in requested:
        match = next((item for item in available
                      if item["date"] == requested_date and item["grid"] == grid), None)
        return match, True, match is None
    return values, True, True
