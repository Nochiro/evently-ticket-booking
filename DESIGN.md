# Evently — design contract

Status: original Phase 0 direction approved by the owner for Phase 1; rendered visual acceptance remains Phase 5. Phase 1 now has a minimal shell and rendered screenshots; full product visual acceptance and accessibility certification are not claimed. Implementation follows [API contract](docs/api-contract.md) and [assumptions](docs/assumptions.md).

## Identity and design philosophy

Evently is a considered guide to time well spent: an editorial event marketplace with the clarity of a printed programme and the reassurance of a ticket office. The working name is provisional, not a trademark claim. Lead with when, where and what an event feels like; make price, availability and the next action easy to find. Voice is warm and specific: "Find your next evening out", "2 tickets confirmed", "This event has started". Never imply a payment was processed.

The original visual motif is a narrow date column paired with a wider story area. Explore uses an asymmetric lead event and a calmer programme list beneath; detail uses a reading column and a ticket summary; My Bookings uses a timeline-like receipt list; admin uses a practical table. Do not force every page into identical rounded cards. Ticket perforations/notches appear only in receipts and summaries, never cutting off content or focus rings.

## Color tokens

| Token | Value | Role |
|---|---|---|
| canvas | #F7F5EF | Warm paper background |
| surface | #FFFFFF | Forms, tickets, elevated panels |
| ink | #171C20 | Primary text and strong section rules |
| muted | #53616A | Secondary text with sufficient contrast |
| accent | #B83B2B | Main booking/submit action, warm coral-red |
| accent-hover | #963023 | Hover/pressed action |
| success | #216347 | Availability and successful state, always with text |
| border | #D8DAD5 | Decorative dividers only; insufficient for essential control boundaries |
| control-border | #718079 | Input outlines and meaningful boundaries; verify against adjacent colors |
| danger | #A62F25 | Destructive action/error, paired with icon/text |
| focus | #171C20 | 2px outline with 3px contrasting paper/white offset |

White text on accent/success; ink/muted on paper or white. Phase 0 calculation: ink/paper 15.74:1, muted/paper 5.86:1, white/accent 5.68:1, white/success 7.14:1. Control-border/paper is 3.80:1 and control-border/white 4.15:1; decorative-border/paper is only 1.29:1. Rendered foreground/background combinations must still be tested in Phase 5. Do not use the subtle border token as the only visible indicator of an input or selected state. No purple gradients, decorative glass panels or arbitrary palette drift.

## Typography and spacing

Use a system sans stack (`system-ui`, `Segoe UI`, sans-serif) for labels/body; use Georgia/serif for selected editorial headings. This gives distinct voice with no remote font request or unreviewed font asset. Optional locally hosted licensed display fonts require source/license recording and fallbacks before adoption. Wordmark is a custom typeset "evently" with a short date-rule accent; no borrowed brand mark.

Body 16px / 1.5; small metadata 14px / 1.45; form labels 14–16px medium; page title 32–48px with natural wrapping; editorial lead 40–64px only on Explore. Ticket numbers use tabular figures, not a novelty font. Keep reading text around 60–70 characters wide, never shrink important text to fit. Event names wrap; full titles remain accessible.

Spacing tokens: 4, 8, 12, 16, 24, 32, 48, 64px. Form controls at least 44px high, primary actions 48px; touch targets 44px preferred. Default radius 12px for imagery/tickets and 8px for fields/buttons; 16px only for larger panels. Use restrained borders; shadows only where separation matters (drawer, sticky summary). Icons share a single approved SVG style with accessible labels; decorative icons hidden from assistive technology.

## Layout and responsive behavior

Mobile first. Content max-width 1200px; gutters 16px under 640, 24px from 640, 32px from 1024. Breakpoints: 640, 768, 1024 and 1280px. Content, not a device name, determines changes. Verify 360, 390, 768, 1024 and 1440px plus 200% zoom/reflow at 320 CSS px.

On desktop Explore lead uses 7/5 columns for art/story, followed by a 3-column event grid with alternating full-width programme rows when useful. Tablet uses 2 columns; mobile one column with compact date rail. Detail becomes two columns at 1024 with a sticky summary only if it does not obscure footer/actions. Mobile has a bottom booking action that respects safe area and never covers form fields or keyboard focus; it scrolls to the quantity/summary rather than confirming unseen choices. No horizontal overflow or tiny admin table on mobile.

## Navigation and authentication

Phase 6 owner amendment: ADR-008 replaces the original memory-only transport.
Refresh restores the fixed-lifetime HttpOnly cookie session using a safe GET;
protected routing waits for that result. Restoration failures offer a read retry.
Logout waits for server cookie deletion and visibly reports failure. The form
explains the 30-minute session/shared-device sign-out guidance. Earlier memory-only
wording below describes the original decision, not current behavior.

