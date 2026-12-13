# Features by surface

Copy into your app project and keep it current with every change. It's how drift is caught: a feature on one surface
and not another is fine only when it's **deliberate** or **role-gated**, and either way the reason is written here.

Cells:

- `yes` — on this surface for everyone who can see it
- `admin` / `member` — on this surface, shown only to that role (roles come from Home Assistant)
- `no: <reason>` — deliberately not on this surface (say why: "TV has no keyboard", "not useful on a wrist")
- `todo` — should be here and isn't yet (that's drift; the drift check lists these)

A blank cell or a bare `no` is drift too.

**Look:** a feature on several surfaces looks the same on all of them — colours, icons, words, units, order,
states. Only the layout may change to fit the screen. Note real layout differences under the table so they're
deliberate, not accidental.

| Feature | Phone | Tablet | Mac | TV | Watch | Widgets |
|---|---|---|---|---|---|---|
| Lock / unlock front door (confirmed) | yes | yes | yes | yes | yes | yes |
| Garage doors (confirmed) | yes | yes | yes | yes | yes | yes |
| Goodnight routine | yes | yes | yes | yes | no: too many steps to review on a wrist | no: needs the preview |
| Live cameras | yes | yes | yes | yes | no: screen too small | no: widgets can't play video |
| Camera events and clips | yes | yes | yes | yes | no: screen too small | no: widgets can't play video |
| Family map | yes | yes | yes | yes | no: not useful on a wrist | no: map is interactive |
| Places editor | admin | admin | admin | no: TV has no pointer | no: not useful on a wrist | no: editing |
| Approve new network devices | admin | admin | admin | no: shared screen | no: not useful on a wrist | no: editing |
| Thermostat set point | yes | yes | yes | todo | yes | yes |

Layout notes (deliberate differences in how a feature is arranged, never in what it shows or how it's coloured):

- Family list — Watch: shows the picked person only. Phone: list in a pull-up sheet over the map. Tablet, Mac, TV: list
  in a card beside the map.
- Live cameras — Phone: one column. Tablet, Mac, TV: grid. Same names, same LIVE / NOT LIVE indicators everywhere.
