"""Start a Tesla's waiting software update from Home Assistant. Run by shell_command.car_update (car_package.yaml).

HA's Tesla Fleet integration shows the update (update.<car>_update) but can't start it, so this sends Tesla's
"schedule software update" command itself. It borrows HA's own Tesla connection: the access token from the
integration's config entry and the signing key at /config/tesla_fleet.key. It runs inside HA's container, where the
integration's own libraries (tesla_fleet_api, aiohttp) are already installed.

It never refreshes the token: Tesla rotates refresh tokens, so a refresh here would sign HA out of Tesla.

    python3 tesla_update.py check     what it would use; sends nothing
    python3 tesla_update.py install   schedule the update to start now (wakes the car first if asleep)

Prints one JSON line: {"ok": true|false, ...,"error": "<why>"|null}.
"""

import asyncio
import base64
import json
import os
import sys
import time

ENTRIES = "/config/.storage/core.config_entries"
DEVICES = "/config/.storage/core.device_registry"
KEY = "/config/tesla_fleet.key"
# Set to the car's device name in HA when the account has more than one car; None takes the first car found.
CAR_NAME = None


def entry():
    for e in json.load(open(ENTRIES))["data"]["entries"]:
        if e["domain"] == "tesla_fleet" and not e.get("disabled_by"):
            return e
    raise RuntimeError("Tesla Fleet isn't set up in HA")


def vin():
    """The car's VIN: the Tesla Fleet device identifier that is 17 characters long. The config entry doesn't carry
    it, and the energy site and Wall Connector devices have identifiers of other lengths."""
    for d in json.load(open(DEVICES))["data"]["devices"]:
        if CAR_NAME and (d.get("name_by_user") or d.get("name")) != CAR_NAME:
            continue
        for ident in d.get("identifiers", []):
            if ident[0] == "tesla_fleet" and len(str(ident[1])) == 17:
                return str(ident[1])
    raise RuntimeError("The car's VIN isn't in HA's device registry")


def region(token):
    """Fleet API region from the token's ou_code claim (na, eu, cn)."""
    try:
        body = token.split(".")[1]
        claims = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
        return (claims.get("ou_code") or "NA").lower()
    except Exception:
        return "na"


async def install(v, token, reg):
    """Schedule the update to start now, signed with HA's key. A sleeping car answers offline/asleep: wake it once,
    then retry every 5 s for up to a minute."""
    import aiohttp
    from tesla_fleet_api import TeslaFleetApi

    # get_private_key makes a NEW key when the file is missing, and the car doesn't know that key.
    if not os.path.exists(KEY):
        raise RuntimeError("HA's Tesla key is missing")
    async with aiohttp.ClientSession() as session:
        api = TeslaFleetApi(session, access_token=token, region=reg)
        await api.get_private_key(KEY)
        car = api.vehicles.createSigned(v)
        woke = False
        for attempt in range(12):
            try:
                r = await car.schedule_software_update(offset_sec=0)
                return {"woke": woke, "response": (r or {}).get("response", r)}
            except Exception as ex:
                text = f"{type(ex).__name__} {ex}".lower()
                asleep = any(w in text for w in ("offline", "asleep", "unavailable", "timeout"))
                if not asleep or attempt == 11:
                    raise
                if not woke:
                    await car.wake_up()
                    woke = True
                await asyncio.sleep(5)


def main(action):
    tok = entry()["data"]["token"]
    left = tok["expires_at"] - time.time()
    if action != "install":
        import tesla_fleet_api

        print(json.dumps({"ok": True, "lib": getattr(tesla_fleet_api, "__version__", None), "vin_found": bool(vin()),
                          "token_min_left": round(left / 60), "region": region(tok["access_token"])}))
        return
    # HA renews the token itself shortly before it expires; using one about to lapse fails mid-command.
    if left < 120:
        raise RuntimeError("HA is renewing its Tesla sign-in; try again in a minute")
    res = asyncio.run(install(vin(), tok["access_token"], region(tok["access_token"])))
    resp = res["response"] if isinstance(res["response"], dict) else {}
    ok = resp.get("result") is not False
    print(json.dumps({"ok": ok, "woke": res["woke"], "error": None if ok else (resp.get("reason") or "Tesla said no")}))


if __name__ == "__main__":
    try:
        main(sys.argv[1] if len(sys.argv) > 1 else "check")
    except Exception as ex:
        print(json.dumps({"ok": False, "error": f"{type(ex).__name__}: {ex}"[:300]}))