Authenticated header: Evently home link, Explore, My Bookings, Admin only when current principal is admin, user menu and sign out. Active link is conveyed in text/underline and `aria-current`. Mobile uses a compact menu with focus management. Route access redirects unauthenticated users to sign in; backend still enforces every protected request. Public sign-in/register pages may show original abstract artwork and static copy, never protected event listings.

Sign in/register use a compact editorial split layout on desktop and form-first layout on mobile. Persistent labels, autocomplete hints, password visibility control with state label, password policy before submit. Show field errors beneath inputs and an error summary when needed; focus first invalid field. Preserve email/name after failure, never expose passwords in URLs/logs. Successful registration returns a clear sign-in action; login then returns to a safe internal destination. Full refresh requires login under memory-only-token policy; explain this plainly if session expires. No fake OAuth buttons, forgot-password control or remember-me checkbox when unsupported.

## Explore and search

Show a real upcoming event as the lead, selected deterministically from API data; if none exist show an honest empty state, not a fictional hero event. Each item displays category, title, date/time with timezone, venue, exact INR price and availability label. Sold-out events remain discoverable with detail navigation and a "Sold out" label. Images complement, never contain essential text.

Source-verification correction (assessment page 2): every displayed event also has an explicit **Book** control that opens its quantity-selection booking flow. Disable that control for sold-out or started events, including when an event starts while the list is open. Keep a separate detail link available. Detail-only booking navigation does not fully express the assessment's per-event button requirement.

Search toolbar exposes name, venue, category, date-from/date-to and min/max price, with explicit Apply and Clear actions. Category choices derive from documented seed categories or real data, not inert decorations. Mobile filters open in a labelled drawer/dialog with focus trap/return, Apply and Clear; close with Escape and visible button. Applied filters are readable/removable, URL query state supports back navigation, and count reflects the returned dataset. Reject reversed ranges inline. Distinguish "No upcoming events" from "No events match these filters". Cancel stale search requests or ignore stale responses so an old result cannot overwrite the latest filter state.

## Event details, booking and confirmation

Details present title, original/local artwork, description, venue and explicit local date/time/timezone before the booking action. The ticket summary contains unit price, labelled integer quantity input with +/- controls, total preview and availability. Controls never permit below one; client limits improve UX but server validation remains authoritative. Exact decimal strings are formatted without floating-point arithmetic; previews may use integer paise/BigInt. Server total wins after confirmation.

The action reads "Book 2 tickets" with the visible total, never "Pay". Show pending text and disable duplicate submission. On 409 refresh event inventory and explain what changed without clearing quantity unnecessarily. On timeout/connection loss say the outcome is uncertain and link to My Bookings; do not auto-retry. At sold-out/start boundary disable booking and show reason, with server still enforcing eligibility.

Success shows a ticket-inspired receipt with booking reference, event, quantity, unit price snapshot, total, booking time and confirmed status. A perforated divider separates event from reference; all text remains in normal DOM reading order. Links return to My Bookings/Explore. Download, share, calendar and payment controls are absent until actually implemented.

## My Bookings

Group upcoming confirmed bookings separately from historical/started and cancelled entries. Each row includes event name/date/venue, quantity, snapshot total and explicit status. Current event metadata may differ from booking time; monetary history is fixed. Cancellation appears only for a confirmed booking strictly before start. Confirmation dialog names event and ticket count, explains seats will return and asks "Cancel booking"; default focus favors keeping the booking. Restore focus after close; announce success and update list only after API confirmation. If eligibility changed, refresh and explain. Empty state links to Explore; no fabricated purchase history.

## Administration

Admin uses a restrained workspace header, actual event list (`scope=all`) and clear Create event action. Desktop table columns: code/name, date, venue/category, price, capacity/available and actions; mobile becomes a labelled stacked list. No synthetic revenue/counter cards. Search/filter controls must perform real work.

Create/edit forms mirror the API. Date-time input includes explicit timezone context and preview of the transmitted instant; never silently append Z to a local value. Create labels available seats as initial capacity; edit has no freeform seat mutation. Add seats is a separate small dialog explaining that both capacity and availability increase. Price edit explains existing bookings keep original prices. Time edit is disabled/explained when confirmed bookings exist but server 409 remains supported. Delete confirmation explains history protection; on EVENT_HAS_BOOKINGS keep the row and show why deletion was denied. Pending/failed updates retain input and never claim success before commit.

## Shared state language and accessibility

| State | Visible behavior and accessibility |
|---|---|
| Loading | Stable skeleton proportions plus short loading text; region aria-busy; no flashing fake data |
| Empty catalogue | Honest explanation and return/clear-filter action appropriate to context |
| Field validation | Label-linked error with aria-describedby/aria-invalid; focus first issue |
| Network failure | Preserve input, offer safe read retry; mutations use uncertain-outcome guidance |
| 401 | Clear token/principal, announce expiry and redirect safely to sign in |
| 403/404 | Plain explanation, accessible heading and valid navigation back |
| Business conflict | Specific recovery copy, refresh affected server data; no raw error objects |
| Success | Persistent in-page confirmation with polite live announcement; do not rely on a fleeting toast |

