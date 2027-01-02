"""Exact IDs of the superseded showcase fixtures, used during migration."""

CALL_SOURCES = {
    "DEMO-DOMESTIC": "HPD-26-051488",
    "DEMO-WELFARE": "HPD-26-084419",
    "DEMO-BURGLARY": "HPD-26-071530",
    "DEMO-APARTMENT": "HPD-26-095120",
    "DEMO-CIVIC": "DEMO-CIVIC-CAD",
}

PAST_SOURCES = (
    "HPD-26-101904", "HPD-26-110209", "HPD-26-031102", "HPD-26-020911",
    "HPD-25-118402", "HPD-26-006133", "HPD-26-017760", "HPD-26-022714",
    "HPD-26-041095", "HPD-26-058821", "HPD-26-073318", "HPD-26-088246",
) + tuple(
    f"HPD-{25 if index % 12 < 4 else 26}-9{index:02d}{index % 12 + (9 if index % 12 < 4 else -3):02d}7"
    for index in range(42)
)

ALERTS = (
    (1, "Prior report of a knife at this unit", "HPD-26-101904"),
    (2, "Shared exterior stairway", "HPD-26-101904"),
    (3, "Prior crisis intervention contact documented", "HPD-26-031102"),
    (4, "Rear glass damage at previous burglary", "HPD-26-020911"),
    (5, "Unit 108 has a separate entrance", None),
    (6, "Past report of a baseball bat used to break a window", "HPD-26-022714"),
)
