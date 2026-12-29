---
outline: 2
---

<script setup>
import DesignFigure from '../.vitepress/theme/DesignFigure.vue'
import VerificationExample from '../.vitepress/theme/VerificationExample.vue'
import DesignSamples from '../.vitepress/theme/DesignSamples.vue'
</script>

# Interface guidelines

The workspace uses the [shadcn/ui](https://ui.shadcn.com/) `new-york` style and `neutral` palette, implemented in Vue 3 and plain CSS. These examples use demonstration data. Switch the documentation theme to compare light and dark modes, or open an image at full size. Some component screenshots use the Chinese interface.

[Layout](#s02) · [Colors](#s04) · [Forms](#s08) · [Attachments](#s12) · [Verification](#s17) · [Review checklist](#s20)

## 01 Workspace and routes {#s01}

The sidebar (`.sb`) and outer background share `--sidebar`. The main panel (`.inset`) sits inside an 8px margin with a 14px radius.

| Task | New / history | Saved record |
| --- | --- | --- |
| Search | `/search` · `/history` | `/runs/:runId` with `/results` and `/citation-map` |
| Bibliometrics | `/bibliometrics` · `/bibliometrics/history` | `/bibliometrics/:analysisId` |
| Reviews | `/reviews/new` · `/reviews` | `/reviews/:reviewId` |
| Verification | `/verification` · `/verification/history` | `/verification/:recordId` |

Keep the current module’s create action, recent records, title search and full history together. Settings and help stay at the bottom. The 48px header contains the sidebar toggle, breadcrumbs, repository, theme and language controls. Keep export, settings snapshots and stop actions with the record.

Direct links reopen existing work. Never submit a new job on navigation. Settings starts at `/settings/general`, redirects the old `/settings/user` link and remembers the last section during the session.

<DesignFigure name="en-workspace" width="1296" height="824" caption="New search keeps the question, attachment and settings together below the global toolbar." />

### Stylesheet and component ownership

Paths are relative to `web/src/`.

| Layer | Contents | Location |
| --- | --- | --- |
| **Design tokens** | Light and dark color variables, chart palette, border radii, shadows, font stacks (`--background`, `--muted-foreground`, `--radius-md`, …) | `styles/ui.css` (`:root`, `html.dark`) |
| **UI primitives** | Buttons (`.btn`), inputs (`.input`), selects (`.select`), cards (`.card`), badges, tabs, tables, lists, stats, and progress bars | `styles/ui.css` |
| **App shell & overlays** | Main scroll layout, collapsible sidebar, mobile drawer, dialogs, dropdown menus, listboxes, toasts, and skeletons | `styles/app.css` |
| **Typography** | Self-hosted `Geist` and `Geist Mono`, with system sans-serif fallback for Chinese | `styles/fonts.css` |
| **Shared Vue components** | `UiSelect`, `UiMenu`, `UiSheet`, `AppDialog`, `Disclosure`, `StatusBadge`, `ProviderIcon`, `Toaster`, `Icon` | `components/`, `locales/theme.ts` |

## 02 Content widths, breakpoints and scrolling {#s02}

Keep the same width and margins across tabs. Single-column forms for search, analysis, reviews and reference import have a maximum width of 760px including 24px padding on each side (712px content). Allow 920px for verification comparisons. Center all three settings tabs in the space beside the sidebar. Align the tabs, cards and tables to the same left edge, with up to 1024px of content and 24px of padding on each side. Other tables, charts and citation maps use the available panel width.

| Condition | Behavior | Check at |
| --- | --- | --- |
| Above 900px | Collapsible 288px sidebar | 901 and 1440px |
| Up to 900px | Full panel, drawer up to `100vw - 48px`, 16px inputs | 900 and 390px |
| Up to 640px | Reduce horizontal padding to 16px, stack general settings | 641 and 640px |
| Height up to 760px | Reduce search form padding above and below from 48px to 16px while keeping both input areas intact | Expand More options at 1280 × 700px |
| Settings container up to 800px | Reflow connections into two rows with actions on the right | Toggle the sidebar across 800px |

Keep the header outside `.inset-main`. Give the sidebar history, wide tables, attachment previews, dialogs and graph their own scroll areas. Apply `min-width: 0` to flexible text containers and check a long DOI at phone width.

<DesignFigure name="en-mobile" width="390" height="780" caption="At 390px, the upload hint wraps and the submit button stays inside the form." />

## 03 Brand, icons and theme {#s03}

<DesignSamples kind="brand" />

Support system, light and dark preferences with system as the default. Read the selected `theme` and resolved `isDark` from `useTheme()`. Use `:root` and `html.dark` for the two sets of tokens.

- Use `paperseek-lockup.svg` or `paperseek-lockup-dark.svg` at 22px high with the original aspect ratio.
- Use Lucide through `Icon.vue` on a 24px grid with a 2px stroke and round ends. Render at 16px, 12–14px for compact rows and 20px for empty states. Label icon buttons with `aria-label`.
- Name actions directly. Avoid emoji and decorative sparkle icons on routine AI actions.
- `ProviderIcon.vue` uses 15px monochrome paths and `currentColor`. For an unknown provider keep the name and use a 28px initial tile.

## 04 Color and contrast {#s04}

Use neutral surfaces and text for reading. Reserve color for state, errors and chart encoding.

| Token | Light | Dark |
| --- | --- | --- |
| `--background` | `#ffffff` | `#0a0a0a` |
| `--foreground` | `#000000` | `#fafafa` |
| `--card` | `#ffffff` | `#111111` |
| `--sidebar` | `#fafafa` | `#141414` |
| `--primary` / `--primary-hover` | `#000000` / `#262626` | `#fafafa` / `#e5e5e5` |
| `--primary-foreground` | `#fafafa` | `#171717` |
| `--muted` / `--muted-foreground` | `#f5f5f5` / `#737373` | `#1c1c1c` / `#a1a1aa` |
| `--border` / `--input` | `#e5e5e5` / `#e5e5e5` | `#262626` / `#2e2e2e` |
| `--ring` | `#a1a1a1` | `#737373` |
| `--prose-foreground` / `--quote-foreground` | `#262626` / `#404040` | `#e5e5e5` / `#d4d4d4` |
| `--success` / `--warning` | `#16a34a` / `#d97706` | `#16a34a` / `#d97706` |
| `--destructive` | `#e7000b` | `#f87171` |

Use `--destructive-fill` (`#c81e2a`) behind white button text in dark mode. Check status badges on their own backgrounds. Gray `#737373` has 4.74∶1 contrast on white and only 4.35∶1 on `#f5f5f5`. Use `--foreground` for small text on muted fills.

<DesignSamples kind="charts" />

Use one hue for a distribution or highlight one bar among neutral peers. For network categories, use `--chart-1` through `--chart-5` in order. Secondary controls, sidebar accents, progress tracks and hover states have separate variables in `styles/ui.css`.

## 05 Type and number formatting {#s05}

<DesignSamples kind="type" />

Use self-hosted Geist Variable and Geist Mono Variable, with system sans-serif fallback for Chinese. Build hierarchy with weights 400, 500 and 600.

| Role | Size / line height / weight | Rule |
| --- | --- | --- |
| Creation title | 20 / 28 / 600 | Name the task |
| Paper or section title | 16 / 22 / 600 | Wrap naturally and preserve case |
| Controls and labels | 14 / 20 / 400 or 500 | Use 500 for labels and buttons |
| Abstract | 14 / 22 / 400 | Offer expansion for long text |
| Review prose | 15 / 28 / 400 | Keep citations beside claims |
| Metadata | 12 / 16 / 400 | Expose truncated values in detail |
| Query and code | 13 / 20 / 400 | Preserve quotes, brackets and Boolean operators |

Right-align numeric columns and use `.num` for tabular digits. Keep grouping, units and date precision consistent within a view (18,240, 00:32, 412 ms).

## 06 Spacing, radii and borders {#s06}

<DesignSamples kind="radii" />

Align form titles, fields and actions on a 4px grid. Use 4px inside badges, 8px between controls, 12px inside rows, 16px between sections and 24px inside desktop pages and dialogs.

Use 6px corners for menu items, 8px for controls, 10px for dialogs and table wrappers, 14px for panels, 4px for checkboxes and a full pill for badges. For concentric corners subtract the inset from the outer radius. A 10px wrapper with a 3px inset takes a 7px inner radius.

Use shadows xs, sm, md and lg for outlined controls, cards, menus and overlays respectively. Group with spacing, keep creation forms flat, leave read-only values unboxed and prefer horizontal row separators.

## 07 Buttons and action hierarchy {#s07}

<DesignSamples kind="actions" />

Give each action group one filled primary button. Use a verb and an object for confirmations.

| Purpose | Control | Example |
| --- | --- | --- |
| Primary | `.btn`, 36px high, 16px horizontal padding and 8px gap | Start search |
| Secondary | `.btn-outline` with a thin border and xs shadow | Export selected |
| Auxiliary | `.btn-ghost` with accent on hover | Reset to defaults |
| Destructive | `.btn-destructive` or `.opt.danger` in menus | Delete |
| Compact | `.btn-sm` at 32px, icon targets at 28, 32 or 36px | Row menu |

Show a translucent 3px keyboard focus ring. Dim disabled controls to 50% and guard submission in the handler against repeated Enter presses.

## 08 Forms, paste and progressive disclosure {#s08}

Keep essential fields visible. Put advanced settings in More options. Expanding or closing it must preserve input without submitting. Summarize changed options when collapsed.

| Task | Control | Expected behavior |
| --- | --- | --- |
| Paste text | `.input` or `.textarea` | Accept multiline references and BibTeX, preserve input after errors |
| Select one | `UiSelect` | Arrows, Home, End, Enter and Escape, skipping disabled options |
| Set a threshold | Number input | Allow direct entry alongside steppers or sliders |
| Authorize features | Checkbox or switch | Explain scope and cost for each independent choice |
| Change view | `FunctionTabs` | Arrow keys with stable panel width |
| Show details | `Disclosure` or `details` | Preserve draft and focus |

<DesignFigure name="options" width="1113" height="322" caption="More options adapts field and citation controls to the source." />

## 09 Menus, dialogs and sheets {#s09}

Use `UiMenu` for one-time commands. Use `AppDialog` for confirmations and snapshots (512px or 720px wide with 24px padding). Lock dismissal during submission. Use `UiSheet` up to 440px for connection editing and protect unsaved drafts.

Dismiss on a backdrop only when the pointer starts and ends outside without dragging a text selection. Return focus to the trigger, a neighboring action or the list title after deletion. Show old and new values together for review.

<DesignFigure name="stop" width="794" height="229" caption="Explain what survives a stop and offer a way to keep the task running." />

## 10 Filtering and bulk operations {#s10}

Highlight the row on hover while keeping essential information visible. Store selection by stable paper ID. Restore filters, selection and scroll position on return. Keep the latest ten views in session memory and filters in the URL.

<DesignFigure name="filter" width="1313" height="208" caption="Filter and sort the saved results." />

<DesignFigure name="bulk" width="648" height="81" caption="One selection can be exported. A review requires at least two papers with abstracts." />

| Action on six saved papers | Expected state |
| --- | --- |
| Select one of four loaded | Show the bulk bar and a mixed header checkbox |
| Select loaded | Select four |
| Filter to a single visible paper | Keep four selected and report the three hidden selections |
| Export selected / all | Export four / six regardless of the visible row count |

## 11 Feedback and recovery {#s11}

Place actionable errors next to the field. Use a polite toast for confirmation, lasting four seconds for text or eight with an action. Keep focused fields and errors above the on-screen keyboard or floating toolbar.

- Mark a loading region busy and use a skeleton without shifting the page title.
- Explain an empty history and offer a create action. For zero search hits, offer to edit and rerun the search.
- Keep filters when none match. Allow removing a single condition or clearing them all.
- Preserve visible results on refresh failure and offer retry. Show warnings alongside completed work without blocking export.

<DesignFigure name="en-error" width="713" height="312" caption="An empty file triggers a local error. The question stays intact." />

## 12 Creating a search with an attachment {#s12}

Place the optional upload between the required question and the source and budget settings. Keep the question under the 10,000-character limit, show the counter after 80% and reject whitespace-only submissions. An attachment supplies context during intent detection.

Search and verification share `.dropzone` with a dashed border, 10px radius and 12px vertical / 14px horizontal padding. Wrap the hint on small screens. Make the entire search upload area accessible with a click, Enter or Space. Accept file drops there and on the question box while keeping text drops editable.

<DesignFigure name="en-upload" width="713" height="268" caption="Click anywhere in the dashed area or drop a file." />

<DesignFigure name="en-preview" width="713" height="132" caption="Expand the extracted passage, replace the file or remove it." />

| State | Behavior |
| --- | --- |
| Choose or drop | Allow one nonempty file up to 10 MiB (shown as 10 MB). Extract up to 8,000 characters from the first 12 pages of paginated documents. |
| Processing | Allow typing, block submission, cancel the request and ignore late responses after cancellation. |
| Ready | Show format, character count and available page counts. Let users preview extracted text. Use unpaginated Word text directly. |
| Replace or remove | Clear the old file first. Report a failed replacement locally. Omit attachment fields after removal. |
| Edit and rerun | Restore the saved name and text. Omit unknown counts. |

Changing the source clears source-specific fields. Only OpenAlex exposes citation expansion. Reset keeps the question and file. Ctrl or Command + Enter shares the submit lock and respects IME composition. Retain drafts on submission failure.

## 13 Queue, progress and stopping {#s13}

Reopen `/runs/:runId` to reconnect to the server job. Only show percentages for steps with known totals. Track query planning, iteration, recall and ranking, then results. Distinguish source hits, deduplicated candidates and scored papers.

| State | Action or feedback |
| --- | --- |
| `queued` | Report queue position, active jobs and waiting time. Confirm cancellation. |
| `running` | Expand the current stage and preserve previous details. Confirm before stopping. |
| `cancelling` | Disable repeated requests and wait for in-flight work. |
| `completed` or `completed_with_warnings` | Open results and identify any restricted stage. |
| `failed` or `cancelled` | Explain the outcome and preserve progress, settings and the edit-and-rerun action. |

The web form currently sends `search_budget: "fast"` for Auto. Show the recorded settings when reopening a task.

<DesignFigure name="queue" width="1313" height="143" caption="Queue view with elapsed time and a cancel action." />

<DesignFigure name="running" width="1313" height="262" caption="1 / 2 tracks batches in the current step. 18 counts candidate papers." />

## 14 Results and citation maps {#s14}

Link titles only to valid URLs and show PDF actions only for known PDF links. Mark a missing abstract explicitly. Keep the model’s ranking rationale separate. Give scores of 8 or above a primary badge, 5 to under 8 a secondary badge and lower scores an outline. Mark missing scores Unscored.

Debounce keyword changes by 180ms. Persist filters in the URL and refetch saved results. Export CSV, JSON, BibTeX or RIS.

<DesignFigure name="result" width="1316" height="279" caption="The original abstract and the model’s ranking rationale have distinct labels." />

The map shows only links fetched within the search budget. Resolve overlapping roles in priority order. Use a blue square for a seed, light blue triangle for a citing paper, hollow diamond for a reference and a dot for an ordinary result. Share selection by stable ID between the canvas and the accessible list. Read direction from the relationship details.

<DesignFigure name="map" width="1378" height="845" caption="A ring marks the selected seed. The legend, zoom and focus controls sit above the graph." />

## 15 Bibliometric scope {#s15}

Keep a separate snapshot of the deduplicated candidate set. Flag older snapshots limited to final results. Show total and scored counts above five equally wide views covering overview, journal rankings, keywords, coupling and data quality.

<DesignFigure name="metrics" width="1378" height="620" caption="The analysis covers 642 papers, including 120 scored papers." />

Preserve unknown citation counts. Identify the journal ranking edition and keyword source. Show counts alongside percentages. Build networks on demand, support typed thresholds and disclose truncation. CSV and JSON use the analysis population.

## 16 Reviews and evidence {#s16}

Trace each claim back to a sentence in a source abstract and identify the scope of the evidence.

1. Set paragraph units from the output language independently of the interface language.
2. Select 2–256 papers with abstracts. Automatic selection considers the first 256 eligible papers. Manual selection can reach later papers.
3. Update the unused list as outline sources change. Offer save and discard before leaving an edited draft.
4. Use focusable citation buttons for titles, supporting sentences and abstracts. Keep completed sections if another section fails.
5. Distinguish located citations, unlocated paragraph citations and planned but unused papers. Export Markdown, DOCX and BibTeX.

<DesignFigure name="evidence" width="604" height="279" caption="Open a citation to see its title, supporting sentence and link to the abstract." />

## 17 Reference imports and verdicts {#s17}

Use the 760px import form and 920px comparison view. Accept pasted citations, BibTeX, DOI, arXiv and PMID or TXT, BIB, RIS, XLSX, CSV and TSV files up to 5 MiB. Support sheet and column changes in preview. Preserve duplicates and row numbers while sharing repeated lookups. Limit Community batches to 500 and hosted batches to 100.

<DesignFigure name="en-verify" width="713" height="520" caption="Preview imported references and choose batch options before starting verification." />

Start with **Preview references**. Leave AI assistance and web verification unchecked for each new batch. Explain which fields may go to search for unresolved entries. Mark verification and reviews as experimental. Allow four concurrent entries, with a sequential option in Community. Respect source limits.

Try filtering this seven-row example. Keep counts and proportions tied to the full batch. See [verification settings](../guide/verification.md#verification-benchmarks).

<VerificationExample />

### Seven verdicts and three labels

Use `rowOutcome()` for badges, legend, filters, progress and verified-only export. Show text with every color.

| Verdict | Label | Detail |
| --- | --- | --- |
| `verified` | Verified | Show agreement, distinguish online and issue dates, flag an unconfirmed last page |
| `identifier_only` | Verified | Name the identifier and limit the claim to what was checked |
| `metadata_mismatch` | Needs review | Compare disputed fields side by side |
| `identifier_conflict` | Needs review | Link records for the conflicting identifiers |
| `inconclusive` | Needs review | Explain missing evidence and check the exception below |
| `parse_failed` | Needs review | Identify parsing problems separately from request errors |
| `suspected_not_found` | No match | Limit the conclusion to sources checked |

After checking verified outcomes, keep unresolved timeouts and unavailable publisher metadata yellow. An inconclusive row can be red only for a confident input with a completed no-match check (including title lookup when a title exists), no found, partial or invalid check, no visible candidate and no field evidence from the web. For uncertain title results, `visibleCandidates()` retains explicit matches or similarity of at least 0.65.

Use `aria-pressed` filters. A request error can count toward 8/8 processed while only seven rows have verdicts. Leaving stops polling. Reopening resumes the existing record. Apply BibTeX scope, CSV and JSON exports to the batch independently of screen filters.

## 18 Settings, history and deletion {#s18}

Use General, Model service and Data sources. Group defaults by task and provide a replacement when deleting an active connection. Keep regional drafts separate. Never echo keys in tables or errors.

<DesignFigure name="defaults" width="1313" height="394" caption="Set defaults by task. Search here uses local fusion." />

**Test** in a model sheet checks the draft. Save it separately. Testing a data source saves the current options and key first.

<DesignFigure name="connection" width="1310" height="256" caption="The table shows purpose and connectivity while keeping keys private." />

Renaming preserves the question and snapshot. Deleting a search preserves independent reviews and analyses. Clearing finished records excludes active and queued jobs. Require the specified phrase for global history or key deletion. Stop running jobs before clearing all history.

<DesignFigure name="history" width="1300" height="409" caption="The history table distinguishes active tasks from finished records." />

Store theme, language and sidebar locally, recent result views in session memory and submitted records on the server. Guard unsaved drafts on navigation.

## 19 Bilingual copy {#s19}

Use concrete actions, state and recovery instructions. After a timeout, explain which results were preserved and how to retry. For unmatched references, say which sources were checked. Never infer misconduct from a missing record.

| English | 中文 | Message key |
| --- | --- | --- |
| New search / Start search | 新建检索 / 开始检索 | `newSearch` / `startSearch` |
| More options / Reset to defaults | 更多选项 / 恢复默认 | `moreOptions` / `resetDefaults` |
| Upload reference / Preview extracted text | 上传参考附件 / 查看提取文本 | `attachReference` / `previewReference` |
| Progress / Results | 运行过程 / 检索结果 | `tabRun` / `tabResults` |
| Select loaded / Export selected | 全选已加载 / 导出所选 | `selectAllLoaded` / `exportSelected` |
| Unscored / Clear filters | 未评分 / 清除筛选 | `unscored` / `clearFilters` |
| Preview references | 预览引文 | `previewAction` |

Use localized placeholders for counts. Language switching preserves questions, titles, author names, DOIs, source quotations and the chosen review output language.

## 20 Accessibility, motion and review checklist {#s20}

Target 4.5∶1 text contrast, 3∶1 for large text and essential control boundaries, and at least 24×24 CSS pixels for pointer targets. Keep transitions around 150ms, loading rotations at 1s and reduce animation to 0.01ms when reduced motion is requested.

### Before submitting changes

- Reuse tokens and components. Check grouped content, read-only values and table borders.
- Check light, dark and system themes, logo size, danger buttons and status labels.
- Inspect 390px and 1440px for page overflow and test each breakpoint from both sides.
- Start with Tab and the skip link. Test arrows, Enter, Escape, focus return, graph alternatives and text selection across dialog edges.
- Test loading, empty results, individual filter removal, retry and an on-screen keyboard.
- Distinguish unknowns from zeros, candidates from results, and abstracts from generated text.
- Verify selection, navigation restoration, export scopes, repeated submit protection and secret handling.
- Update both locales and both documentation trees.

```sh
npm --prefix web run typecheck
npm --prefix web run build
npm --prefix web run test:browser
npm run docs:check && npm run docs:lint && npm run docs:build
```
