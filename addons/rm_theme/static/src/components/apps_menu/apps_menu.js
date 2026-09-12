import { Component, useRef, useState } from "@odoo/owl";
import { NavBar } from "@web/webclient/navbar/navbar";
import { WebClient } from "@web/webclient/webclient";
import { registry } from "@web/core/registry";
import { patch } from "@web/core/utils/patch";
import { fuzzyLookup } from "@web/core/utils/search";
import { standardActionServiceProps } from "@web/webclient/actions/action_service";
import { useNavigation } from "@web/core/navigation/navigation";
import { useService } from "@web/core/utils/hooks";
import { useHotkey } from "@web/core/hotkeys/hotkey_hook";
import { _t } from "@web/core/l10n/translation";

export const HOME_MENU_TAG = "rm_theme.home_menu";

/**
 * Full-page home menu: a searchable, keyboard-navigable grid of every app the
 * user can see. Registered as a client action, so it is mounted by the action
 * manager like any other action - the navbar stays, breadcrumbs are cleared.
 *
 * `path` gives it the /odoo/home-menu URL. It round-trips on reload through the
 * ir.actions.client record in data/home_menu_action.xml, which carries the same
 * path. Note "home" cannot be used: action_service._loadAction checks the client
 * action registry before the server, and core already owns that key for its
 * browser-reload action.
 */
export class HomeMenu extends Component {
    static template = "rm_theme.HomeMenu";
    static props = { ...standardActionServiceProps };
    static path = "home-menu";
    static displayName = _t("Apps");

    setup() {
        this.menuService = useService("menu");
        this.state = useState({ query: "" });
        this.searchRef = useRef("search");
        this.gridRef = useRef("grid");

        useNavigation(this.gridRef, {
            // Keep the caret in the search box so the user can keep typing
            // while the highlight moves through the grid.
            virtualFocus: true,
            shouldFocusChildInput: false,
            itemsSelector: ":scope .rm_home_menu_app",
            // Overrides the default, which would focus the first app instead.
            onEnabled: () => this.searchRef.el?.focus(),
            // The grid unmounts when a search matches nothing; without this the
            // navigator would yank focus out of the search box mid-typing.
            focusInitialElementOnDisabled: () => false,
            // Only these reach the navigator while the caret is in the search
            // box: core hardcodes allowedInEditableHotkeys to
            // arrowup/arrowdown/enter/tab/shift+tab. Left/Right stay with the
            // text caret, and Tab (core's default) steps one cell at a time.
            hotkeys: {
                arrowdown: (index, items) => this.moveHighlight(index, items, this.columnCount),
                arrowup: (index, items) => this.moveHighlight(index, items, -this.columnCount),
            },
        });

        // There is no panel to dismiss any more, so Escape clears the search.
        useHotkey("escape", () => this.clearQuery(), { bypassEditableProtection: true });
    }

    /**
     * Apps matching the current query, each paired with its resolved icon.
     * The original app object is kept by reference: menuService.getCurrentApp()
     * is compared by identity, so a copy would break the active highlight.
     */
    get displayedApps() {
        const apps = this.menuService.getApps();
        const query = this.state.query.trim();
        const matches = query ? fuzzyLookup(query, apps, (app) => app.name) : apps;
        return matches.map((app) => ({ app, icon: this.getAppIcon(app) }));
    }

    get searchPlaceholder() {
        return _t("Search apps...");
    }

    get emptyMessage() {
        return _t("No apps found.");
    }

    /**
     * Reuse core's URL builder rather than restating the /odoo/<path> scheme
     * here. It does not touch `this`, so calling it off the prototype is safe
     * and keeps this module correct if core changes the scheme.
     */
    getAppHref(app) {
        return NavBar.prototype.getMenuItemHref(app);
    }

    /** Columns the responsive grid currently renders, per the CSS breakpoints. */
    get columnCount() {
        const grid = this.gridRef.el;
        if (!grid) {
            return 1;
        }
        const columns = getComputedStyle(grid).gridTemplateColumns.split(" ").filter(Boolean);
        return columns.length || 1;
    }

    /**
     * Resolve what to draw for an app, covering every shape the server can send.
     *
     * `webIconData` is ALREADY a usable src: web/models/ir_ui_menu.py either
     * prefixes the payload with "data:<mimetype>;base64," or substitutes the
     * default icon URL, so it must not be prefixed again here. A two-part
     * "module,path" web_icon is resolved to binary server-side on write, so the
     * string branch below only fires if that attachment is missing.
     */
    getAppIcon(app) {
        if (app.webIconData) {
            return { type: "image", src: app.webIconData };
        }
        const parts = (app.webIcon || "").split(",").map((part) => part.trim());
        if (parts.length === 3 && parts[0]) {
            const [iconClass, color, backgroundColor] = parts;
            return { type: "font", iconClass, color, backgroundColor };
        }
        if (parts.length === 2 && parts[0] && parts[1]) {
            return { type: "image", src: `/${parts[0]}/${parts[1]}` };
        }
        return { type: "letter", letter: (app.name || "?").trim().charAt(0).toUpperCase() };
    }

    moveHighlight(index, items, offset) {
        if (!items.length) {
            return;
        }
        const from = index < 0 ? 0 : index;
        const target = Math.max(0, Math.min(items.length - 1, from + offset));
        items[target]?.focus();
    }

    clearQuery() {
        this.state.query = "";
        this.searchRef.el?.focus();
    }

    onAppSelected(app) {
        this.menuService.selectMenu(app);
    }
}

registry.category("actions").add(HOME_MENU_TAG, HomeMenu);

patch(NavBar.prototype, {
    openHomeMenu() {
        return this.actionService.doAction(HOME_MENU_TAG, { clearBreadcrumbs: true });
    },
});

patch(WebClient.prototype, {
    /**
     * Land on the home menu instead of auto-opening the first app when /odoo is
     * loaded with no action in the URL.
     */
    _loadDefaultApp() {
        return this.actionService.doAction(HOME_MENU_TAG, { clearBreadcrumbs: true });
    },
});
