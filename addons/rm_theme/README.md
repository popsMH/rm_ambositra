# rm_theme — Backend Home Menu

Replaces the default apps dropdown in the Odoo 18 Community backend navbar with
an Enterprise-style home menu: a full-page, searchable, keyboard-navigable grid
of every app the user can see, which is also the landing view at `/odoo`.

Built from scratch against the public `web` module APIs. No `web_enterprise`
(OPL-1) code is copied or reproduced. Licensed LGPL-3.

## Behaviour

- Clicking the navbar apps toggler opens the home menu, replacing the current
  action (`clearBreadcrumbs: true`). The navbar itself stays visible.
- Loading `/odoo` with no action in the URL lands on the home menu instead of
  auto-opening the first app.
- The URL is `/odoo/home-menu`, and reloading it restores the home menu.
- Each cell renders the app icon and name, handling every icon shape the server
  can send (see *Icon handling*).
- The search box filters apps as you type using core's `fuzzyLookup` scorer, and
  is autofocused when the page opens.
- Keyboard: `↑`/`↓` move a full row, `Tab`/`Shift+Tab` move one cell, `Enter`
  opens the highlighted app, `Escape` clears the search. The caret stays in the
  search box throughout (`virtualFocus`), so you can keep typing while the
  highlight moves — which also means `←`/`→` move the text caret, not the
  highlight: core hardcodes `allowedInEditableHotkeys` to
  `arrowup/arrowdown/enter/tab/shift+tab`, and nothing else reaches the
  navigator while an input has focus.
- Activating an app calls `menuService.selectMenu(app)`. No URL is constructed by
  this module; each cell's `href` comes from core's own `getMenuItemHref`.
- Grid is 6 columns, 4 below `lg`, 3 below `md`.

## How it hooks into core

| Concern | Mechanism |
| --- | --- |
| Page | `HomeMenu`, a component client action tagged `rm_theme.home_menu` |
| Navbar button | `t-inherit="web.NavBar.AppsMenu"`, `t-inherit-mode="extension"` |
| Replaced node | only `//Dropdown` inside that sub-template |
| Opening it | `patch(NavBar.prototype)` → `actionService.doAction(tag)` |
| `/odoo` landing | `patch(WebClient.prototype, { _loadDefaultApp })` |
| URL round-trip | `static path = "home-menu"` + the `ir.actions.client` record |
| Menu data | `menuService.getApps()` |
| Keyboard | `useNavigation` from `@web/core/navigation/navigation` |

The template inheritance target is **`web.NavBar.AppsMenu`**, not `web.NavBar`.
In Odoo 18 the apps dropdown lives in that separate `t-call`ed sub-template, so
an xpath against `web.NavBar` would match nothing. Only the `<Dropdown>` node is
replaced; the `o_navbar_apps_menu` wrapper, its `t-if="!isScopedApp"` guard, and
the `env.isSmall` branch (core's mobile burger sidebar) are left intact.

`_loadDefaultApp` is the documented "if no action => falls back to the default
app" hook in `WebClient`. Overriding it is what makes `/odoo` land here rather
than on the first app in the menu.

### Why the path is `home-menu` and not `home`

`action_service._loadAction` checks the **client action registry before the
server**. Core already registers a `home` action (a full browser reload to `/`),
so a `path` of `home` would be shadowed by it and cause a reload loop. Paths are
also globally unique and validated against `[a-z][a-z0-9_-]*`.

## Icon handling

`webIconData` arriving from the server **is already a usable `src`** — do not
prepend a `data:` prefix. Per `web/models/ir_ui_menu.py::load_web_menus`:

| Server-side state | What the client receives |
| --- | --- |
| `web_icon_data` attachment exists | `webIconData` = `"data:<mimetype>;base64,…"` |
| `web_icon` is `"fa-icon,color,background"` | `webIconData` falsy, `webIcon` = the 3-part string |
| neither | `webIconData` = `"/web/static/img/default_icon_app.png"` (a plain URL) |

A `"module,static/description/icon.png"` `web_icon` is resolved to a binary
attachment **server-side on write** (`_compute_web_icon_data` only calls
`_read_image` when the value splits into exactly 2 parts), so it never reaches
the client as a string to render. `getAppIcon()` still handles that shape as a
defensive fallback for a missing attachment, and falls back to a brand-coloured
first-letter tile when an app has no usable icon at all.

## Notes

- Every `t-foreach` is keyed on the menu `id`, never `xmlid` — manually created
  menus have an empty `xmlid`, and duplicate blank keys break rendering.
- All styles are scoped under `.rm_home_menu` / `.rm_apps_toggle`.
- The page background uses the warm cream gradient from `.claude/CLAUDE.md`, not
  Enterprise's lavender. It is one `linear-gradient` in `apps_menu.scss`.
- The navbar keeps its brand colour on the home menu rather than going
  transparent, so the systray stays legible against the light background.
- Brand variables live in `static/src/scss/primary_variables.scss` and **must** be
  prepended to `web._assets_primary_variables`; see the comments in that file.
