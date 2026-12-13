# Push notifications

Expo's push service, sent by Home Assistant. Chosen over the HA Companion app so the family only needs one app.

## The pieces

1. **The phone** gets its Expo push token and saves it in its person's HA text helper,
   `input_text.<app>_push_<first name>` (from `config.yaml` `people[].push_helper`), as a comma-separated list, one
   token per phone. The person is the one whose `user_id` matches the signed-in HA user.
2. **HA** sends with one script, `script.<app>_push` (fields: `to` = list of helpers or empty for everyone, `title`,
   `message`, `url`, `group`, optional `sound`, optional `person`). It calls a `rest_command` that POSTs to
   `https://exp.host/--/api/v2/push/send`.
3. **Credentials** live in EAS: an FCM v1 service account key for Android, an APNs key for iOS.

```ts
const projectId = Constants.expoConfig?.extra?.eas?.projectId ?? Constants.easConfig?.projectId;
const token = (await Notifications.getExpoPushTokenAsync({ projectId })).data;
// add to the helper's list; HA text helpers hold 255 characters, so drop the oldest tokens past that
```

- Helpers cap at 255 characters. Merge tokens: keep existing, append new, drop the oldest when over. Ignore `unknown`
  and `unavailable`.
- A new person needs their push helper (and their alert-groups helper, below) created in HA before the app can
  register. Show "Home Assistant is missing input_text.…" in Settings instead of failing silently.
- A failed send is simply lost. Have the HA script retry a failed send once after about 30 s, and log Expo's per-token
  tickets and receipts somewhere you can read. Why: alerts sent during an ISP outage vanished, and when nobody got
  notifications HA showed 79 of 81 "sent" with no error and nothing said where they stopped.

## Credentials

- Firebase: a project with Cloud Messaging; a service account with `firebasecloudmessaging.admin` uploaded to EAS as
  the FCM v1 key. Delete the local copy of the key file afterwards. `google-services.json` goes in the repo root.
- APNs: one key per Apple team can serve several apps. Write down which apps share it. Why: revoking a "spare" key
  would break push for every app that uses it.
- `eas credentials` and `firebase login:add` are interactive. Ask the user to run them in their own terminal; an agent
  shell can't answer the prompts.
- Use the right Google account for Firebase (`firebase --account <email>`) when several are signed in.
- Local Xcode builds get `aps-environment=development`; that still works with Expo's service.

## Showing and tapping

```ts
Notifications.setNotificationHandler({
  handleNotification: async (n) => {
    const c = n.request.content;
    const show = !!(c.title || c.body); // silent data-only pushes stay silent
    return { shouldPlaySound: show, shouldSetBadge: false, shouldShowBanner: show, shouldShowList: show };
  },
});
```

- `data.url` names the screen to open (`/camera/doorbell` or `<scheme>://camera/doorbell`). Read
  `useLastNotificationResponse`, route, then clear it.
- Custom sounds go in the expo-notifications plugin's `sounds` (native: new runtime). iPhones without the new build
  play the default sound.
- A per-alert sound travels with the alert on every path the push script sends to (phone push and any desktop event),
  and every front end bundles every named sound, with the regular one as the default. Why: a low-battery alert played
  its own sound on phones but the regular ding on the desktop app, whose event carried no sound name.
- Android channel sounds are fixed at creation; see `android.md`.

## Silent pushes (locate, watch, which phone shares)

- Send **two copies**: iOS with `_contentAvailable: true` and priority `normal`; Android with priority `high`. No
  title, body or `channelId` on either. Why: `channelId` on the Android copy produced a blank visible alert.
- Needs `enableBackgroundRemoteNotifications` in the expo-notifications plugin (native).
- Handle them in a background notification task that does one small thing (report a fix, start watch mode, switch
  the active phone) and returns.
- They are best-effort. iOS throttles or drops them (app swiped away, Low Power Mode, budget). One phone ignored every
  silent push for a day yet answered a direct test push the next. Throttle on the phone (once a minute) and never
  make a feature depend on them arriving.

## Who gets what ("for me" routing)

HA decides recipients; the app never filters alerts.

- Every call to the push script passes a `group` (doorbell, known people, unknown faces, camera motion, packages,
  doors, family, car, house, modes, battery, test). Why: without groups the only choices were "everyone" or "edit the
  automation".
- Per person: an "alerts off" helper (`input_text.<app>_alerts_off_<first>`) listing the groups they muted.
- Admin: a mode select (Everyone / Only me / Off).
- One Jinja macro works out the recipients from group + helpers + mode; a template sensor publishes groups and
  recipients so every app's Settings can show "for me" toggles from the same data. See the `ha-backend` skill.
- Place alerts (arrived / left) never go to the person who moved. The event carries the mover's push helper and the
  automation removes it. Why: everyone got alerts about themselves, and this was flipped by mistake once; keep it.
- A new alert automation must pass a group; a new person needs both helpers.

- **Never let a filtered list become empty and reach the script as "everyone".** After mutes and the admin mode,
  the event lists the final recipients and nothing is sent when nobody is left. Fire the event before the
  phone-token check, so a desktop still gets alerts when no phone is registered.

## Testing an alert without alerting the family

- Prove the message logic by evaluating the automation's template with a temporarily changed threshold against real
  data, instead of letting it fire.
- Send a real test push only to the owner's own push helper, or fire only the desktop event so no phone buzzes.
- Never trigger a real detection, mode change or doorbell to see the UI; add a test hook.
- Why: a real person detection or mode change sets off house automations and family-wide pushes. Running the template
  with a raised threshold against the real forecast proved the message without sending anything.

## A camera picture on the alert

The push service can't send HA's auth header, so a plain camera URL shows nothing. Give the push an image URL on the
remote address that carries the camera entity's short-lived access token (its `access_token` attribute). iPhones show
it through a notification service extension, which only runs when the push has `mutableContent`.

## Person alerts with a face

Add `person`, `person_name` and `person_image` and `mutableContent` to the push; a Notification Service Extension shows
it as a communication notification (`INSendMessageIntent`) with the person's photo. The communication-notifications
entitlement goes on the app only; Apple rejects it on the extension. Keep the extension's code in step with any Mac
copy.
