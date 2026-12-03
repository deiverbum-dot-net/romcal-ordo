# Using romcal

| You want | romcal field | Example |
|---|---|---|
| the celebration | `day.id` | `francis_xavier_priest` |
| its rank | `day.rank` | `MEMORIAL` |
| the season | `day.seasons[0]` | `ADVENT` |
| the week of the season | `day.calendar.weekOfSeason` | `1` |
| the day of the week | `day.calendar.dayOfWeek` (0 = Sunday) | `4` |
| the psalter week, I to IV | `day.cycles.psalterWeek` | `WEEK_1` |
| Sunday year A, B, C | `day.cycles.sundayCycle` | `YEAR_B` |
| weekday year I, II | `day.cycles.weekdayCycle` | `YEAR_1` |
| the weekday under a memorial | `day.weekday` | |

Values above: 3 December 2026.

romcal has the calendar only: no readings, no psalms, no prayers. `temporalKeys(day)` turns these fields into keys such as `adventus/1/feria-5`.

Weekday names follow the Latin books: `feria-2` is Monday, `feria-6` is Friday, then `sabbatum` and `dominica`.

Tips:
- `scope: 'liturgical'` with `2027` covers Advent 2026 to November 2027.
- A date may hold several celebrations: `cal[date]` is a list, the first is the default.
- Use a national calendar bundle to get national saints. Saints missing from the Latin books use a common.
- Tested with romcal `3.0.0-dev.145`.
