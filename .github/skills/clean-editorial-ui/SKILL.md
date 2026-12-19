---
name: clean-editorial-ui
description: "Universal calm editorial UI design system (Warm Paper + Deep Forest Green, macOS 3-pane workspace) for desktop apps, web magazines, and data dashboards. Enforces unified colors, typography, layout grids, WCAG contrast rules, and strict zero-noise microcopy across all projects."
---

# Clean Editorial UI

One calm, intentional design language for every app and site — desktop GUIs, Electron tools, data/finance dashboards, editorial web pages, and future services. Built to eliminate fragmented palettes, global-bold fatigue, AI-slop dark glow templates, and cluttered explanatory filler text.

## 1. Core Principles

1. **Show, don't explain.** Labels, values, and visual hierarchy replace helper sentences. If a screen needs a paragraph to explain itself, simplify the layout instead.
2. **One restrained accent.** Neutral canvas carries ~90% of the screen. Deep forest green (`#1F4B3E`) marks primary actions, active navigation, and selection.
3. **Calm density & real hierarchy.** Use `font-weight: 400` for body copy and `600`–`700` only for headings and key values. Never set global bold (`font-weight: 600`) on `body`.
4. **Accessible by default.** Every text token must maintain **>= 4.5:1 contrast** on its surface (WCAG AA), and interactive control borders must maintain **>= 3:1 contrast** (WCAG 1.4.11). Keep styles in CSS classes (no inline styles) for CSP compatibility.
5. **Cross-project harmony.** Every program shares the same base tokens (`tokens.css`). Only the layout archetype and display font change per product type.

## 2. Color Tokens (Warm Paper + Deep Forest Green)

Import `tokens.css` directly. Keep semantic colors muted — never mix bright neon accents.

| Token | Hex | Role |
| --- | --- | --- |
| `--bg-canvas` | `#F6F5F2` | Window background, left rail |
| `--bg-surface` | `#FFFFFF` | Cards, list/detail panes, inputs |
| `--bg-subtle` | `#EFECE6` | Active rail item, tag chips, hover state |
| `--border-subtle` | `#E5E2DC` | Hairline dividers, pane splits (`1px solid`) |
| `--border-control` | `#8F887C` | Inputs, checkboxes, dropdowns (>= 3:1 contrast) |
| `--text-primary` | `#1C1B18` | Headings, body, KPI numbers |
| `--text-secondary` | `#575249` | Labels, metadata, table columns |
| `--text-muted` | `#6E675C` | Timestamps, placeholders, footer version (>= 4.5:1 on white) |
| `--accent` | `#1F4B3E` | Primary CTA, active nav, selected state, positive score |
| `--accent-hover` | `#15352B` | Hover state for primary CTA |
| `--accent-soft` | `#E8EFEA` | Selected row tint, recommended badge bg |
| `--semantic-positive` | `#1F4B3E` | Gain / done / ok (text `#173B30`) |
| `--semantic-negative` | `#9E3A33` | Loss / error / destructive (soft `#F9ECEA`) |
| `--semantic-warning` | `#8A5A14` | Pending / caution / needs-user (soft `#F7EFE1`) |
| `--semantic-info` | `#2E5266` | Secondary data series (e.g. USD vs KRW, muted slate-blue) |

**Strict palette cap:** Maximum **2 chart/data series hues** alongside neutral ink (for financial dashboards: `--accent` vs `--semantic-info`, plus `--semantic-negative` only for loss/error). Never use 6–7 competing bright accents (teal/blue/mint/purple/amber/red) simultaneously.

**Forbidden everywhere:**
- Dark navy glow backgrounds (`#080d18` / `#0a1224` + radial gradients).
- Purple/blue gradient placeholder thumbnails with wireframe icons.
- Rainbow pastel KPI icon boxes side by side.
- Thick mismatched card borders (e.g., brown active border on a blue UI).

## 3. Typography

