"""Original synthetic calls for the MDT showcase.

Dispatch codes follow the repository's Henderson code glossary. Prior incidents
have one indexed CAD or RMS record each. No real incident records are used.
"""
import argparse
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import NamedTuple


class Past(NamedTuple):
    title: str
    body: str
    kind: str = "RMS"


class Scenario(NamedTuple):
    key: str
    number: str
    street: str
    unit: str
    priority: int
    incident: str
    code: str
    note: str
    prior: tuple[Past, ...]
    # 1-based index into prior. Alerts refer to a specific, dated record.
    alerts: tuple[tuple[int, str, str], ...] = ()
    coordinates: tuple[float, float] | None = None

    @property
    def call_id(self):
        return "SHOW-" + self.key

    @property
    def address(self):
        return self.number, self.street, self.unit


SCENARIOS = (
    Scenario("DOOR", "1864", "Juniper Lantern Dr", "307", 1, "Reported attempt to enter an apartment", "406Z",
             "RP reports the front door handle moving and three knocks in quick succession. RP has not seen anyone.",
             (
                 Past("Prior door damage report",
                      "An officer observed a split door jamb after a prior attempted entry. No suspect was identified."),
                 Past("Prior gate noise complaint",
                      "Staff found a loose metal latch on the shared exterior gate. Staff logged a repair request."),
                 Past("Prior welfare call",
                      "The resident requested a welfare check and arranged to call a support person. "
                      "The resident told the officer they had been diagnosed with schizophrenia."),
             ),
             ((1, "hazard", "Prior attempted entry report documented a split door jamb"),)),
    Scenario("ARGUMENT", "5518", "Slate Finch Ave", "B204", 2, "Reported family disturbance", "417",
             "RP reports two adults yelling and a child crying inside the apartment. RP has not seen an injury.",
             (
                 Past("Prior verbal dispute",
                      "Both adults told officers their prior argument had been verbal. An adult left for the evening."),
                 Past("Prior stairwell obstruction",
                      "An officer documented storage boxes narrowing the shared stair landing."),
             ),
             ((2, "hazard", "Prior report of an obstructed stair landing"),)),
    Scenario("PLAZA", "240", "S Water St", "", 2, "Child separated from guardian at civic plaza", "418",
             "SEC reports a child is at the staffed information table after becoming separated from their guardian.",
             (
                 Past("Prior event reunification",
                      "Event staff reunited a separated child with a guardian at the staffed information table."),
                 Past("Prior event reporting point",
                      "The event supervisor documented a staffed information table near the plaza entrance."),
             ), coordinates=(-114.9825, 36.03)),
    Scenario("FALL", "2907", "Evening Cholla Ct", "112", 2, "Welfare check after missed routine contact", "404",
             "RP requests a welfare check after missed calls and an unanswered knock. RP has not heard anyone inside.",
             (
                 Past("Prior welfare contact",
                      "A resident answered a prior welfare check from inside and asked for their neighbor to be called."),
                 Past("Prior access report",
                      "Property staff logged a broken call button at the accessible entrance."),
             ),
             ((2, "hazard", "Prior report of a broken entrance call button"),)),
    Scenario("ALARM", "3472", "Pumice Thread Blvd", "D", 2, "Rear-door burglary alarm at a shop", "406A",
             "SEC reports a rear-door alarm at a closed shop. SEC has no camera view of the door.",
             (
                 Past("Prior door alarm inspection",
                      "Alarm staff documented an intermittent rear-door contact after a prior alarm."),
                 Past("Prior after-hours entry report",
                      "An officer found a damaged rear strike plate during a separate prior call."),
             ),
             ((2, "hazard", "Prior report documented rear-door damage"),)),
    Scenario("TRAIL", "2701", "Owl Quartz Trl", "", 2, "Overdue walker reported at a trailhead", "418",
             "RP reports a walker has not returned to the agreed meeting point. RP last saw the walker near the kiosk.",
             (
                 Past("Prior lost visitor assist",
                      "A visitor who missed their group was contacted at the trailhead kiosk."),
                 Past("Prior marker condition report",
                      "Park staff documented a missing sign at one junction in the park."),
             )),
    Scenario("CROSSING", "6015", "Sage Spindle Pkwy", "", 2, "Collision at a marked crossing", "401B",
             "RP reports a bicyclist fell after contact with a car at the marked crossing. RP reports a possible injury.",
             (
                 Past("Prior visibility complaint",
                      "An officer documented a bus shelter blocking a driver's view of part of the crossing."),
                 Past("Prior crossing incident",
                      "A prior report documented a low-speed collision at the crossing during the evening commute."),
             ),
             ((1, "hazard", "Prior report of reduced visibility at the crossing"),)),
    Scenario("PARKED", "923", "Moon Cinder Rd", "", 3, "Unattended vehicle struck in parking lot", "401A",
             "RP reports fresh damage to a parked car. RP says a witness saw another vehicle leave the lot.",
             (
                 Past("Prior parking collision report",
                      "A witness previously left contact information with a parking attendant after a collision."),
                 Past("Prior evidence availability",
                      "Lot staff reported that their camera covered the pay station and missed the far row."),
             )),
    Scenario("PACKAGE", "4621", "Aster Kiln Ln", "406", 3, "Reported package taken from hallway", "414A",
             "RP reports a package disappeared from outside the unit after a delivery notification.",
             (
                 Past("Prior delivery discrepancy",
                      "A courier confirmed a package had previously been left on the wrong floor."),
                 Past("Prior package theft report",
                      "A resident provided footage of a package being removed from the hallway."),
             )),
    Scenario("BICYCLE", "736", "Cobalt Quail Way", "", 3, "Reported bicycle theft from rack", "414A",
             "RP reports a bicycle is missing from the rack. RP found the bicycle lock on the ground.",
             (
                 Past("Prior rack damage report",
                      "An officer photographed an anchor bolt missing from a rack near the library annex."),
                 Past("Prior found bicycle report",
                      "Site staff turned in an unattended bicycle left near the rear courtyard."),
             )),
    Scenario("DISCONNECT", "6380", "Mica Weave St", "315", 2, "911 disconnect with unanswered callback", "404A",
             "DISP received a brief open line and a disconnect. The callback went to voicemail. The caller gave no details.",
             (
                 Past("Prior accidental 911 call",
                      "404AV. The resident returned the callback and stated an emergency shortcut had activated.", "CAD"),
                 Past("Prior welfare contact",
                      "Officers spoke with the resident during a separate caller-requested welfare check."),
             )),
    Scenario("DOG", "1182", "Bramble Lark Ct", "", 2, "Dog bite reported at a shared yard", "430",
             "RP reports a dog bit a visitor. RP says the dog is inside the fenced enclosure now.",
             (
                 Past("Prior dog at large report",
                      "Animal control documented an open side gate during a prior call."),
                 Past("Prior fencing record",
                      "A maintenance report listed a damaged latch on the yard enclosure."),
             ),
             ((1, "hazard", "Prior report of a dog loose through the side gate"),)),
    Scenario("WIRE", "3605", "Crest Saffron Dr", "", 1, "Reported downed line near sidewalk", "438",
             "RP reports a line hanging over the sidewalk after a delivery truck passed. RP cannot identify the line.",
             (
                 Past("Prior clearance complaint",
                      "Public works documented a low hanging service line across the driveway."),
                 Past("Prior sidewalk obstruction",
                      "A prior call documented a delivery vehicle obstructing the sidewalk near the driveway."),
             )),
    Scenario("SMOKE", "812", "Salt Ember Blvd", "A", 1, "Smoke reported at commercial laundry", "437FE",
             "RP reports smoke from the laundry's rear workroom. RP is outside and does not know if anyone remains inside.",
             (
                 Past("Prior access record",
                      "Fire personnel documented that the rear service gate was locked during a previous alarm."),
                 Past("Prior smoke investigation",
                      "Fire personnel recorded smoke from a laundry machine during a prior call."),
             ),
             ((1, "hazard", "Prior fire response documented a locked rear service gate"),)),
    Scenario("WATER", "4920", "Dune Fable Ave", "509", 2, "Water entering unit from ceiling", "437C",
             "RP reports water coming through the entry ceiling. RP reports the hallway lights have gone out.",
             (
                 Past("Prior maintenance assist",
                      "Maintenance documented water migrating from a laundry supply line above the unit."),
                 Past("Prior emergency lighting report",
                      "Property staff documented intermittent emergency lighting on the fifth floor."),
             ),
             ((2, "hazard", "Prior report of intermittent emergency lighting"),)),
    Scenario("TRESPASS", "6811", "Rill Garnet Rd", "B", 3, "Reported trespass at closed storefront", "447S",
             "SEC reports a person is sitting in the closed storefront entry and has declined to leave.",
             (
                 Past("Prior occupancy clarification",
                      "The property manager previously confirmed the entry recess was part of the leased storefront."),
                 Past("Prior person contact",
                      "A person contacted during a prior complaint left voluntarily after speaking with a manager."),
             )),
    Scenario("FRAUD", "2076", "Dove Flask Ln", "120", 3, "Reported payment impersonation fraud", "432",
             "RP reports sending a payment after receiving a text claiming to be property management.",
             (
                 Past("Prior payment report",
                      "A tenant reported a text claiming that rent payment instructions had changed."),
                 Past("Prior account verification",
                      "Property management confirmed its tenant portal was the approved payment channel in a prior report."),
             )),
    Scenario("PARKING", "368", "Flint Mallow Way", "", 3, "Vehicle reported blocking accessible loading area", "438P",
             "RP reports a parked van is blocking an accessible loading area. The driver is not visible.",
             (
                 Past("Prior loading complaint",
                      "Community staff documented that a loading zone was obstructed during a prior afternoon event."),
                 Past("Prior site signage",
                      "A prior officer report documented a faded boundary marking at the loading area."),
             )),
    Scenario("LOCK", "9054", "Sumac Bell Dr", "702", 3, "Disputed lock change at apartment", "447",
             "RP reports their key no longer works. RP says another resident disputes whether RP can enter.",
             (
                 Past("Prior key complaint",
                      "A property manager documented a replaced lock after a reported key loss."),
                 Past("Prior property standby",
                      "Officers documented an earlier property pickup by agreement between the parties."),
             )),
    Scenario("GLASS", "4329", "Lapis Fennel St", "", 3, "Reported vandalism to bus shelter", "441",
             "RP reports a broken shelter panel and glass scattered into the waiting area. No person was seen damaging it.",
             (
                 Past("Prior shelter repair",
                      "Transit maintenance recorded replacement of a broken side panel."),
                 Past("Prior site condition report",
                      "A prior incident report documented debris in the shelter's wheelchair boarding area."),
             )),
    Scenario("ENGINE", "7130", "Bittern Bloom Pkwy", "", 2, "Disabled vehicle partially blocking lane", "412C",
             "RP reports an SUV has stopped partly in the travel lane. RP says the vehicle's hazard lights are on.",
             (
                 Past("Prior vehicle breakdown",
                      "A tow operator removed a stalled car from the same stretch after a prior call."),
                 Past("Prior shoulder obstruction",
                      "Public works documented that roadwork barriers had temporarily reduced shoulder space."),
             )),
    Scenario("RECOVERY", "1581", "Opal Wren Ct", "", 3, "Reported found property at recreation desk", "431",
             "RP reports staff found a wallet in the lobby and secured it at the recreation desk.",
             (
                 Past("Prior found property report",
                      "A visitor reclaimed a bag after staff recorded it at the front desk."),
                 Past("Prior property intake discrepancy",
                      "A prior shift recorded an item under its room number rather than its intake number."),
             )),
    Scenario("SHOP", "4018", "Tansy Forge Ave", "E", 3, "Reported shop theft with delayed witness account", "414S",
             "SEC reports store staff noticed missing merchandise after reviewing an earlier transaction.",
             (
                 Past("Prior inventory discrepancy",
                      "Staff documented items counted as missing that had been transferred to another department."),
                 Past("Prior shop theft report",
                      "A manager provided a timestamp and transaction receipt in a separate theft report."),
             )),
    Scenario("VEHICLE", "7631", "Cedar Tern Rd", "", 2, "Suspicious vehicle reported at community lot", "425B",
             "RP reports an occupied vehicle has been parked across two spaces since closing. RP reports no approach or threats.",
             (
                 Past("Prior after-hours parking contact",
                      "Officers previously confirmed an overnight cleaning contractor was authorized to park in the lot."),
                 Past("Prior site hours report",
                      "The center supervisor recorded that gym and parking lot closing times differ on event nights."),
             )),
    Scenario("PLATFORM", "4226", "Indigo Mesquite Ave", "", 1, "Reported knife at transit platform", "413A",
             "RP reports seeing an adult holding a knife near the shelter bench. RP has not seen an injury.",
             (
                 Past("Prior shelter disturbance",
                      "A witness described a prior argument at the shelter. An officer documented that the people had separated."),
                 Past("Prior accessibility complaint",
                      "Transit staff documented that a broken bench temporarily narrowed the waiting area."),
             )),
)


