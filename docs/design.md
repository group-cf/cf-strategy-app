# Design notes: Nova SBE look

Inspected 27 Nov 2026 on novasbe.pt (public pages), moodle.novasbe.pt (home page) and
netpa.novasbe.pt (login page). ai.novasbe.pt only shows a Microsoft sign-in, so only its
background was visible. Values below were read from each site's computed styles.

| Element | What Nova SBE uses | Where seen |
|---|---|---|
| Headings | **Playfair Display**, bold serif, near-black | novasbe.pt (h1 44 px), Moodle (h1), ai.novasbe.pt background |
| Body text | **Inter** (Moodle), Open Sans (novasbe.pt), Montserrat (NetPA): plain sans-serif | all |
| Text colour | near-black `#212529` / `#1b1b1b`, secondary grey `#4b4b4b` | novasbe.pt, NetPA, Moodle |
| Primary | **black** (`--primary: #000` on Moodle); black navigation bar and footer | Moodle, NetPA |
| Accent | **Nova red `#ED1B34`**: 60 × 8 px bar under page titles, logout button | novasbe.pt 404/title pattern, NetPA |
| Links | **Nova blue `#005BAA`** | novasbe.pt buttons, NetPA links |
| Surfaces | white pages, light grey `#f2f2f2` panels, hairline borders `#dddddd` | NetPA, Moodle |
| Shapes | square corners, outlined rectangular buttons, lots of white space | NetPA login, novasbe.pt |
| Imagery | black line illustrations with red/blue touches | novasbe.pt, ai.novasbe.pt |

## How the app applies it

- Theme (`.streamlit/config.toml`): Inter body, Playfair Display headings, black primary,
  square corners, hairline borders.
- Layout: no sidebar. Title and result sentence, then a bordered control bar across the
  page, then the results, so inputs and outputs fit in one screenshot.
- Page title in Playfair with the red 60 × 8 px bar; small uppercase kicker line above it.
- Black footer band, as on Moodle and NetPA.
- Charts: strategy in Nova blue `#005BAA`, benchmark in Nova red `#ED1B34` (validated for
  colour-blind separation), our-strategy reference line dashed grey. Holdings: blue, red,
  green `#008300`, violet `#6250d6`, gold `#c98500` (validated order).
- **No Nova logo or wordmark.** The app is a student project; the footer says it is not an
  official Nova SBE page.
