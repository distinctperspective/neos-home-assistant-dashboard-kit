# Calendars

## Which calendars the family sees: a label, published by HA

Label every calendar the apps should show `family_calendar` in HA, and publish the list:

```yaml
template:
  - triggers:
      - trigger: homeassistant
        event: start
      - trigger: event
        event_type: event_template_reloaded
      - trigger: event
        event_type: entity_registry_updated
      - trigger: time_pattern
        minutes: "/15"
    sensor:
      - name: "Family calendars"
        unique_id: family_calendars
        icon: mdi:calendar-multiple
        state: "{{ label_entities('family_calendar') | select('match', 'calendar\\.') | list | count }}"
        attributes:
          calendars: "{{ label_entities('family_calendar') | select('match', 'calendar\\.') | sort | list }}"
```

- **Trigger-based, because `label_entities()` doesn't re-render on its own.** `entity_registry_updated` catches a
  label added or removed; the 15-minute pattern is a backstop. Why: a state-based template has no state to listen
  to here, so a newly labeled calendar wouldn't show up.
- The apps match a person's calendar by name (`calendar.<first name>`). Any listed calendar no person claims is
  **shared** and shows for the whole household. Adding a shared calendar is then an HA-only change.

## Getting calendars in

- **Remote Calendar** integration with a calendar's secret iCal URL gives a read-only `calendar.*`. Why: a Google
  OAuth route was rejected as too heavy for a read-only family view. Events are added in the source calendar, not
  in the apps.
- Remote Calendar polls slowly. An automation that runs `homeassistant.update_entity` on every
  `family_calendar`-labeled calendar every 15 minutes keeps them fresh, so label membership also decides refresh.
- Community or school feeds (Timely and similar) work the same way.
- **Only Google's "Secret address in iCal format" works.** The embed link and the public address don't. Why: the
  owner pasted both and both failed. If OAuth is ever used, publish the consent screen: Testing mode cuts HA off
  every 7 days.

## Avatars for shared calendars

Apps draw every calendar's avatar from `entity_picture`. For a shared calendar, save the organisation's icon (192 px)
to `/config/www/<name>.png` and set it in the package:

```yaml
homeassistant:
  customize:
    calendar.community:
      entity_picture: /local/community.png
```

`customize` needs `homeassistant.reload_core_config` and then an entity update before it shows.

## Reading events

- Apps call `calendar.get_events` with `return_response`; no app keeps its own copy of the calendar list.
- Feed descriptions are often HTML. Convert to plain text in each app (formatting, so app-side is right).
- Multi-day timed events (10 am-4 pm on each of ten days) come back as one event; decide in each app whether to
  show it every day. A first version showed it only on its first day.
- **Merge one event across family calendars by its UID**, which Google keeps on every invitee's copy, and show one
  row with several avatars. Show an empty title as "(No title)".
- **An event running 00:00 to 00:00 on whole days is all-day.** Why: Google's "Out of office" days showed as
  "12:00 AM - 12:00 AM" timed rows.