# Other units contribute the remaining history exactly once per call. Similar
# unit labels and similar incident types make street-only matching fail visibly.
JUNIPER_OTHER = (
    ("103", "416V", "A neighbor reported a subwoofer after midnight. Music was lowered after contact."),
    ("105", "438P", "A pickup was reported in a reserved spot. Management contacted the driver."),
    ("106", "414B", "A tenant reported a gym bag missing from an unlocked car."),
    ("107", "406Z", "A resident reported pry marks around their own patio latch. An officer photographed the damage."),
    ("108", "404AV", "An emergency shortcut activated while a resident was cleaning a phone. Callback completed."),
    ("109", "437C", "A delivery driver brought medication to the wrong apartment. The package was handed to staff."),
    ("110", "441", "Staff reported a cracked stairwell light cover beside this unit."),
    ("203", "404", "A sibling requested contact after an unanswered call. The resident answered the door."),
    ("205", "430A", "A tenant reported a loose dog near their patio. An owner collected the dog."),
    ("206", "447", "Former roommates disagreed about the return of a storage bin."),
    ("207", "415D", "A caller reported being shoved by a partner. An officer documented a statement at this unit."),
    ("208", "414A", "A tenant reported a missing grocery delivery. The order was located at another door."),
    ("209", "425A", "Staff reported a visitor waiting at the wrong apartment entrance."),
    ("210", "416P", "A neighbor reported a birthday gathering spilling into their landing."),
    ("303", "406A", "The tenant's alarm company reported a window zone activation. No forced entry found."),
    ("305", "437C", "The resident's mobility device stopped near the threshold. A family member arrived to assist."),
    ("306", "414A", "A resident reported a missing doormat. A neighbor returned it the next day."),
    ("308", "406", "The resident returned to find a pried patio door and reported electronics missing."),
    ("309", "416V", "A tenant reported bass from a portable speaker on a balcony."),
    ("310", "425", "A resident reported repeated taps on a window. Staff removed a branch touching the glass."),
    ("401", "437FE", "Residents reported an outlet smoking near a shared landing. Fire personnel inspected it."),
    ("402", "438P", "A loading van was using an assigned space. Staff arranged for it to move."),
    ("403", "404A", "Dispatch logged a disconnected 911 call. The resident answered the callback."),
    ("404", "431", "Staff took custody of a set of keys found outside this unit."),
    ("405", "417", "A neighbor reported raised voices. Both adults described a dispute about a lease."),
    ("406", "432", "The resident reported a text demanding a deposit for a repair appointment."),
    ("407", "406Z", "The resident reported a stranger testing their front door handle. No entry was reported."),
    ("408", "441", "The resident reported marker writing on their front door."),
    ("409", "447T", "A tenant reported receiving a threatening message from a former roommate."),
    ("410", "437C", "Property staff requested assistance locating the occupant during a water shutoff."),
    ("503", "414B", "A resident reported a backpack stolen from a vehicle in their assigned stall."),
    ("505", "416B", "Two tenants disagreed about moving boxes left near the elevator."),
    ("506", "430", "A visitor reported a bite while a dog was being brought inside this unit."),
    ("507", "413A", "A caller reported a visitor holding a knife in this unit's doorway."),
    ("508", "447S", "Staff contacted a nonresident sleeping beside this apartment's exterior stair."),
    ("509", "425B", "A tenant reported a van repeatedly idling outside their assigned parking bay."),
    ("510", "437", "An officer recorded a scheduled property exchange at this unit."),
)

