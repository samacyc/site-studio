# Site Studio: a Claude skill for distinctive single-file websites

Give Claude a niche. Site Studio runs a small design-agency process and returns one self-contained `index.html`:

**brief → check history → 3 divergent concepts → design system → build → render QA loop → record**

Every site carries its own design DNA as JSON (`<script id="design-metadata">`). A shared `design-history.json` stops the next site from repeating it.

## Install (2 minutes)

**Claude Code** (CLI, desktop, IDE):

```bash
# for you, in every project:
git clone https://github.com/samacyc/site-studio ~/.claude/skills/site-studio
# update later:
git -C ~/.claude/skills/site-studio pull
```

**claude.ai / Claude desktop app:** download the repo as a ZIP (**Code → Download ZIP**), then upload it in the Skills section of Settings. Code execution must be on.

**Optional (recommended), for render-based QA:**

```bash
pip install playwright pillow && python -m playwright install chromium
```

Without these, Claude falls back to reviewing the code itself.

## Use

```
/site-studio small-batch fermented hot sauce from New Mexico, ships US-wide
```

Plain language works too: "Build a store for a Kyoto-style knife sharpening service."

Batch mode (Claude Code, headless):

```bash
while read -r niche; do
  claude -p "Use the site-studio skill to build: $niche" --permission-mode acceptEdits
done < niches.txt
```

Sites are generated one after another, so each one is checked against all the earlier ones.

## Sharing history across the team

Divergence only works if everyone checks against the same history.

- **Recommended:** keep `design-history.json` in a shared git repo and set `export SITE_STUDIO_HISTORY=/path/to/shared/design-history.json`. Pull before generating; commit after.
- **claude.ai:** upload `design-history.json` at the start of the chat and download the updated one at the end.
- **Lost the file?** It can be rebuilt from the sites themselves, because each one embeds its metadata:
  `python scripts/studio.py rebuild ./all-generated-sites/`

## What's inside

| File | Role |
|---|---|
| `SKILL.md` | The 7-phase agency workflow Claude follows |
| `references/art-direction.md` | Deriving concepts from the niche's material world, type and color guidance |
| `references/anti-patterns.md` | The "AI website look" checklist |
| `references/commerce-ux.md` | 14 business models → the UX skeleton each one needs |
| `references/metadata-schema.md` | Embedded JSON schema, controlled vocabulary, similarity weights |
| `scripts/studio.py` | `history` · `check` · `lint` · `render` · `record` · `rebuild` (stdlib; Playwright/Pillow optional) |

## How sameness is measured

- **Design-axis similarity:** a weighted comparison of layout structure, hero, navigation, fonts, type classification, color strategy, palette distance (in CIELAB), stance, grid, interaction model, section sequence, and more. Concepts scoring ≥ 0.55 against any past site are rejected before any code is written.
- **Visual similarity:** a heuristic fingerprint of the rendered above-the-fold screenshot (layout luminance plus dominant colors), compared with past renders.
- **Avoid list:** axis values used in ≥ 25% of sites, or in any of the last 3, plus any font family already used.

## Tuning

- Stricter or looser: pass `--threshold 0.45` (stricter) or `--threshold 0.65` (looser) to `check` and `record`.
- House rules (brand constraints, required legal pages, a checkout provider): add a section at the end of `SKILL.md`.
- New clichés you keep seeing: add them to `CLICHES` in `studio.py` and to `anti-patterns.md`.
