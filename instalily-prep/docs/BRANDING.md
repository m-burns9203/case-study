# Branding notes — sampled from partselect.com via Chrome DevTools (2026-06-13)

Do NOT copy PartSelect's logo or any trademarked images. Build a similarly styled but distinct wordmark for "PartSelect Assistant".

## Colors (verified from the live site)

- Primary teal: `#337778` (nav links, brand accents)
- Dark teal / hover: `#245556` (derived — ~80% of primary)
- Yellow accent: `#f3c04c` (primary CTA buttons)
- Yellow hover: `#d9a52f` (derived)
- Background: `#ffffff`
- Section background: `#f2f2f2`
- Body text: `#121212`
- Muted text: `#5a5a5a` (derived)
- Border / divider: `#dddddd`

## Typography

- Display / heading font: PartSelect uses `EGPRoboto` (licensed Roboto cut). Use plain `Roboto` from Google Fonts as the public fallback.
- Body font: same — `Roboto` 400 weight.
- Heading weight: `700`. Primary button weight: `600`.
- Monospace (for part numbers): `JetBrains Mono` (kept from initial spec).

## Voice / tone (read 2–3 product pages and a help article)

- Pronoun: ____ ("we" vs "PartSelect")
- Formality: ____ (formal / friendly-professional / casual)
- Common phrases: ____ ("Ships today", "365-day returns", "Official OEM part")
- Safety phrasing for repair: ____

## UI patterns to mirror

- Card style: rounded corners radius `___px`, drop shadow `____`
- Button style: solid fill primary, outline secondary
- Pill/badge style for stock + difficulty
- Hero/section header layout

## Apply to the chat UI

- Chat header bar: primary teal background, white wordmark, refrigerator + dishwasher icons
- Assistant message bubble: off-white background, primary border accent on left
- User message bubble: light teal background
- Suggested-prompt chips on empty state: pill-shaped, primary teal border
- Status chips during streaming: small, gray, italic ("Checking compatibility…")
- Product cards: white background, rounded, drop shadow, image left or top, price prominent
- Compatibility badge:
  - ✓ "Fits {model}" — green
  - ✗ "Not compatible with {model}" — red
  - "Compatibility unknown — verify your model" — gray
- Add-to-cart button: yellow accent, dark text
- Cart drawer: slides from the right, primary teal header bar

## CSS variables to define

```css
:root {
  --ps-primary: #______;
  --ps-primary-dark: #______;
  --ps-accent: #______;
  --ps-bg: #______;
  --ps-text: #______;
  --ps-text-muted: #______;
  --ps-border: #______;
  --ps-success: #16a34a;
  --ps-danger: #dc2626;
  --ps-radius: 12px;
  --ps-shadow: 0 1px 3px rgba(0,0,0,0.08), 0 1px 2px rgba(0,0,0,0.04);
}
```
