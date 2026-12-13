# Demo mode for shareable screenshots

A per-device switch (a deep link such as `yourapp://demo?on=1`) that changes only what's displayed, so screenshots can
be shared: people get stand-in names (by the order of their person ids), saved places get generic names, every
position moves to another city by one offset (trips and encoded route polylines too, so shapes survive), and calendar
events get generic titles. Work it out from HA's own states so no real name or place is ever written into code. Keep
entity ids untouched: controls still act on the real house.

Rules, each from a real miss:

- **Demo mode must act on nothing.** Skip location sharing, push registration, battery/charging reports and geofence
  registration while it's on. Why: apps look helpers up by people's names (`input_text.<app>_phone_<first>`); with the
  names swapped, a wall tablet found no "phone that shares" helper for the stand-in name, decided it was the sharing
  phone, and blocked its screen asking for "Allow all the time" location.
- **Translate text that doesn't come from an entity with the names learned from HA's raw states.** The signed-in
  user's name comes from `auth/current_user`, not an entity, and stayed real until it was swapped with the cached
  name map; looking it up in the already-renamed entities found nothing.
- **Hunt for hard-coded places.** The weather header ("<Town> · Home") and an energy line naming the water utility by
  its city were typed into the apps and leaked the town until they were read from HA or made generic. Zoom into every
  header and subtitle of every screenshot before publishing.
- **Widgets and the watch fetch states themselves**: demo mode in the app doesn't reach them. Only capture their
  screens if they show nothing identifying.
- **Every map is a location, whatever its label says.** A trip thumbnail's caption read "321 17th St → Home" (geocoded
  from the moved coordinates) while the map under it drew the real route through the real neighborhood, because that
  trip log kept its route under a different attribute than the one demo mode moved. Find every sensor that carries
  coordinates or encoded routes (family trips, the car's trip log, charging stops, place history) and move them all;
  then look at every map in every screenshot at full size. Two such screenshots were pushed before this was caught.
- **Names hide outside people and places:** internet providers and the speed-test server's city (regional), network
  client names ("<Name>'s <Employer> MacBook Pro", "Mom's TV"), rooms named after family members, the gateway's
  address, the car's nickname, the app's own name. Demo mode has to cover each, or those screens stay out.
- **Audit screenshots with OCR, then by eye, before they are committed** (`scripts/scrub-check.sh` reads image text on
  macOS). Publishing first and auditing after meant rewriting history, and the host still keeps the removed commit
  reachable by its id until support purges it or the repository is recreated.
- **A simulator pop-up can sit on every shot.** Pairing a watch simulator left a "Sync Stalled" alert over five phone
  screenshots; look at the retakes, not just their OCR.
- **Baked-in labels stay real.** A 3D floor plan's room labels lived inside its bundled page, out of demo mode's
  reach; that screen was replaced with another rather than shared.
- Turn demo mode off on every device afterwards and confirm the real screen is back.
