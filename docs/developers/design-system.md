# Interface guidelines

The PaperSeek workspace uses a clean, neutral visual language inspired by [shadcn/ui](https://ui.shadcn.com/) (`new-york`, neutral palette), built directly with plain CSS tokens and Vue 3 components (no Tailwind, CSS framework, or React dependency).

## Stylesheet and component ownership

All paths below live under `web/src/`:

| Layer | What belongs here | Location |
| --- | --- | --- |
| **Design tokens** | Color variables, chart palette, border radii, shadows, font stacks (`--background`, `--muted-foreground`, `--radius-md`, …) | `styles/ui.css` (`:root`) |
| **UI primitives** | Buttons (`.btn`), inputs (`.input`), selects (`.select`), cards (`.card`), badges, tabs, tables, lists, stats, and progress bars | `styles/ui.css` |
| **App shell & overlays** | Main scroll layout, collapsible sidebar, mobile drawer, dialogs, dropdown menus, listboxes, toasts, and skeletons | `styles/app.css` |
| **Typography** | Self-hosted `Geist` and `Geist Mono`, falling back to system sans-serif for Chinese | `styles/fonts.css` |
| **Shared Vue components** | `UiSelect`, `UiMenu`, `UiSheet`, `AppDialog`, `Disclosure`, `StatusBadge`, `Toaster`, `Icon` | `components/` |

## UI conventions

- **Use design tokens everywhere:** Reference CSS variables from `styles/ui.css` rather than hard-coding hex colors, border radii, or box shadows inside feature components.
- **Compose existing primitives first:** Reach for `.btn`, `.input`, `.select`, `.card`, `.field`, `.page`, `.hdr`, and shared `components/` before introducing new global CSS classes. Keep feature-specific styles scoped beside the component instead of appending override rules at the bottom of `ui.css`.
- **Typography & mobile inputs:** Standard body copy and controls use `14px` / `20px` line height (`12px` for secondary metadata). Below `900px` viewport width, text inputs switch to `16px` so iOS/mobile browsers don't auto-zoom on focus. Long-form review drafts keep a comfortable prose reading size and line height.
- **Sidebar & scroll regions:** The desktop sidebar is `288px` wide and collapses cleanly (`< 900px` becomes a slide-over sheet). The main content inset owns primary page scrolling; sidebar history, modal dialogs, graph canvases, and bounded pickers scroll independently.
- **Accessible status & color:** Pair status colors with clear text labels or icons (and geometric node shapes in citation maps) so color alone never carries meaning. Network graphs use categorical node colors; distribution bar charts use the blue chart palette. The product workspace ships a light theme.

Because PaperSeek online shares `web/src/`, make shared visual improvements in this repository.

## Verifying UI changes

Run `npm run typecheck`, `npm run build`, and `npm run test:browser` inside `web/`, and inspect your changes in a real browser at both desktop and mobile widths.