SLATE_OTHER = (
    ("A101", "416V", "A tenant reported a loud television against the shared wall. The neighbor lowered it."),
    ("A102", "438P", "A resident reported a blocked loading stall during a move."),
    ("A103", "425", "Residents reported an unfamiliar person in the mailroom. Staff identified a contractor."),
    ("A104", "414A", "A resident reported a parcel missing from the locker after a delivery scan."),
    ("A105", "404", "A friend requested a check after a missed appointment. The resident made contact."),
    ("A106", "437C", "A tenant requested help locating a dropped key near the entrance drain."),
    ("A107", "441", "Staff reported paint damage to a storage door assigned to this unit."),
    ("A108", "430A", "Neighbors reported an unattended cat in a stairwell. Staff contacted the owner."),
    ("A201", "432", "A resident reported a fake parking fee notice asking for immediate payment."),
    ("A202", "416P", "A tenant reported guests blocking the corridor outside a neighboring party."),
    ("A203", "404AV", "A child activated a phone emergency feature. Dispatch spoke with the parent."),
    ("A204", "415D", "An adult reported a partner struck their arm during an argument at A204."),
    ("A205", "447", "Two tenants asked about retrieving property from a shared storage closet."),
    ("A206", "411Z", "An occupant reported finding damage to the ignition of their parked vehicle."),
    ("A207", "431", "Staff recorded a wallet found beneath the visitor bench beside this unit."),
    ("A208", "437FE", "A resident reported a strong burning smell. Fire personnel checked a breaker panel."),
    ("B101", "417", "A resident asked for help after a verbal dispute about move-out timing."),
    ("B102", "414B", "A tenant reported a small tool bag missing from a work vehicle."),
    ("B103", "406A", "An alarm company reported a motion alarm while a resident was away."),
    ("B104", "438P", "A temporary parking placard was reported missing from the visitor windshield."),
    ("B105", "447S", "Staff reported a former contractor remaining after being asked to leave."),
    ("B106", "416B", "Two residents reported shouting over shared laundry use. The room was empty on arrival."),
    ("B107", "430", "A visitor reported a bite at this unit when reaching for a dropped item."),
    ("B108", "404A", "Dispatch heard indistinct voices before a disconnect. A callback reached the caller."),
    ("B201", "425B", "A resident reported a vehicle parked behind their assigned garage after hours."),
    ("B202", "437C", "A tenant asked staff to contact family after losing access to their phone."),
    ("B203", "415C", "An injured adult reported being struck with a tool during an argument in B203."),
    ("B205", "417", "A caller reported a family argument was audible from the neighboring landing."),
    ("B206", "447T", "A resident reported receiving messages threatening to damage their bicycle."),
    ("B207", "406Z", "A tenant reported damage to the outer lock on their storage cage."),
    ("B208", "441", "A resident reported a cracked window beside their parking bay."),
    ("B301", "431", "A child found a vehicle key near the upper elevator. Staff logged it."),
    ("B302", "414A", "Staff reported money missing from an unattended event collection tin."),
    ("B303", "416V", "A tenant reported repeated furniture dragging shortly before midnight."),
    ("B304", "437", "A scheduled pickup of a desk took place at the request of both former roommates."),
    ("B305", "404", "A caller requested a check after hearing someone call out behind a door."),
    ("B306", "406", "A resident reported a break-in to their locked storage closet."),
    ("B308", "437C", "A tenant requested a callback when the elevator stalled between floors. Building staff met the service crew."),
)

