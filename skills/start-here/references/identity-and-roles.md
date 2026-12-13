# Home Assistant as the sign-in and the source of roles

The apps have no user database, no passwords of their own and no role tables. Home Assistant already knows every
person, their account, whether they're an admin, and which phone is theirs. Use it.

## Sign-in

- **Phones and tablets:** Home Assistant's own OAuth login page. Open `<ha>/auth/authorize?response_type=code&client_id=
  <your app's URL>&redirect_uri=<app scheme>://auth&state=<random>` in an auth session (Expo `WebBrowser
  .openAuthSessionAsync`), exchange the code at `<ha>/auth/token`, store the tokens in the platform's secure storage,
  refresh before expiry. Each person signs in with their own HA account. The `client_id` must be a URL whose page
  declares the redirect URI (HA's IndieAuth rule) or a URL on the same host as the redirect.
- **Try the home address first, then the cloud URL** (Nabu Casa) so sign-in works away from home; both reach the same
  HA and the tokens work on either.
- **Mac:** OAuth the same way, or a long-lived token the person creates in their profile, kept in the Keychain.
- **Kiosks (Apple TV, wall tablet):** a dedicated **non-admin, local-only** HA user with a long-lived token in a
  git-ignored secrets file. Local-only means a leaked token is useless outside the house; non-admin means the
  living-room box can't change HA.
- **Widgets and watch** reuse the app's login through an app group / shared storage; they refresh the OAuth token
  themselves.
- **Never** ship a token in the app bundle, and never share one person's login between devices.

## Roles

After connecting, call `auth/current_user` (websocket) and keep `id`, `name` and `is_admin`.

| Role | From HA | The apps |
|---|---|---|
| Admin | `is_admin: true` | Settings that change HA (places, schedules, device approvals), admin-only actions (e.g. locking someone's Mac) |
| Member | non-admin user linked to a `person` | Everyday controls; dangerous ones still ask first |
| Kiosk | non-admin, local-only user with no person | Display, plus the few actions the household agreed on (with confirmation) |

- **Find "me":** the `person` whose `user_id` equals the signed-in user's id. That person's push helper, phone,
  location and alerts are "mine".
- **"For me" alerts:** an alert's `to` list is empty (everyone) or names my push helper. Every surface uses the same
  rule, so the same alert shows on the same people's screens.
- **Hide what a role can't do** rather than letting the call fail; HA enforces admin-only services anyway.
- **Members can't fire events.** Firing an event over the websocket needs an admin; running a script doesn't. Wrap
  anything a member triggers that ends in an event (locking their own computer, "check for updates now", "I opened
  the timeline") in an HA script, which can work out who called it from the calling user. Why: a feature built and
  tested as the admin fails for everyone else.
- **Roles change in HA only.** Promote, demote, add a person or a kiosk in HA's People settings; the apps follow on
  the next connect.

## Things that went wrong

- A kiosk with remote access allowed fell back to the cloud URL and failed sign-in; make kiosk users local-only and
  keep kiosks on the home address.
- Admin-only websocket subscriptions logged errors on every connect from a non-admin kiosk; skip them for non-admins.
- An app that assumed one phone per person showed stale locations; when a person has two phones, HA records which one
  shares (a helper per person), and every surface reads that.
