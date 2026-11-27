# Business model → UX

Pick the closest model, or combine two and say so. The model decides the **UX skeleton**: what the primary action is, what information the visitor needs before they act, and what interaction carries them through. The art direction then dresses that skeleton.

| Model | Examples | Primary action | Visitor needs first | Interaction core | Avoid |
|---|---|---|---|---|---|
| **Single hero product** | one gadget, one skincare item | buy this one thing | proof it works, how it's used, variants | long-form product story with a persistent buy bar; variant picker; comparison to alternatives | catalogue grids, filters |
| **Small curated range (≤15)** | ceramics studio, hot sauce brand | browse all, add several | personality, material/process, what's different | everything visible at once (index, plates, shelf); quick add; stash/cart drawer | pagination, filters |
| **Large catalogue** | hardware, parts, books, plants | find a specific thing | search, facets, availability | search-first header, faceted filters, dense list/table view toggle, compare | story-heavy homepages |
| **Configurable / made-to-order** | custom furniture, bikes, rings | configure then order/quote | options, live price, lead time | step configurator with live preview (SVG/canvas), summary sheet | static product pages |
| **Consumable / subscription** | coffee, pet food, razors | subscribe | cadence, quantity, flexibility, taste match | plan builder (quantity × frequency), taste/needs quiz, pause/skip promise | one-off cart as the only path |
| **Food / menu ordering** | bakery, restaurant, meal prep | order for pickup/delivery | today's menu, times, location | menu board with sections, item modifiers, pickup slot picker, order summary | product detail pages |
| **Booking / service** | salon, studio, workshop, tours | book a slot | what's included, price, availability, who | service list → calendar/slot picker → details; staff/session cards | cart, "add to cart" |
| **High-trust / high-ticket** | jewellery, art, real estate, B2B gear | enquire / consult | credibility, provenance, process, people | enquiry form with context, appointment request, detailed specimen pages | impulse CTAs, discount banners |
| **Drop / limited release** | streetwear, sneakers, small-batch | buy before sold out | release time, stock, what's in the drop | countdown, stock counters, waitlist, archive of past drops | evergreen catalogue framing |
| **Local / visit-driven** | bookstore, nursery, café | visit / call | hours, location, what's in now | open/closed state, map/directions, "this week" board, events | online checkout as main CTA |
| **Gift-led** | flowers, hampers, stationery | choose gift + deliver | occasion, recipient, delivery date, message | gift finder (occasion × budget × recipient), card message, delivery date picker | generic browse-only |
| **Wholesale / B2B** | suppliers, manufacturers | request pricing / order in bulk | MOQ, specs, certifications, lead time | spec tables, downloadable-style sheets, quote basket, tiered pricing | consumer-style lifestyle copy |
| **Content-led commerce** | recipe brand, outdoor guides | read → buy featured items | the content itself | articles/guides with shoppable inline items | product grid as homepage |
| **Portfolio / showcase** | designer, photographer, maker | commission / contact | the work, process, how to hire | work index, case pages, commission form | shop chrome |

## Implementation notes (vanilla JS, single file)

- Keep state in a small store object and save it to `localStorage` under a slug-specific key.
- Write all product and service data as a JS array or object in the page. Render from data so filters and configurators actually work.
- Checkout, payment and booking can end in a confirmation state ("Order #A-1042 received, we'll email you"). Make it clear this is a prototype if that matters.
- Cart and quote UI should match the concept. A ledger site gets a "tally". A seed shop gets a "seed tin". A bakery gets a "box" with a visual count.
- Empty, loading, error and sold-out states all need to be designed.