NEIGHBORS = {"DOOR": JUNIPER_OTHER, "ARGUMENT": SLATE_OTHER}
SHOWCASE_START = datetime(2026, 12, 19, 2, tzinfo=timezone.utc)


def stamp(when):
    return when.strftime("%Y-%m-%dT%H:%M:%SZ")


def current_source(scenario, index):
    return {
        "record_id": scenario.call_id + "-CAD",
        "record_type": "CAD",
        "title": "Initial dispatch",
        "timestamp": stamp(SHOWCASE_START - timedelta(minutes=11 * index)),
        "body_text": f"{scenario.code}. {scenario.note}",
        "current": True,
        "revision": 1,
    }


def past_sources(scenario, index):
    """Yield an exact address, historical call ID, and one source per past call."""
    priors = [(scenario.unit, past) for past in scenario.prior]
    priors.extend(
        (unit, Past("Past " + OTHER_TITLES[code].lower(), f"{code}. {body}", "CAD"))
        for unit, code, body in NEIGHBORS.get(scenario.key, ())
    )
    for sequence, (unit, past) in enumerate(priors, 1):
        call_id = f"{scenario.call_id}-P{sequence:02d}"
        when = SHOWCASE_START - timedelta(days=9 + sequence * 7 + index, hours=(sequence * 5 + index) % 24)
        yield (scenario.number, scenario.street, unit), call_id, {
            "record_id": call_id + "-REC",
            "record_type": past.kind,
            "title": past.title,
            "timestamp": stamp(when),
            "body_text": past.body,
            "current": False,
            "revision": 1,
        }


