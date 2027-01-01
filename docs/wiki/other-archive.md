# Other — archive

## Overview

The **Other — archive** module holds archived, non-executable reference data under `data/archive/`. Its only documented file is:

- `data/archive/bus_timetable_v1.md`

The file is a Chinese-language Markdown timetable titled:

`# 班车时刻表（POC 合成数据，v1 旧版，已作废）`

Translated, this means: **Shuttle timetable (POC synthetic data, v1 legacy version, obsolete)**.

This module is not application code. It defines no functions, classes, exported symbols, APIs, or runtime entry points. It should be treated as a historical POC artifact, not as a current shuttle schedule or production data source.

## Purpose

The purpose of this archive module is to preserve an old synthetic shuttle timetable from the POC phase.

It is useful only for historical reference, such as understanding earlier assumptions about shuttle routes and weekday departure times. It is explicitly marked as:

- **POC synthetic data** — not real operational schedule data.
- **v1 legacy version** — superseded by later data outside this archive.
- **已作废 / obsolete** — not valid for current use.

## File format and structure

`data/archive/bus_timetable_v1.md` is plain Markdown with a simple human-readable structure:

- A top-level title containing the timetable name and deprecation metadata.
- One `## 线路：<origin> → <destination>` section per directional route.
- A `工作日发车时间：...` line listing weekday departure times separated by the Chinese enumeration comma `、`.

There is no machine-readable schema, route ID system, timezone declaration, effective date range, holiday rule, stop list, trip duration, or exception handling defined in this file.

## Archived timetable contents

| Route | Direction | Service days | Departure times |
| --- | --- | --- | --- |
| `研发园 → 总部` | R&D Park → Headquarters | Weekdays (`工作日`) | `7:30`, `9:00`, `13:00`, `18:00` |
| `总部 → 研发园` | Headquarters → R&D Park | Weekdays (`工作日`) | `8:00`, `10:00`, `14:00`, `18:30` |

Times are written as 24-hour clock strings exactly as they appear in the Markdown file. Weekend and holiday behavior is not specified.

## How it works

This module has no execution behavior. It works as a static document:

1. A reader locates the desired directional route section by its `## 线路：...` heading.
2. The reader interprets the `工作日发车时间：...` line as the weekday departure schedule for that direction.
3. The reader must account for the file’s archived status and avoid using the times as current operational data.

No code parses, imports, validates, or transforms this file.

## Key components

### Status header

```md
# 班车时刻表（POC 合成数据，v1 旧版，已作废）
```

This header establishes the document’s status. The parenthetical metadata is important: the timetable is synthetic POC data from v1 and is obsolete.

### Route sections

The file contains two directional route sections:

- `## 线路：研发园 → 总部`
- `## 线路：总部 → 研发园`

Each section represents one direction of travel between `研发园` and `总部`.

### Weekday departure lines

Each route section contains one `工作日发车时间：...` line. These lines are the only schedule data in the module.

## Connection to the rest of the codebase

There is no runtime connection between this module and the rest of the codebase.

The call graph reports:

- No internal calls.
- No outgoing calls.
- No incoming calls.
- No execution flows detected for this module.

This means `data/archive/bus_timetable_v1.md` is not imported, executed, or referenced by application code. It sits outside the execution path and serves only as archived documentation/data.

This module does not identify a replacement timetable or active schedule source. If current shuttle information is needed, contributors should look for the active timetable source elsewhere in the repository rather than using this archived file.

## Contributor guidance

- Treat `data/archive/bus_timetable_v1.md` as a historical archive.
- Do not wire this file into runtime code.
- Do not use its times as production or current shuttle data.
- Do not update this file to reflect current schedules; update the active timetable source instead.
- If referencing this file in documentation, explicitly note that it is POC synthetic data, v1, and obsolete.
- If modifying the file at all, limit changes to correcting archival transcription errors or historical annotations.

## Risks of reuse

Using this file as an active data source would introduce incorrect schedule behavior because the data is synthetic, old, and explicitly marked obsolete. Since there is no schema, validation, or runtime integration, any future consumer would need to parse the Markdown manually and would be responsible for handling the archive status, weekday-only semantics, and lack of operational metadata.
