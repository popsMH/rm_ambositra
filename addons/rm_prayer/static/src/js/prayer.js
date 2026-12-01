/** @odoo-module **/

import publicWidget from "@web/legacy/js/public/public_widget";
import { rpc } from "@web/core/network/rpc";
import { _t } from "@web/core/l10n/translation";

const HEART =
    '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" ' +
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
    '<path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/></svg>';

// Requests this browser already prayed along with, so a reload cannot count twice.
const STORAGE_KEY = "rm_prayer.prayed";

const Prayer = publicWidget.Widget.extend({
    selector: ".s_rhema_prayer",
    // What the wall injects would end up in the saved page arch otherwise.
    disabledInEditableMode: true,
    events: {
        "submit .o_rhema_pry_form": "_onFormSubmit",
        "click .o_rhema_pry_pray": "_onPrayClicked",
    },

    /**
     * @override
     */
    async start() {
        this.wallEl = this.el.querySelector(".o_rhema_pry_wall");
        this.formEl = this.el.querySelector(".o_rhema_pry_form");
        this.wording = this._readWording();
        this.prayed = this._readPrayed();
        await this._super(...arguments);
        await this._loadWall();
    },

    //--------------------------------------------------------------------------
    // Wall
    //--------------------------------------------------------------------------

    async _loadWall() {
        let data;
        try {
            data = await rpc("/vavaka/wall");
        } catch {
            this._renderMessage(_t("The prayer wall could not be loaded. Please try again later."));
            return;
        }
        if (!data.prayers.length) {
            this._renderMessage(_t("No prayer request has been shared yet."));
            return;
        }
        this.wallEl.replaceChildren(...data.prayers.map((prayer) => this._makeCard(prayer)));
    },

    _makeCard(prayer) {
        const card = document.createElement("div");
        card.className = "o_rhema_pry_item";
        card.dataset.prayerId = prayer.id;

        const head = document.createElement("div");
        head.className = "o_rhema_pry_item_head d-flex align-items-baseline";
        head.append(
            this._makeText("span", "o_rhema_pry_item_name", prayer.name),
            this._makeText("span", "o_rhema_pry_item_date ms-auto", prayer.date)
        );

        const button = document.createElement("button");
        button.type = "button";
        button.className = "o_rhema_pry_btn o_rhema_pry_btn_outline o_rhema_pry_pray";
        this._setPrayState(button, prayer.count, this.prayed.has(prayer.id));

        card.append(head, this._makeText("p", "o_rhema_pry_item_text", prayer.text), button);
        return card;
    },

    _setPrayState(button, count, prayed) {
        button.innerHTML = HEART;
        button.appendChild(this._makeText("span", "", prayed ? this.wording.prayed : this.wording.pray));
        if (count) {
            button.appendChild(this._makeText("span", "o_rhema_pry_count", String(count)));
        }
        button.dataset.count = count;
        button.disabled = prayed;
        button.classList.toggle("o_rhema_pry_prayed", prayed);
    },

    _renderMessage(message) {
        this.wallEl.replaceChildren(this._makeText("p", "o_rhema_pry_placeholder", message));
    },

    _makeText(tag, className, text) {
        const el = document.createElement(tag);
        el.className = className;
        el.textContent = text;
        return el;
    },

    _readWording() {
        const wording = { pray: _t("I prayed"), prayed: _t("Thank you for praying") };
        for (const el of this.el.querySelectorAll(".o_rhema_pry_wording [data-wording]")) {
            const text = el.textContent.trim();
            if (text) {
                wording[el.dataset.wording] = text;
            }
        }
        return wording;
    },

    _readPrayed() {
        try {
            return new Set(JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]"));
        } catch {
            return new Set();
        }
    },

    _rememberPrayed(id) {
        this.prayed.add(id);
        try {
            localStorage.setItem(STORAGE_KEY, JSON.stringify([...this.prayed]));
        } catch {
            // Private browsing may refuse storage; the count still went through.
        }
    },

    //--------------------------------------------------------------------------
    // Handlers
    //--------------------------------------------------------------------------

    async _onPrayClicked(ev) {
        const button = ev.currentTarget;
        const id = parseInt(button.closest(".o_rhema_pry_item").dataset.prayerId, 10);
        if (this.prayed.has(id)) {
            return;
        }
        button.disabled = true;
        let count = parseInt(button.dataset.count, 10) || 0;
        try {
            count = (await rpc(`/vavaka/prayed/${id}`)).count;
        } catch {
            button.disabled = false;
            return;
        }
        this._rememberPrayed(id);
        this._setPrayState(button, count, true);
    },

    async _onFormSubmit(ev) {
        ev.preventDefault();
        const submitEl = this.formEl.querySelector("[type='submit']");
        const feedbackEl = this.formEl.querySelector(".o_rhema_pry_form_feedback");
        const params = Object.fromEntries(new FormData(this.formEl).entries());
        params.share = this.formEl.querySelector("[name='share']").checked;

        submitEl.disabled = true;
        feedbackEl.classList.remove("o_rhema_pry_ok");
        feedbackEl.textContent = _t("Sending…");
        let result;
        try {
            result = await rpc("/vavaka/submit", params);
        } catch {
            result = { error: _t("Your request could not be sent. Please try again later.") };
        }
        submitEl.disabled = false;

        if (result.error) {
            feedbackEl.textContent = result.error;
            return;
        }
        this.formEl.reset();
        feedbackEl.classList.add("o_rhema_pry_ok");
        feedbackEl.textContent = params.share
            ? _t("Thank you. Our prayer team will pray for you, and will review your request before it appears on the wall.")
            : _t("Thank you. Our prayer team will pray for you.");
    },
});

publicWidget.registry.rhemaPrayer = Prayer;

export default Prayer;