- **UI & Desktop Sans**: `"Pretendard", -apple-system, BlinkMacSystemFont, "Apple SD Gothic Neo", "Segoe UI", sans-serif`
- **Editorial Serif (Web magazine headlines only)**: `"Noto Serif KR", Georgia, "Times New Roman", serif`
- **Numbers / Tables / Scores / Prices**: Always apply `font-variant-numeric: tabular-nums;`
- **Korean Wrapping**: Always apply `word-break: keep-all; overflow-wrap: break-word;`

| Level | Size | Weight | Line Height | Usage |
| --- | --- | --- | --- | --- |
| Display (Web only) | `36px`–`56px` | `700` | `1.22` | Landing masthead / hero headline |
| Page Title | `20px`–`22px` | `700` | `1.3` | Active workspace heading |
| Detail Title | `17px`–`18px` | `700` | `1.35` | Right inspector headline |
| Row / Card Title | `14px` | `600` | `1.45` | List rows, section headers |
| Body / Input | `13px`–`14px` | `400` | `1.55` | Descriptions, form text, tables |
| Meta / Label | `12px` | `500` | `1.4` | Dates, tags, chart legends |
| Micro / Badge | `11px` | `600` | `1.2` | Status pills, compact scores |

## 4. Layout Archetypes (Pick One by Product Type)

### A. macOS 3-Pane Master-Detail (Default for Desktop / Review Tools)
*Use for: `chanceblog-desktop`, `Crew` (monitoring/agent console), list-review workflows.*
1. **Left Rail** (`190px`–`210px`, `--bg-canvas`, `1px` right border): Logo + tiny version pill at top, 5–6 concise links (`1–2` words each), compact 1-line footer profile.
2. **Middle List Column** (`320px`–`380px`, `--bg-surface`, `1px` right border): 1-line search + compact dropdown filters (`전체 ▾`, `상태 ▾`, `정렬 ▾`) — never wrap chips onto multiple lines. Hairline rows (`12px 16px`), max 3 elements per row (`[Score/Price]`, `[Title]`, `[1 tag + date]`). Auto-select the first row on load.
3. **Right Detail & Action Pane** (`flex: 1`, `--bg-surface`): Context breadcrumb, title + single status badge, clean metric bars or chart, max 3 rationale bullets, and a **sticky bottom action bar** (`1px` top border, opaque bg, bottom scroll padding so text is never clipped).

### B. Editorial Magazine Grid (Public Web / Landing / Content Sites)
*Use for: `shine88pc.github.io`, `helper-platform` public pages.*
- Hairline double-rule masthead (`Chance_Blog` or brand name, clean 1-line nav).
- Split Hero: serif headline + lead + 1 primary CTA on left; featured card on right.
- Hairline article/service rows (no heavy boxes or glowing shadows).
- Policy/legal details summarized in 1–2 lines across 4 columns with links to dedicated `/about/` pages.

### C. Quiet Data & Finance Dashboard (Analytics / Portfolio Apps)
*Use for: `portfolio-manager` (Wealth Flow), mobile summary screens.*
- **2-column top rail + canvas** or **compact 3-pane** on wide screens; single-column stacked cards on mobile (`< 768px`).
- **KPI strip**: Monochrome labels + bold `tabular-nums` values on white cards with `1px` borders — no pastel icon squares.
- **Tables**: Right-align numeric columns, subtle zebra or hairline rows, max 2 semantic colors (gain/loss).
- **Dark mode**: Optional opt-in only; if supported, derive from warm charcoal (`#171614` / `#211F1C` / `#302D28`), never cold blue-navy.

### Corner Radii & Elevation
- Full-bleed split panes: `0px` (separated by `1px solid --border-subtle`).
- Cards / inner containers: `10px`.
- Buttons / inputs / dropdowns: `8px`.
- Pills / tags: `999px` (sparingly).
- Shadows: **None** (`box-shadow: none`) except floating modals/menus/toasts.

