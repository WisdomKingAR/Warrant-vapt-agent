_ID_WIDTH = 4


def make_id(prefix: str, number: int) -> str:
    """Prefixed, zero padded identifier like F-0001 or E-0027.

    Numbering beyond four digits just widens, so it is never truncated.
    """
    return f"{prefix}-{number:0{_ID_WIDTH}d}"
