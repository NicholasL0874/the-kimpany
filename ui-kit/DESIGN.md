# Design notes

## The idea

Driving and parked are two different screens. Driving answers four questions in a fixed order: where, what is dangerous, what is happening, what can I press. Everything else waits until the car is parked.

## Driving screen, 1280 x 800

| Area | Height | Content | Text size |
| --- | --- | --- | --- |
| Green sign | 198 | Address left, unit number right, priority and call type below | 66, unit 108, call type 36 |
| Red bar | 96 | Most serious alert, plus one more or a count | 42 and 30 |
| Middle | 336 | Facts on the left, 530 wide map on the right | 38, or 30 for long AI text |
| Buttons | 170 | Play and Ask the same size, Details smaller | 54 and 38 |

All sizes are multiplied by `--u` in the CSS, so the screen scales to any size without reflowing.

**Colors:** sign green `#00613a`, alert red `#b80f24`, change yellow `#ffd200`, Ask blue `#1550c4`, black and white. Each color has one job. Never rely on color alone: alerts have an icon and updates have a label.

**Lettering:** Overpass, an open font based on US highway signs. To keep it offline, add the font file to the project and load it with `@font-face`. Without it, the page falls back to Helvetica or Arial.

**Daylight:** same layout, white background. The example follows the computer's light or dark setting.

## States

| State | What the screen does |
| --- | --- |
| AI still writing | Shows the dispatcher's note now, and swaps in the brief when ready |
| Dispatcher update | Yellow box with the dispatcher's own words, at once. Old audio stops. |
| New call | Yellow strip with an Open button. Never switches calls by itself. |
| Listening | Moving bars, "Listening", Ask becomes Done |
| Answer | Question small, answer large, source under it, Ask becomes Stop |
| After an answer | Returns to the live facts, so an answer can't hide an update |
| No alerts | Gray bar: "No alerts on file for this address" |
| Alerts not loaded | Gray bar: "Couldn't check alerts" |
| Connection lost | Keeps the real call on screen and shows the time of the last update. Never shows demo calls. |

## Wording rules

- "Caller has not seen a weapon" must never become "No weapons".
- Anything from history says so: "Past call" or "Prior report".
- Critical database alerts are always spoken, even if the AI leaves them out.
- If the records don't have the answer, say so. Never guess.

## Voice

- **Default voice:** Sarah (`EXAVITQu4vr4xnSDxMaL`), described by ElevenLabs as mature, reassuring and confident. Jennifer and Angelica are in the mock-up to compare.
- **Style:** a calm, friendly partner. Short sentences. No radio static, no jokes, no "Great question".
- **Order:** priority, call type, place, critical alerts, brief.
- **Numbers:** 412 is "four twelve", 204 is "two oh four".
- **Models:** `eleven_v4_turbo` to speak, `scribe_v2` to listen. In testing, speech took about 0.7 seconds to arrive and transcription about 0.3 to 0.6.
- **Noise:** the silence detector adapts to steady noise, but test it in a moving car. If it cuts people off, raise `1100` in `record()`.
- **Faster later:** ElevenLabs also offers live transcription. Use it only if the wait feels long, since it adds complexity.

## Map

- Mapbox GL JS 3.37.1, `standard-satellite` style, zoom 17.2, pitch 50, night or day lighting, shop and transit labels off.
- Show the building, streets, and later the car's position. Leave out guesses about people, vehicles or entrances.
- Pin the building, not the apartment.
- Real use needs `longitude` and `latitude` on `master_locations`.
- Keep the Mapbox logo and credits visible. Mapbox limits how long map images can be stored, so use a different source, such as Protomaps, if the map must work offline.

## Known problems in the current app worth fixing

1. **Address spelling can hide safety alerts.** "Sunset Vista Drive", "Dr." or "Apt 204" find nothing, while "Sunset Vista Dr" shows the knife alert. Normalize addresses, and warn when a near match exists.
2. **Earlier calls to the same unit don't show** when a new call opens there. Only records without a call ID carry over.
3. **The AI can leave out facts.** The app checks that quotes are real, not that the summary is complete.
4. **Losing the connection switches to demo calls** on the current screen. They could be mistaken for real ones.
5. **CORS allows every website.** Limit `allow_origins` to the local app. The voice routes already check this themselves.
6. **The space bar can't press a focused button,** because the page captures it.