Target WCAG 2.2 AA practices: semantic landmarks, ordered headings, skip link, keyboard operation, visible focus, meaningful links, labels for all controls, dialog Escape/focus return, no color-only meaning. Normal text contrast >=4.5:1; large text >=3:1; essential nontext controls/focus >=3:1 against adjacent backgrounds. Focus must not be hidden by sticky elements. Screen readers hear totals, status and validation updates without repeated noisy announcements. Respect reduced motion: transitions normally 120–180ms for state changes only, no parallax/auto-carousel/confetti. Logical tab order follows visual order. Verify browser text zoom and long names/error messages, not just ideal sample content.

## Asset provenance and external references

Prefer original geometric category artwork built for Evently and clearly fictional seed events. If photography is used, use owner-created or individually licensed assets with source URL, author, license, retrieval date and local filename recorded at implementation time. Retain required attribution/license files. Generated art requires preserving the generation session and checking that it does not imitate a specific brand. No asset has been selected/generated in Phase 0. Do not use broken remote images, embedded secrets or fake speaker affiliations.

References inspected on 11 December 2026 at documentation/license level only:

- [Awesome DESIGN.md](https://github.com/VoltAgent/awesome-design-md) is a collection of design-system analyses; [repository license](https://github.com/VoltAgent/awesome-design-md/blob/main/LICENSE) is MIT. It can be read without installing anything. Its suggested copying of brand design documents is inappropriate for this originality requirement; none was imported.
- [UI UX Pro Max](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) documents design-system guidance, style/color/typography searches and framework/UX advice; [repository license](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/blob/main/LICENSE) is MIT. Its documented installation paths include a global npm CLI and agent/plugin integrations; the search script requires Python 3. No CLI, skill or script was installed/executed. A future use would require owner approval, reviewed pinned revision and AI history capture. Repository licensing does not establish rights for every referenced brand/image.

## Visual acceptance gate

Pass only after all customer/admin operations work against the real API; the date rail/editorial hierarchy/ticket motif remain cohesive; every control works; empty/error/pending/conflict states are demonstrated; layouts pass target widths/zoom; keyboard-only booking/cancel/admin paths work; focus and announcements are checked; text/control contrast is verified; asset provenance is recorded. Screenshots must come from the working app, with no credentials or private user data. Record failures honestly and fix them before calling the design complete.

## Phase 5 implementation and asset record

Final Phase 5B polish adds server-derived capacity/confirmed/available counts and a restrained occupancy meter, seating-mode badges, last-seat/ticket text and mode-specific catalogue actions. Film, jazz, open-air and listening prints extend the original inline SVG set to seven compositions; no external asset/tool was used. The same event keeps its print between list and detail. Maps expose configured row/column dimensions and film screen orientation; mobile detail art is shorter. Seat colors still have text/tick/cross counterparts. Actual new browser evidence lives under `screenshots/phase-5b-polish/`.

Phase 5B adds an original stage line, numbered rows with a centre aisle, 44px native seat buttons, text/tick/cross state legends and exact seat summaries. It reuses the paper/coral/ink palette and ticket receipt; no cinema/theatre branding or implementation was copied. Wide maps scroll within a labelled keyboard-focusable region; page reflow remains bounded. Selection never claims a hold. Open/focus/conflict reads refresh server state, identify lost selected labels and permit deliberate alternatives. Main whitespace is tighter and repeated programme-row artwork is removed while the lead artwork remains. The existing SVG asset provenance is unchanged. Desktop/mobile rendered captures live under `screenshots/phase-5b/`; Phase 5 captures are preserved.

Implemented 12 December 2026: paper/ink/coral tokens, Georgia editorial headings, asymmetric upcoming lead, compact programme rows/date rails, perforated ticket receipts and a practical administrator table that becomes labelled mobile rows. There are no fabricated marketplace statistics. Artwork is three original geometric compositions authored for Evently in `frontend/src/components/Artwork.tsx` (orbit, arch and star); it is inline SVG, decorative, contains no essential event details and is included as original project source. No third-party asset license was introduced. System fonts are locally available fallbacks; no photography, stock assets, downloaded icons, remote fonts, template application code or image-generation tool was used. The two approved design repositories were consulted as guidance only; nothing was installed or copied.

Screenshots in `screenshots/phase-5/` show fictional development records written through the real API. Desktop, tablet and mobile renders were visually inspected. Real Edge checks exercise six widths (320–1440 CSS px), modal focus/Escape/return, menu/skip navigation, primary 44px controls, readable reflow with maximum-length unbroken metadata and ticket focus above the safe-area mobile shortcut. A browser-clock start transition disables booking while the page remains open. Visible Explore text/control samples measured at least 5.21:1; control-border token calculations remain above 3:1. Reduced-motion preference is checked. This is focused browser evidence, not a full WCAG certification, screen-reader/device matrix or an OS-level 200% zoom audit. Actual results and limitations are in `docs/test-report.md`.
