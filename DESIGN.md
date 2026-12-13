# CampusDB Design System (`DESIGN.md`)

## 1. Aesthetic Direction
**Swiss Academic Registry** — An institutional, high-clarity academic administration interface modeled after modern university registrar systems and technical ledgers. The interface prioritizes dense, scannable tabular data, unambiguous status indicators, and effortless keyboard/mouse navigation over decorative flair.

## 2. Color Tokens (60-30-10 Rule)
Defined in `app/static/css/campusdb.css` using OKLCH with hex fallbacks:

| Token | Value | Role |
|---|---|---|
| `--bg-canvas` | `oklch(0.982 0.003 245)` (`#F7F8FA`) | Primary application background (60%) |
| `--bg-surface` | `oklch(1 0 0)` (`#FFFFFF`) | Cards, tables, sidebar, modals (30%) |
| `--bg-subtle` | `oklch(0.962 0.005 245)` (`#EFF2F6`) | Table headers, hover rows, input fills |
| `--fg-primary` | `oklch(0.205 0.015 255)` (`#131924`) | Primary text, headings, tabular values |
| `--fg-muted` | `oklch(0.485 0.018 255)` (`#5A6577`) | Secondary labels, metadata, captions |
| `--accent` | `oklch(0.485 0.195 258)` (`#1D4ED8`) | Primary actions, active nav, links (10%) |
| `--border-hairline` | `oklch(0.905 0.008 250)` (`#DFE4EC`) | 1px structural borders and dividers |
| `--status-success` | `oklch(0.525 0.155 155)` (`#15803D`) | >=75% attendance, Pass, Active |
| `--status-warning` | `oklch(0.625 0.165 65)` (`#B45309`) | 65-74% attendance warning, Pending |
| `--status-danger` | `oklch(0.545 0.205 25)` (`#B91C1C`) | <65% shortage, Fail, Conflict |

## 3. Typography System
- **Display / Headings:** `'Plus Jakarta Sans', system-ui, -apple-system, sans-serif` — tight tracking (`-0.02em`) on `h1`/`h2`, semi-bold `600`.
- **Body / UI:** `'IBM Plex Sans', system-ui, -apple-system, sans-serif` — `14px` base (`0.875rem`), `1.5` line-height for high readability in forms and tables.
- **Monospace / Identifiers:** `'JetBrains Mono', ui-monospace, SFMono-Regular, monospace` — used for Roll Numbers (`24CSE1001`), Course Codes (`CS301`), SQL Console queries, timestamps, and numeric columns (`font-variant-numeric: tabular-nums`).

## 4. Layout Architecture
- **Shell:** Fixed left sidebar (`252px` wide on `>=992px`, Bootstrap offcanvas drawer on `<992px`) + sticky top header (`56px`) + fluid main workspace (`max-width: 1380px`).
- **Grid & Density:** Bootstrap 5 12-column grid with `1.25rem` gutters. Data tables use compact `10px 14px` cell padding, sticky `thead`, and subtle `1px` bottom borders instead of heavy zebra striping.
- **Mobile Breakpoints:** `<992px` collapses sidebar into a drawer; `<768px` stacks filter toolbars vertically and wraps tables in `.table-responsive`.

## 5. Motion Language
- **Curve:** `cubic-bezier(0.22, 1, 0.36, 1)` at `180ms` for interactive state changes (nav hover, button press, focus rings).
- **Focus & Accessibility:** High-contrast `2px` `--accent` `:focus-visible` outlines on all interactive controls; `prefers-reduced-motion: reduce` disables transitions.
