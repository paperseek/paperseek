# Interface guidelines

The PaperSeek workspace uses a neutral visual design inspired by [shadcn/ui](https://ui.shadcn.com/) (`new-york`, neutral base), implemented directly with plain CSS variables and Vue 3 components without an external CSS framework or React runtime.

## Stylesheet and component ownership

All paths below are relative to `web/src/`:

| Layer | Contents | Location |
| --- | --- | --- |
| **Design tokens** | Light and dark color variables, chart palette, border radii, shadows, font stacks (`--background`, `--muted-foreground`, `--radius-md`, …) | `styles/ui.css` (`:root`, `[data-theme="dark"]`) |
| **UI primitives** | Buttons (`.btn`), inputs (`.input`), selects (`.select`), cards (`.card`), badges, tabs, tables, lists, stats, and progress bars | `styles/ui.css` |
| **App shell & overlays** | Main scroll layout, collapsible sidebar, mobile drawer, dialogs, dropdown menus, listboxes, toasts, and skeletons | `styles/app.css` |
| **Typography** | Self-hosted `Geist` and `Geist Mono`, with system sans-serif fallback for Chinese | `styles/fonts.css` |
| **Shared Vue components** | `UiSelect`, `UiMenu`, `UiSheet`, `AppDialog`, `Disclosure`, `StatusBadge`, `ProviderLogo`, `Toaster`, `Icon` | `components/`, `lib/theme.ts` |

## Layout and styling rules

- **Design tokens:** Reference CSS variables from `styles/ui.css` rather than hard-coding colors, border radii, or shadows inside feature modules.
- **Primitive reuse:** Compose `.btn`, `.input`, `.select`, `.card`, `.field`, `.page`, `.hdr`, and shared `components/` before adding new global classes. Co-locate page-specific styles beside their component rather than appending override rules at the end of global stylesheets.
- **Typography & mobile inputs:** Body text and controls use `14px` / `20px` line height (`12px` for secondary metadata). Below `900px` viewport width, inputs switch to `16px` so mobile browsers do not auto-zoom on focus. Long-form review drafts maintain prose reading size and line spacing.
- **Sidebar & scroll containers:** The desktop sidebar is `288px` wide and collapses completely (`< 900px` renders as a slide-over drawer). The main content container owns primary page scrolling; sidebar history, modal dialogs, graph canvases, and bounded lists scroll independently.
- **Accessible status, color & dark mode:** Pair status colors with text labels or icons (and distinct node shapes in citation maps) so color alone never carries meaning. Network graphs use categorical node colors; distribution charts use the blue chart palette. The workspace supports **Light**, **Dark**, and **System** appearance themes via `[data-theme="dark"]` tokens on `:root` (`lib/theme.ts`), with `currentColor` monochrome provider icons adapting automatically across themes.

Because PaperSeek online builds from `web/src/`, make shared visual changes in this repository.

## Verifying interface changes

Run `npm run typecheck`, `npm run build`, and `npm run test:browser` inside `web/`, and inspect rendered layouts in a browser across desktop and mobile viewports.
