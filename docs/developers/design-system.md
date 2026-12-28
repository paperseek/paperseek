<script setup>
import VerificationExample from '../.vitepress/theme/VerificationExample.vue'
</script>

# Interface guidelines

The PaperSeek workspace uses a neutral visual design inspired by [shadcn/ui](https://ui.shadcn.com/) (`new-york`, neutral base), implemented directly with plain CSS variables and Vue 3 components without an external CSS framework or React runtime.

## Stylesheet and component ownership

All paths below are relative to `web/src/`:

| Layer | Contents | Location |
| --- | --- | --- |
| **Design tokens** | Light and dark color variables, chart palette, border radii, shadows, font stacks (`--background`, `--muted-foreground`, `--radius-md`, …) | `styles/ui.css` (`:root`, `html.dark`) |
| **UI primitives** | Buttons (`.btn`), inputs (`.input`), selects (`.select`), cards (`.card`), badges, tabs, tables, lists, stats, and progress bars | `styles/ui.css` |
| **App shell & overlays** | Main scroll layout, collapsible sidebar, mobile drawer, dialogs, dropdown menus, listboxes, toasts, and skeletons | `styles/app.css` |
| **Typography** | Self-hosted `Geist` and `Geist Mono`, with system sans-serif fallback for Chinese | `styles/fonts.css` |
| **Shared Vue components** | `UiSelect`, `UiMenu`, `UiSheet`, `AppDialog`, `Disclosure`, `StatusBadge`, `ProviderLogo`, `Toaster`, `Icon` | `components/`, `locales/theme.ts` |

## Layout and styling rules

Align the page title and form fields to the same left edge. Keep content width stable as readers switch tabs in a module.

| Context | Layout | Check |
| --- | --- | --- |
| New searches, reviews, analyses and reference imports | `.page.create` is at most 760px wide, including 24px on either side on desktop | The four entry pages share a 712px content area at full width |
| Verification preview and results | Allow 920px for the comparison | At 390px, place the field label above the two values |
| Results, history and graphs | Use the available main panel width | Wrap long DOIs and scroll wide tables inside their own container |
| Narrow screens | At 900px and below use the sidebar drawer and 16px inputs. At 640px and below regular pages have 16px side padding | Check wrapping and keyboard visibility at 901, 900, 641, 640 and 390px |

The desktop sidebar is 288px wide and collapsible. Keep the header outside the main scroll area, `.inset-main`. Restore the scroll position once rows are loaded. Menus, the sidebar and wide tables can scroll independently. Set `min-width: 0` on flexible text columns.

### Type, color and spacing

- Use 14px text on a 20px line for controls, 12px for metadata, and roughly 1.5 line spacing for citations. Distinguish headings by weight.
- Apply tabular numerals with `.num` to counts, dates and pages. Use `useDates().short` in lists and expose the full timestamp on demand. Use the same units within a column and distinguish a missing value (—) from zero.
- Use `Icon` with `currentColor`. Share semantic variables across light, dark and system themes. In dark mode separate destructive button fills from red text. Maintain at least 4.5∶1 contrast for normal text.
- Use 4 or 8px inside groups, 12px within rows and 16 or 24px between sections. Prefer whitespace over nested cards. For concentric corners, subtract the inset from the outer radius.
- Use `--shadow-xs` on outlined controls and verification summaries. Reserve stronger shadows for menus and dialogs. Align read-only numbers as text to avoid implying clickability.

## Actions and feedback

### Forms and overlays

Give each action area one primary button. Show the create action inside an empty history view, then move it to the toolbar when records appear. Use outlines for exports and retries, and ghost buttons for secondary navigation. Highlight a clickable row on both hover and keyboard focus.

Split long forms into task steps. Collapse less common options. Support pasting complete codes and typing precise values. Show the scope and consequences of destructive changes before confirmation. Dragging a text selection out of a dialog should leave it open. Restore focus on close.

### Search and selection

When no papers match, show the active filters. Removing a score threshold should preserve the search text, journal, sort and previously selected papers. Clearing filters preserves selection. Select all affects loaded rows only. Show how many selected rows are hidden.

Explain the next action for queued, running, paused and failed jobs. Keep errors close to their controls, retain input and guard against duplicate submissions. Reopening an active task should restore its progress. Never show credentials in links or feedback.

## Verification example

Select a status to filter the examples. Select it again to restore all rows. The bar always describes all seven entries. Filtering preserves the export scope.

<VerificationExample />

| Status | Interpretation |
| --- | --- |
| Green · Verified | A verified record or confirmed identifier. Specify when only the identifier was checked |
| Yellow · Needs review | Incomplete evidence, conflicting fields, uncertain parsing or unfinished lookups. Identify the affected fields |
| Red · No match | A completed lookup found no match, with no credible candidate or usable field evidence. A failed request alone cannot establish this |

A failed row can count toward progress. Color the bar only for rows with a verdict. Keep the other segment neutral. Pair colors with labels and counts.

- Show the citation, differences and field sources first. Put links without field evidence in a collapsed list. A reachable URL alone cannot confirm a date or page range.
- Label issue and online years separately. If only the first page matches, mark the last page unconfirmed. Secondary citations cannot prove the original DOI.
- Request separate consent for AI assistance and web verification per batch. Show actual model activity independently of the selected options. See [Reference verification](../guide/verification.md).

## Scholarly content and wording

Highlight the selected data in charts. Retain units, denominators and text labels. Graph nodes and text lists should share selection. Explain citation direction only where the data establishes it. Link review passages to evidence and distinguish original abstracts, generated summaries and user edits.

Update English and Chinese together. Name the action on each button. State what failed and how to proceed. “Last page unconfirmed” identifies the exact issue. A missing record cannot prove a paper does not exist.

## Verifying interface changes

1. Check long titles, empty states, input size and horizontal overflow at 1440px and 390px in light and dark mode.
2. Use Tab, arrows, Enter and Escape to select and return. Check focus, row highlighting and reduced motion.
3. Verify filtering, selection, exports and retries on the same sample. Switch language and check long labels and button wrapping.
4. Run `npm run typecheck`, `npm run build` and `npm run test:browser` in `web/`. Community and Hosted share the same workspace components.
