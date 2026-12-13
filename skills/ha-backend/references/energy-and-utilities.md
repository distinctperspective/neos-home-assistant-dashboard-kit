# Energy and utilities

One script (`energy.py`) reads the recorder and long-term statistics read-only and publishes `sensor.energy`
(current totals per source) and `sensor.energy_history` (bars per range). The apps draw; HA does the math,
including dates.

## Periods on request

The apps name a period and HA works out the dates: `shell_command.energy_period` runs
`energy.py --period day|week|month|year|m6|bill --offset 0|-1|-2... --group hour|day|week|month|bill`, called with
`response_variable`. Its stdout is JSON: the period's start and end, its bars, totals per source, and when each
meter's readings begin. Why: week starts, billing cycles and time zones are facts
about the house; computed in each app they drift. Changing a `shell_command` needs a restart.

**Never add a sub-meter to the bill it's already in.** EV charging is part of the electric bill: total = power +
water, with the car shown as part of power (take it out of the house's kWh, never add it on top). Why: the car's
charging is already inside the electric bill, as the owner pointed out.

**One unit per utility, dollars underneath.** Show kWh, gallons (or kgal) each in its own unit with its cost below,
and give electric and water their own screens under one Energy screen with a shared period picker. Why: money on
one side and kWh on the other, with power mixed with water, "made no sense" to the owner.

## History from before the integration

Most utility integrations collect only from their setup date. Ask the owner for the utility's **Green Button
export** (15-minute XML), sum it per hour, and import it, letting live readings win wherever both cover an hour.
Bill totals spread over their days are only a fallback, and the app labels those days as estimates. Why: the usage
API ignored its start date and bills gave flat days; the Green Button file matched the utility's monthly numbers to
the kWh and went back two years.

Tested integrations: the two below are the ones these rules were proven on. Any other utility needs its own research
first (its integration, whether it can backfill, how its data is labeled and when it arrives) before reusing them.

## Entergy (electric), HACS `ha-entergy` (domain `entergy_mobile`)

- Logs in to the utility's mobile-app backend and reads hourly intervals. No MFA support, no backfill before
  setup. Its "Imported Energy Total" sensor is the Energy dashboard's grid source.
- **The interval labels are local wall-clock time written with a "Z".** Proved by correlating with EV charging:
  0.92 read as local, about 0 read as UTC. Read the add-on's stored intervals
  (`/config/.storage/entergy_mobile_usage_<entry>`) as local time.
- **Hours not read yet come back as 0.** Drop trailing zeros. Readings lag about 4-5 hours.
- Don't trust the add-on's own latest-hour / latest-day sensors; they use the mislabeled times and the
  placeholder zeros.
- A bad login is a bare 403 "Forbidden". Plain `urllib` from a laptop also gets 403 even with the right password
  (aiohttp from HA works), so debug the login from HA, not from your machine.
- Use the bill's real rate (month cost / kWh, published in an attribute) for anything priced by kWh, not a rate
  found by web search. Offer the switch; don't change a rate the owner set without asking.

## WaterSmart (water), HACS `watersmart`

- Imports hourly history as an external statistic (`watersmart:<entry>`, gallons, years back) plus
  most-recent-hour and most-recent-day sensors. Readings lag about half a day. Set it as the Energy dashboard's
  water source.
- Login can be checked with curl from a laptop; a bad password gives a "didn't recognize that email and password
  combination" page. Never repeat or store credentials shared in chat.
- **Cost**: the Energy preferences refuse a fixed price on an external statistic, so `water.py` prices every hour
  itself and writes `yourdomain:water_cost` with `recorder/import_statistics` (see `patterns.md`), then the water
  source uses it as its cost. Put the tier table, fees and cycle start day in one place in the script and import it
  from the other scripts.
- **Tiers reset each billing cycle.** A base charge that covers the first few thousand gallons made early-cycle
  days look nearly free; the owner asked to spread the base evenly over every hour of the cycle (meter hours with
  no reading count as 0 gal and still carry base). Also publish the base alone (`water_base`).
- **A bar that crosses a tier line pays both rates.** Publish, per bar, `[gal, $]` for each tier it used, split at
  the cycle's running total (per cycle when a week or month spans two). The apps stack them: base at the bottom,
  then tier 1 up.
- **The tier warning is HA's call**: the script publishes `cycle.next {tier, at, left, price}` only where the price
  rises, and `cycle.warn` when fewer than `WARN_GAL` (500) remain. The cycle restarting is not a tier change. To test
  it, raise `WARN_GAL` on HA temporarily, `homeassistant.update_entity`, then put it back.
- Reconcile against a real bill before trusting dollar figures; the portal's numbers and the bill's water line
  didn't match here and were never explained.

## Gas meter via RTL-SDR + rtlamr

- Read the meter's radio module label (an Itron 100G DLS ERT, for example). It sends on 900 MHz and `rtlamr`
  decodes it; filter to that module's ERT id (keep the id in `config.yaml`, not in the repo).
- An RTL2832U + R820T2 dongle with a TCXO (such as a Nooelec NESDR Smart v5) works. Plug it into a small always-on
  box near the meter, or pass USB through to the HA VM (that needs the owner's OK).
- Bought without an antenna, it takes an **SMA male** 915 MHz antenna (RP-SMA won't connect properly). Or test first
  with a stiff wire about 8 cm long (a quarter wavelength) in the socket, on the meter's side of the house.
- **Caveat**: some modules only answer a reader's wake-up signal and never broadcast on their own. Listen for a
  day before building anything on it.
- Utility portals often give monthly usage only; don't plan daily charts on a portal until you've seen daily data
  come back.

## Generac generator

- HA's history of the generator's status is only the recorder's ~10 days, one or two weekly exercises. A
  trigger-based `sensor.generator_log` keeps the last 60 status changes and 30 messages (`[{s, lc}]`), skipping
  `unavailable`/`unknown` blips and repeats, and survives restarts. A seed event replaces it from what the recorder
  still has.
- **Generac Guardian units don't report load.** The integration gives status, run hours, battery voltage and
  alerts only (all 27 entities checked). Live kW needs CT clamps on the generator feed reporting to HA; don't
  promise a load card without them.
- Status alerts: alert on anything outside the known-good statuses (see `alerts-and-timeline.md`).
- While the generator runs, an automation can cut the EV charge current through the car's cloud API. Internet
  stays up in an outage only if the network gear is on battery; check that before relying on cloud actions then.

## Removing an integration completely

When the owner says delete it, remove the integration entry, its HACS files, any YAML templates that referenced it,
its dashboard cards and every app section that read it, and stop suggesting its data. Why: after an energy
monitor was removed, the Energy dashboard's grid source still pointed at its dead sensor.