def alert_rows(scenario, prior):
    return [
        {"severity": severity, "label": label, "source_id": prior[index - 1]["record_id"],
         "source_time": prior[index - 1]["timestamp"]}
        for index, severity, label in scenario.alerts
    ]


def plain_dispatch(note):
    return re.sub(r"^(RP|SEC|DISP)\b", lambda match: {
        "RP": "Caller", "SEC": "Security", "DISP": "Dispatch",
    }[match[1]], note)


def scripts():
    """Generate offline previews from the same authored evidence used at runtime."""
    for index, scenario in enumerate(SCENARIOS):
        current = current_source(scenario, index)
        all_past = list(past_sources(scenario, index))
        prior = [source for address, _, source in all_past if address == scenario.address]
        lead = plain_dispatch(scenario.note)
        quote = prior[0]["body_text"]
        if prior[0]["record_type"] == "CAD":
            quote = re.sub(r"^\d+[A-Z]*\.\s*", "", quote)
        history_line = "Prior record: " + quote.split(". ", 1)[0].rstrip(".") + "."
        bullets = [
            {"text": lead, "citation": current["record_id"], "quote": scenario.note},
            {"text": history_line, "citation": prior[0]["record_id"], "quote": quote},
        ]
        longitude, latitude = scenario.coordinates or (None, None)
        weapons = "None named in this call"
        if "has not seen a weapon" in scenario.note:
            weapons = "Caller has not seen a weapon"
        elif scenario.code == "413A":
            weapons = "Mentioned in this call"
        yield {
            "call_id": scenario.call_id, "street_number": scenario.number, "street_name": scenario.street,
            "unit_number": scenario.unit, "priority": scenario.priority, "incident": scenario.incident,
            "longitude": longitude, "latitude": latitude, "revision": 1,
            "spoken_brief": f"{lead} {history_line}" if len((lead + " " + history_line).split()) <= 45 else lead,
            "sources": [current, *prior], "bullets": bullets, "alerts": alert_rows(scenario, prior),
            "history": {"unit": len(prior), "building": len(all_past)},
            "weapons_now": {"label": weapons},
        }


