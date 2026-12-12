# CivicSense AI Design System

## Brand direction

CivicSense AI uses a dark-first urban intelligence command aesthetic: graphite/navy surfaces, cyan for action and live insight, teal for stable/success states, violet for analytical emphasis, amber for uncertainty, and coral for critical risk.

## Color tokens

| Token | Value | Meaning |
|---|---|---|
| `--cs-bg` | `#080D18` | Application background |
| `--cs-bg-elevated` | `#0D1525` | Sidebar and low-surface regions |
| `--cs-surface` | `#121D30` | Cards, controls, panels |
| `--cs-surface-strong` | `#17243A` | Elevated cards and hover states |
| `--cs-cyan` | `#35D5E8` | Primary action and insight |
| `--cs-blue` | `#648BFF` | Links and analytical series |
| `--cs-teal` | `#31C7A5` | Normal/success |
| `--cs-violet` | `#A78BFA` | AI/XAI accent |
| `--cs-amber` | `#F4B860` | Warning/elevated risk |
| `--cs-coral` | `#F16F7D` | Critical risk/error |
| `--cs-text` | `#F3F7FC` | Primary text |
| `--cs-muted` | `#9EADC2` | Secondary text |
| `--cs-border` | `rgba(160,185,220,0.13)` | Dividers/borders |

## Typography

- Display/headings: system sans/`Inter` fallback
- Body: system sans/`Inter`
- Technical values: system monospace/IBM Plex Mono fallback
- Use tabular numerals for KPIs and risk scores.

## Radius and elevation

- Small control: 8px
- Card/panel: 14px
- Modal/drawer: 18px
- Elevation: restrained; no broad or excessive glow
- Border is preferred to shadow for structural clarity

## Semantic states

- Normal: teal
- Information: cyan/blue
- Lower risk: teal
- Elevated risk: amber
- Higher risk: coral
- Warning: amber
- Error: coral
- AI/model: violet

## Components

- Branded application header
- Grouped sidebar navigation
- Distinct primary page-selection controls with a persistent active state and visible keyboard focus
- Page eyebrow/title/deck
- KPI signal strip
- Chart panel
- Filter panel
- Risk badge
- Evidence panel
- Explanation panel
- Queue table
- Case detail panel
- Empty/loading/error/success state
- Assistant message/tool state
- Responsive data table
- System health strip

## Motion

- Page reveal: 180-260ms
- Hover: 120-160ms
- Chart reveal and the optional 3D year scrubber: native Plotly transitions
- AI state: compact, non-perpetual
- Respect `prefers-reduced-motion`
- Motion is decorative or user-controlled; it does not imply live data or model activity

## Accessibility

- WCAG-oriented contrast
- Visible keyboard focus on primary and secondary actions
- Native buttons expose page navigation without radio selection circles
- Native form labels
- Meaningful metric/chart text
- Risk never communicated by color alone
- Reduced-motion support
- Avoid precise coordinates in public exports or public UI
- AppTest verifies route and navigation behavior; a formal WCAG/browser audit remains outstanding