## 5. Strict Anti-Clutter & Microcopy Rules (Zero-Noise Policy)

Explanatory filler text is the #1 source of messy UI. Enforce these hard caps on every screen:

1. **No page-title subtitles.** Delete sentences like `"엔진이 만든 후보를 비교하고, 점수와 이유를 살펴봐요."` — the heading alone is enough.
2. **Max 1 short helper line (<= 28 chars) per section.** Move fallback rules, API notes, policies, and caveats into a `?` tooltip or collapsed `"동작 규칙 ▾"` disclosure.
3. **No duplicate status badges.** Do not repeat `"준비 중"` on both an accordion header and every card inside when expanded.
4. **No repeated `"필수"` pills.** Use a muted asterisk `*` beside required labels and one subtle footnote if needed.
5. **Max 1 primary CTA per pane.** Secondary buttons use outlined `--border-subtle`.
6. **Consistent Korean terminology.** Never mix English jargon inside Korean headings (`데이터 Provider` → `데이터 제공 서비스`).

### Real Before / After Examples
- **Bad** (`chanceblog-desktop` Drafts): `"후보 하나로 AI 없이 초안을 만들어요. 확인하고 고친 뒤 항목별로 복사해요. 저장은 하지 않아요."`
  **Good**: *(delete entirely — buttons already explain the flow)*
- **Bad** (`chanceblog-desktop` Settings): 8-line plain paragraph explaining API fallback inside every card.
  **Good**: Status pill `"준비 중"` + `"API 연결 전 · 기본 기능 사용 가능"` + collapsed `"동작 규칙 ▾"`
- **Bad** (`Crew` notices): Long stacked `.ag-notice` banners & `.ag-hint` paragraphs competing with chat messages.
  **Good**: 1-line inline status pill (`"직접 확인 필요"`) + expandable detail toggle only for actionable steps (e.g., UAC confirmation).
- **Bad** (`shine88pc.github.io` landing): 20+ policy bullets pasted directly onto the homepage.
  **Good**: 4-column summary strip (1–2 sentences each) + `"원칙 전문 보기 →"` link to `/about/`.

## 6. Repo Audit Baseline (2026-12)

| Project | Archetype | Key Fixes When Refactoring |
| --- | --- | --- |
| `chanceblog-desktop` | A (3-pane) | Remove gradient icon boxes; 1-line filter bar; auto-select first card; unify brown/blue borders; trim Settings/Drafts helper text |
| `Crew` | A (3-pane) | Migrate `#14161a` blue palette & `Malgun Gothic` to `tokens.css` & `Pretendard`; collapse verbose `.ag-notice`/`.ag-hint` text |
| `portfolio-manager` | C (Dashboard) | Drop global `font-weight: 600` on `body`; reduce 7 bright accents to `--accent` + `--semantic-info` + `--semantic-negative`; keep WCAG contrast checks |
| `shine88pc.github.io` | B (Editorial) | Replace dark navy glow with warm paper + forest green + `Noto Serif KR`; condense policy wall to 4-column strip |
| `helper-platform` | B / A | Start directly with `tokens.css` from day 1 for a calm, trustworthy tone |

## 7. Pre-Ship UI Checklist

Before merging any UI PR:
- [ ] All colors & radii come from `tokens.css` (no rogue hex values or inline styles).
- [ ] Text contrast >= 4.5:1 and control border contrast >= 3:1 (WCAG AA / 1.4.11).
- [ ] Body uses `font-weight: 400`; headings/numbers use `600`–`700` + `tabular-nums`.
- [ ] Zero explanatory paragraphs inside cards or under page titles.
- [ ] Filter bar fits cleanly on 1 horizontal line; right detail pane is populated on initial load.
- [ ] Sticky bottom bars have a `1px` top border, opaque surface, and scroll bottom padding.
- [ ] Verified at `1366×768` and `1920×1080` (and `< 768px` for web/mobile views).
