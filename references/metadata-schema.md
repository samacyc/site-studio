# Design metadata schema

Every site embeds this object in `<head>`:

```html
<script type="application/json" id="design-metadata">{ ... }</script>
```

`studio.py` reads it to build the history and measure similarity. Use the **controlled vocabulary values** below where they fit, so different sites can be compared. You may coin a new value when nothing fits (use kebab-case). Free-text fields explain the reasoning.

```json
{
  "schema": "site-studio/1",
  "id": "2026-11-27-ember-and-brine",
  "created": "2026-11-27",
  "project": {
    "name": "Ember & Brine",
    "niche": "small-batch fermented hot sauce, New Mexico",
    "business_model": "small-curated-range",
    "audience": "food-curious 25-45, gift buyers, chili nerds",
    "assumptions": ["ships US only", "6 sauces + 2 gift sets"]
  },
  "concept": {
    "name": "Field Lab Ledger",
    "thesis": "The site is a fermentation logbook: every sauce is a dated batch entry with pH, Scoville and days fermented.",
    "material_world": ["batch tags", "pH strips", "ristras", "fermentation crocks", "lab notebook grids"],
    "stance": "vernacular",
    "signature_moves": [
      "Each product is a ruled ledger row that expands into a full batch card",
      "Heat level drawn as a pH-strip color scale used as the filter",
      "Cart is a 'crate' that fills with bottle silhouettes"
    ],
    "rationale": "Customers distrust 'artisanal' fluff; showing process data builds credibility and fits the chili-nerd audience.",
    "rejected_concepts": ["Desert Poster Series (too close to 2026-11-20)", "Ristra Map"],
    "history_exceptions": []
  },
  "design": {
    "layout_structure": "index-list",
    "grid": "asymmetric-modular",
    "navigation": "side-index",
    "hero": "typographic-poster",
    "density": "dense",
    "type": {
      "display": "Big Shoulders",
      "text": "IBM Plex Mono",
      "classification": ["condensed-grotesk", "monospace"],
      "scale_ratio": 1.6,
      "case": "uppercase-display"
    },
    "color": {
      "strategy": "paper-ground-spot-color",
      "ground": "#EFE8D8",
      "ink": "#1D1A16",
      "accents": ["#C8361B", "#E5A11A"],
      "names": {"#C8361B": "chili skin", "#E5A11A": "turmeric brine"}
    },
    "shape": { "radius": "none", "borders": "hairline-rules", "shadows": "none" },
    "imagery": ["svg-illustration", "data-graphics"],
    "motion": ["none"],
    "interaction_model": ["expandable-rows", "visual-filter", "cart-drawer"],
    "sections": ["side-index", "poster-hero", "batch-ledger", "process-diagram", "heat-scale", "gift-crates", "visit-market", "footer-colophon"]
  },
  "qa": {
    "rounds": 3,
    "issues_fixed": ["mobile ledger overflow", "accent contrast on paper"],
    "lint_warnings_accepted": []
  }
}
```

## Controlled vocabulary (extend as needed)

- **business_model**: single-hero-product, small-curated-range, large-catalogue, configurable, subscription, menu-ordering, booking-service, high-trust, drop-release, local-visit, gift-led, wholesale-b2b, content-commerce, portfolio-showcase
- **stance**: editorial, swiss-informational, maximal-expressive, quiet-luxury, vernacular, brutalist, tactile-crafted, technical-instrument, retro-specific
- **layout_structure**: single-column-narrative, editorial-columns, asymmetric-modular, index-list, horizontal-band, split-fixed-scroll, spatial-canvas, poster-stack, dashboard, document-letter, timetable-board, catalogue-plates, bento, conventional-sections
- **grid**: symmetric-12, asymmetric-modular, single-measure, broken-overlap, swiss-baseline, freeform
- **navigation**: top-bar, side-index, overlay-index, bottom-dock, inline-toc, sticky-tabs, command-search, footer-only, none
- **hero**: typographic-poster, full-bleed-visual, product-as-hero, interactive-tool, editorial-lede, straight-to-catalogue, illustrated-scene, data-instrument, collage, split-hero, centered-cta
- **density**: sparse, balanced, dense
- **type.classification**: geometric-sans, neo-grotesk, humanist-sans, condensed-grotesk, wide-grotesk, transitional-serif, oldstyle-serif, didone, slab, monospace, script, blackletter, display-decorative, rounded
- **color.strategy**: monochrome-signal, duotone, dark-ground, paper-ground-spot-color, saturated-field, material-palette, high-contrast-print, pastel-system, gradient-led
- **shape.radius**: none, small, medium, large, pill, mixed. **borders**: none, hairline-rules, heavy-borders, outlined-boxes. **shadows**: none, soft, hard-offset
- **imagery**: svg-illustration, data-graphics, typographic, generative-pattern, css-art, canvas, photography, product-cutouts, none
- **motion**: none, scroll-reveal, parallax, marquee, cursor-reactive, kinetic-type, view-transitions, scroll-driven-scenes
- **interaction_model**: cart-drawer, cart-page, quote-basket, configurator, plan-builder, quiz-finder, slot-picker, menu-modifiers, faceted-filter, search-first, visual-filter, expandable-rows, countdown-waitlist, enquiry-form, map-explorer
- **sections**: free kebab-case labels in page order (compared as a sequence)

## Similarity weights (used by `studio.py check`)

| Axis | Weight |
|---|---|
| layout_structure | 3 |
| hero | 2.5 |
| navigation | 2 |
| type families (exact match) | 2.5 |
| type classification | 2 |
| color strategy | 2 |
| palette distance | 2 |
| stance | 2 |
| grid | 1.5 |
| interaction_model | 1.5 |
| imagery | 1 |
| shape | 1 |
| motion | 1 |
| density | 0.5 |
| section sequence | 1.5 |

Scores range from 0 to 1. The default rejection threshold is **0.55**; override it with `--threshold`.
