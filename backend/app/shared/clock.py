import datetime


def utc_now_string() -> str:
    """ISO 8601 UTC timestamp, second precision, with a Z suffix.

    Second precision is chosen deliberately: the audit chain hashes these
    strings, and short stable timestamps are easy to explain and rehash.
    Ordering inside a second is carried by the audit sequence, not the clock.
    """
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
