/** @odoo-module **/

import publicWidget from "@web/legacy/js/public/public_widget";
import { rpc } from "@web/core/network/rpc";

const VerseOfTheDay = publicWidget.Widget.extend({
    selector: ".s_rhema_verse",
    // The verse must stay out of the builder: what it injects would end up in
    // the saved page arch, freezing one day's verse into the home page forever.
    disabledInEditableMode: true,

    /**
     * @override
     */
    async start() {
        await this._super(...arguments);
        this.quoteEl = this.el.querySelector(".o_rhema_verse_quote");
        this.referenceEl = this.el.querySelector(".o_rhema_verse_ref");
        if (this.quoteEl && this.referenceEl) {
            await this._loadVerse();
        }
    },

    /**
     * Replace the shipped verse with the one of the day.
     *
     * The markup already carries a verse, so anything that goes wrong here just
     * leaves it in place: a visitor on a flaky connection reads Scripture
     * rather than an empty orange band.
     */
    async _loadVerse() {
        let data;
        try {
            data = await rpc("/baiboly/verse-of-the-day");
        } catch {
            return;
        }
        if (!data || !data.text || !data.reference) {
            return;
        }
        this.quoteEl.textContent = `"${data.text}"`;
        this.referenceEl.textContent = data.reference;
    },
});

publicWidget.registry.rhemaVerseOfTheDay = VerseOfTheDay;

export default VerseOfTheDay;
