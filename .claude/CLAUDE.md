# Rhema Ambositra Web Radio

Website for Rhema Ambositra, a Malagasy church, built on Odoo 18 Community. 
Core feature is a web radio / live streaming player, alongside standard 
church website content (schedule, sermons, donations, community info, bible).nice

## Stack
- Odoo 18.0 Community
- Website module (Odoo's website builder, not a separate frontend framework)
- Theme: `theme_notes` (Notes & Play)
- QWeb templates for custom snippets/pages
- PostgreSQL 16.14
- Languages: English (primary), French, Malagasy

### Theme
- Base theme: `theme_notes_play` (Notes & Play)
- Custom snippets (radio player, testimonies, bible reader) should extend/match 
  this theme's existing style conventions (spacing, card patterns, button styles) 
  rather than reinventing them — check the theme's own SCSS/templates before 
  writing custom CSS
- Override theme variables via SCSS rather than inline styles where possible, 
  so the color palette (see Colors above) stays consistent if the theme updates

## Structure
- Native Odoo core addons: `/home/moria/Documents/pops/instance/18/core/` (read-only reference, never edit)
- `addons/rm_radio/models/` — custom models (e.g. radio schedule, programs, hosts)
- `addons/rm_radio/views/` — backend views for managing radio content
- `addons/rm_radio/static/src/` — JS/CSS for the player widget and custom snippets
- `addons/rm_radio/static/src/js/radio_player.js` — the streaming player component
- `addons/rm_radio/data/website_snippets.xml` — custom website builder snippets
- `addons/rm_radio/security/ir.model.access.csv` — access rights (required for every new model)
- `addons/rm_radio/i18n/` — translation files (mg.po, fr.po, en.po)

## Conventions
- All custom modules must be prefixed `rm_` (e.g. `rm_base` for base/shared 
  customizations, `rm_product` for a module inheriting/extending `product`, 
  `rm_radio` for the web radio module). Never create a module without this prefix.
- Module naming should reflect what it inherits/extends where applicable: 
  `rm_<related_odoo_module>` for inheritance-focused modules, `rm_<feature_name>` 
  for standalone feature modules (e.g. `rm_radio`, `rm_donations`)
- All custom models use `_inherit` to extend existing Odoo models where possible; 
  new models only for radio-specific data (e.g. `radio.program`, `radio.schedule`)
- Every new model needs a line in `ir.model.access.csv` before it'll work at all
- New fields on existing models go in a dedicated file, e.g. `models/res_partner.py`, 
  not scattered across the module
- Radio player is a standalone JS widget injected via a website snippet — no page 
  reload should interrupt playback across page navigation if possible
- All user-facing strings must go through Odoo's translation system (`_()` in Python, 
  `t-esc`/`t-out` with translatable attrs in QWeb) — Malagasy is the default 
  language, not an afterthought
- Compute methods always specify exact `@api.depends` field paths

### Comments
- Do not over-comment. Comments should be concise and explicit, not restating 
  what the code already says.
- Prefer docstrings for explaining what a method does, not inline comments.
- Inline comments (in the middle of code) only when necessary — e.g. to explain 
  a non-obvious business rule or workaround — and no more than 1–2 lines when used.

## Boundaries
- Never edit core Odoo or Enterprise module code directly — inherit only
- Don't hardcode the stream URL in templates — store it in a config/system 
  parameter so it can change without a deploy
- Don't touch payment/donation flow (`payment.transaction` related code) without 
  explicit review — this touches real money

### Colors
- Primary/brand: `#F39C12` (orange) — buttons, active nav, icons, accents
- Primary gradient (radio player art, hero overlays): `#F39C12` → `#f59e0b` → `#ea580c`
- Dark text / dark surfaces: `#1A1A2E` (also the footer background)
- Secondary/muted text: `#6B6B7B`
- Page background gradient: `#FFF7ED` → `#FFFBEB` → `#FEFCE8` (soft warm cream, diagonal)
- Card/surface background: `#fff`
- Input background: `#F9F9F9`
- Soft accent backgrounds (info boxes, callouts): `#FFF5E6`, `#FFECD1`
- Borders: `rgba(0,0,0,.08)` to `rgba(0,0,0,.15)` depending on emphasis
- Focus ring: `rgba(243,156,18,.18)` (orange, low opacity)

### Typography
- Font stack: `-apple-system, "Segoe UI", system-ui, Roboto, Helvetica, Arial, sans-serif`
  (system fonts, no custom webfont)
- Headings: 600 weight, tight letter-spacing on hero (`-0.01em`)
- Body text: 17–18px base, line-height ~1.55–1.65
- All primary UI copy is in Malagasy — write new copy in Malagasy first, 
  French/English are secondary translations

### Design source
- Custom snippets should still follow Odoo's website builder conventions so the 
  client can drag/drop edit sections in the backend
- Exported Desgin Source from Claude Design `/home/moria/Documents/pops/instance/18/rhema_mada/assets/Rheme_Mada.zip`
- Images `/home/moria/Documents/pops/instance/18/rhema_mada/assets/Rheme_Mada/assets`

## Workflow
- **Bump the module version in `__manifest__.py` whenever a module is modified** 
  (bugfix/data/view/model changes) — don't forget this, it's easy to skip and it 
  affects whether `-u` picks up changes reliably in some deployment setups

## Notes
- Church audience likely includes low-bandwidth mobile users in Madagascar — 
  keep player and pages lightweight, avoid unnecessary heavy assets
- Consider offline-friendly fallback messaging if stream is down