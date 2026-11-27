# The "AI-generated website" look: avoid by default

Every item below is allowed **only** when the concept explicitly calls for it **and** the reason is written into `concept.history_exceptions` or `concept.rationale`. The linter flags many of them automatically.

## Layout

- Centered hero: big headline, gray subhead, two buttons (primary + ghost), and an image or blob on the right.
- The sequence hero → logo strip → 3 feature cards → alternating image/text rows → testimonials → pricing → FAQ → CTA band → 4-column footer.
- **Three equal cards with icon, heading and two lines of text.** This is the single most common tell.
- Every section inside the same `max-width: 1200px` container with the same vertical padding.
- Bento grid used as a default rather than because the content is modular.
- Stats band ("10k+ customers · 4.9★ · 24/7 support") with invented numbers.

## Visual

- Indigo/violet/purple gradients, mesh gradients and "aurora" blobs.
- Glassmorphism cards over gradient backgrounds.
- `border-radius: 12–24px` on everything, plus a soft drop shadow on everything.
- Emoji or generic line icons standing in for imagery.
- Inter/Poppins/Montserrat/Roboto as the only typeface, at default weights with no typographic hierarchy.
- Pill-shaped "badge" above the hero headline ("✨ New collection").
- Gray-on-white body copy with weak contrast.
- Placeholder product images as identical gray boxes or unrelated stock-photo URLs.

## Motion

- Fade-up-on-scroll applied to every element.
- Hover lift (`translateY(-4px)` + bigger shadow) on every card.
- Infinite logo marquee with no purpose.

## Copy (linter catches these)

- "Elevate your…", "Unlock…", "Discover the…", "Experience the…", "Seamless", "Crafted with passion", "Your journey starts here", "Look no further", "In today's fast-paced world", "Revolutionize", "Unleash", "Designed for you", "Take your X to the next level", "Where quality meets…", "the perfect blend of".
- Three fake testimonials with first-name-plus-initial and five stars.
- "Free shipping on orders over $50" banners on businesses where shipping isn't the main point.
- Generic value props: "Quality · Sustainability · Community".

## UX

- Using the same e-commerce flow (grid → product modal → cart drawer) for every business, whatever its model.
- Hamburger menus on desktop.
- "Add to cart" on things people actually buy by booking, quoting, subscribing or visiting.
- Filters for a catalogue of six products.
- Newsletter popups.

## What to do instead

- Build structure from the niche's material world (see `art-direction.md`).
- Vary the container: full-bleed, offset, narrow measure, overlapping.
- Build hierarchy with type size, weight, case and space before reaching for boxes and shadows.
- Write specific copy about real details: materials, process, people, numbers that could be true, constraints, opinions.
- Draw the imagery: SVG illustration, diagrams, typographic composition, generative patterns, CSS art.