OTHER_TITLES = {
    "416V": "Volume disturbance", "438P": "Parking complaint", "414B": "Theft from vehicle",
    "406Z": "Attempted burglary", "404AV": "Accidental 911 call", "437C": "Citizen assist",
    "441": "Vandalism", "404": "Unknown problem", "430A": "Animal complaint", "447": "Civil matter",
    "415D": "Domestic battery", "414A": "Theft report", "425A": "Suspicious person",
    "416P": "Party complaint", "406A": "Burglary alarm", "406": "Burglary", "425": "Suspicious circumstance",
    "437FE": "Fire department assist", "404A": "911 disconnect", "431": "Found property",
    "417": "Family disturbance", "432": "Fraud", "447T": "Threat report",
    "416B": "Disturbance", "430": "Animal bite", "413A": "Reported knife",
    "447S": "Trespass", "425B": "Suspicious vehicle", "437": "Keep the peace",
    "411Z": "Attempted vehicle theft", "415C": "Reported battery with an object",
}


def embedded_html(html):
    """Keep the standalone file usable without a server or external asset."""
    start, end = "// BEGIN GENERATED SCENARIOS", "// END GENERATED SCENARIOS"
    before, marker, rest = html.partition(start)
    _, closing, after = rest.partition(end)
    if not marker or not closing:
        raise ValueError("Missing generated scenario markers in the HTML")
    data = json.dumps(list(scripts()), ensure_ascii=False, indent=2).replace("<", r"\u003c")
    return f"{before}{start}\nconst demo = {data};\n{end}{after}"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Refresh standalone showcase fixtures in the MDT HTML.")
    parser.add_argument("--check", action="store_true", help="Check that the HTML contains the current scenario fixtures.")
    args = parser.parse_args()
    target = Path(__file__).with_name("mdt_pre_arrival_brief.html")
    html = target.read_text(encoding="utf-8")
    updated = embedded_html(html)
    if args.check:
        if updated != html:
            parser.exit(1, "Standalone scenario fixtures are stale.\n")
    elif updated != html:
        target.write_text(updated, encoding="utf-8")
