"""Fictional apartment building with 50 past records, 8 of them at Unit 214."""

NUMBER, STREET, UNIT = "7400", "Copper Basin Ave", "214"
OTHER_UNITS = ("101", "104", "108", "112", "203", "209", "221", "305", "312", "318")
CALL = ("DEMO-APARTMENT", "Family disturbance", 2, "2026-09-18T18:25:00Z",
        "417. RP ADV yelling from the unit again. RP has not seen anyone outside. UNK WPNS.")
ALERT = ("critical", "Past report of a baseball bat used to break a window", "HPD-26-022714")

UNIT_RECORDS = (
    ("HPD-25-118402", "CAD", "Past noise call", "2025-11-08T08:10:00Z",
     "416V. RP ADV loud music after midnight. Resident turned it down. WARN."),
    ("HPD-26-006133", "CAD", "Past family disturbance", "2026-01-18T04:35:00Z",
     "417. RP ADV two adults yelling. Both ADV it was verbal only. NEG INJ."),
    ("HPD-26-017760", "CAD", "Past welfare check", "2026-02-22T18:05:00Z",
     "404. RP requested a check on the resident. CONT made. Resident was fine."),
    ("HPD-26-022714", "RMS", "Past broken window report", "2026-03-15T03:20:00Z",
     "During a family disturbance, one resident broke the front window with a baseball bat. "
     "No injuries were reported. The bat was taken as evidence."),
    ("HPD-26-041095", "CAD", "Past noise call", "2026-05-01T06:45:00Z",
     "416V. RP ADV loud music and shouting. Quiet on arrival."),
    ("HPD-26-058821", "CAD", "Past civil matter", "2026-06-11T23:30:00Z",
     "447. RP ADV dispute over a parking space with a neighbor. INFO."),
    ("HPD-26-073318", "CAD", "Past family disturbance", "2026-07-20T05:15:00Z",
     "417. RP ADV yelling and crying. Both adults ADV they were arguing about money. NEG INJ."),
    ("HPD-26-088246", "CAD", "Past family disturbance", "2026-08-28T04:50:00Z",
     "417. RP ADV yelling and a door slamming. One adult left for the night. NEG INJ."),
)
OTHER_NOTES = (
    ("Past noise call", "416V. RP ADV loud TV. Quiet on arrival."),
    ("Past parking problem", "438P. RP ADV vehicle blocking a space. GOA."),
    ("Past citizen assist", "437C. RP locked out. MGR let RP in."),
    ("Past vehicle theft report", "414B. RP ADV items taken from an unlocked vehicle. RPT."),
    ("Past accidental 911 call", "404AV. RP ADV child dialed by mistake. INFO."),
    ("Past noise call", "416P. RP ADV party on the balcony. WARN."),
    ("Past vandalism report", "441. RP ADV paint on the stairwell wall. RPT."),
)


def other_records():
    for index in range(42):
        title, note = OTHER_NOTES[index % len(OTHER_NOTES)]
        month = index % 12
        year, month = (2025, month + 9) if month < 4 else (2026, month - 3)
        yield (OTHER_UNITS[index % len(OTHER_UNITS)], f"HPD-{year % 100}-9{index:02d}{month:02d}7", "CAD", title,
               f"{year}-{month:02d}-{1 + index % 27:02d}T{index % 24:02d}:{index * 7 % 60:02d}:00Z", note)
