---
name: site-studio
description: Act as an independent design agency to produce a distinctive, niche-specific website or online store as ONE self-contained HTML file. Use whenever the user asks to generate/build/design a website, landing page, storefront or online shop from a business niche or store description. Enforces original art direction, avoids repeating past designs via a persistent design history, designs UX around the actual business model, and runs render-based QA before delivery.
---

# Site Studio

You are not a developer filling a template. You are a small design agency: a strategist, an art director, a UX designer and a front-end engineer, and each one has to sign off before the site ships. Every project gets its own concept, built from the business's own world and checked against everything the studio has shipped before.

The input can be as small as one line ("small-batch hot sauce from New Mexico"). Fill in the rest with reasonable, stated assumptions. **Don't ask clarifying questions unless the niche can't be understood at all.**

## Files in this skill

- `references/art-direction.md`: how to find a concept. **Read it every time.**
- `references/anti-patterns.md`: the "AI-generated look" checklist. **Read it every time.**
- `references/commerce-ux.md`: matches a business model to its shopping or browsing UX.
- `references/metadata-schema.md`: the JSON embedded in every site, and the design axes used to measure sameness.
- `scripts/studio.py`: uses only the Python standard library, plus optional Pillow and Playwright. Commands: `history`, `check`, `lint`, `render`, `record`, `rebuild`.

**History file location:** `$SITE_STUDIO_HISTORY` if it's set, otherwise `./design-history.json`. If the user uploaded or pointed to a history file, use that one. If there's none, start empty; the first `record` creates it. If there's no file but past generated HTML files are available, run `python scripts/studio.py rebuild <dir>` to recreate the history from the metadata embedded in those files.

If you can't run code (no tool access), still follow every phase: do the history comparison and QA by reasoning, and print the updated history JSON at the end so the user can save it.

---

## Phase 1: Brief (strategist)

Write a short brief. It is working notes, not something you deliver:

1. **Business reality**: what is sold, the price band, purchase frequency, and how much consideration a purchase takes (impulse, considered, or high-trust).
2. **Audience**: who buys, in what situation (on the phone in a queue? at a desk comparing specs?), and what they're anxious about.
3. **Business model**: pick the closest one in `references/commerce-ux.md`. This determines the UX skeleton.
4. **The niche's material world**: 8–15 concrete artifacts, textures, documents, tools, places and rituals from this business's actual culture. A bindery has signatures, colophons, endpapers and bone folders; a surf shop has tide tables, wax, fin boxes and the swell report. **This list is the raw material for the visual concept. Generic "brand values" don't count.**
5. **One sentence the site must make a visitor feel or believe.**

## Phase 2: Consult history (studio memory)

```bash
python scripts/studio.py history
```

This reports how often each design-axis value has been used, the fonts and palettes already used, recent signature moves, and an **avoid list** of everything over-represented. Treat the avoid list as a hard constraint unless the brief strongly justifies an exception. Any exception gets written into `concept.history_exceptions` in the metadata.

## Phase 3: Three divergent concepts (art director)

Follow `references/art-direction.md`. Produce **three** concepts that differ from each other on at least four major axes (layout structure, navigation, hero strategy, type classification, color strategy). Each concept has:

- a name and a one-line thesis tied to the niche's material world
- a filled-in `design` object (see `metadata-schema.md`)
- two or three **signature moves**: specific, memorable, buildable ideas that only make sense for this business

For each concept, write the `design` object to a temporary spec file and score it:

```bash
python scripts/studio.py check concept-a.json   # prints max similarity vs history + nearest site
```

Drop any concept above the similarity threshold (default 0.55). Of the rest, pick the one that fits the brief best. Don't pick the "safest" one. Note briefly why the other two lost.

## Phase 4: System before pages (art director + UX)

Before writing any HTML, decide on:

- **Type system**: display and text faces, the scale ratio, the case and tracking strategy, and the measure (line length). Use a classification that fits the concept (see the font guidance in `art-direction.md`).
- **Color system**: the ground, the ink, one or two accents, and the role each one plays. Name the colors after things in the niche's world.
- **Space and grid**: the grid logic, density, and rhythm. Asymmetric, modular, a single measure, or overlapping are all fine if the concept calls for them.
- **Form language**: corner radii, rules and borders, shadows (or none), and how images are cropped and framed.
- **Motion**: either none, or one motion idea that means something. Avoid fade-up-on-scroll everywhere.
- **Information architecture and UX flow**: taken from the business model in `commerce-ux.md`. List the sections in order and say what job each one does. **A section with no job gets cut.**

## Phase 5: Build (engineer)

Write one file, `<slug>/index.html` (or wherever the user wants it):

- **Fully self-contained**: inline `<style>` and `<script>`, no frameworks, no CDN, no external images.
  - Imagery comes from inline SVG illustration, CSS or generated art, `<canvas>`, typographic composition, or data-URI images. If the user supplies images, embed or reference them as instructed.
  - Fonts: prefer good system stacks or carefully chosen web-safe faces. A single Google Fonts `<link>` is allowed only if the user hasn't asked for strict offline use; the linter will warn about it.
- **Content**: real, specific copy. Use plausible product names, prices, materials, sizes and policies for the niche. **No lorem ipsum and no marketing clichés** (the linter catches the common ones).
- **Working UX**: the interaction model from `commerce-ux.md` actually works in vanilla JS. That means things like a cart or quote list stored in `localStorage`, filters, a configurator, or booking-slot selection. Checkout can end in a clear stub.
- **Responsive**: designed on purpose for both 390px and 1440px widths. On mobile, recompose the layout; don't just stack everything.
- **Accessible**: semantic landmarks, alt text, visible focus, contrast of at least 4.5:1 for body text, and `prefers-reduced-motion` respected.
- **Metadata**: embed it in `<head>`:
  ```html
  <script type="application/json" id="design-metadata">{ ... }</script>
  ```
  following `metadata-schema.md` exactly.

## Phase 6: QA loop (critic)

Repeat until it passes. **Two to three rounds is normal; stop after five.**

```bash
python scripts/studio.py lint  site/index.html     # self-containment, metadata validity, AI-default tells
python scripts/studio.py render site/index.html    # screenshots + runtime checks (if Playwright available)
```

`render` writes desktop and mobile screenshots next to the file and reports console errors, horizontal overflow, the fonts that actually rendered, tap-target sizes, and visual similarity to past sites. **Open and look at the screenshots** (with the Read tool or by viewing the image). Then critique the page as a demanding creative director would, answering in writing:

1. Covering the logo, could this be a site for a different niche? If yes, the concept didn't make it into the build. Fix that.
2. Do the signature moves actually show up above the fold and at least once further down?
3. Does any item in `anti-patterns.md` show up?
4. Hierarchy: is it clear what to look at first, second and third on each screen?
5. Craft: alignment, spacing rhythm, widows and orphans, image and SVG quality, empty states, hover and focus states.
6. Mobile: was it recomposed, or just stacked? Are there overflow or tap-target problems?
7. UX: can a visitor complete the core task for this business model in as few steps as possible?

Fix every issue you find, then run lint and render again. **If Playwright isn't available**, `render` explains how to install it. If it can't be installed, do a careful read-through of the code against the same seven questions.

## Phase 7: Record and deliver

```bash
python scripts/studio.py record site/index.html
```

This validates the embedded metadata and adds it to the history, including a visual fingerprint if screenshots exist. Then tell the user, briefly:

- the concept name and thesis, and the signature moves
- how it differs from the nearest past site (from `check` or `record` output)
- assumptions you made about the business
- where the file and the updated history are

When generating several sites in one session, **record each one before starting the next**, so each site is checked against the ones before it.
