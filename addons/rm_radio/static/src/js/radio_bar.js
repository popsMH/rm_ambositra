/** @odoo-module **/

import publicWidget from "@web/legacy/js/public/public_widget";
import { _t } from "@web/core/l10n/translation";
import { radioStream } from "@rm_radio/js/radio_stream";

const SVG_OPEN =
    '<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor" stroke="none" aria-hidden="true">';

const ICONS = {
    play: `${SVG_OPEN}<polygon points="6 3 20 12 6 21 6 3"/></svg>`,
    pause: `${SVG_OPEN}<rect x="6" y="4" width="4" height="16" rx="1"/><rect x="14" y="4" width="4" height="16" rx="1"/></svg>`,
};

/**
 * The player that follows the visitor off the radio page.
 *
 * It only ever shows once a stream has been started, which can only happen on
 * the radio page: on a first visit to any other page there is nothing to carry
 * over, so the bar stays out of the way and no audio is ever fetched.
 */
const RadioBar = publicWidget.Widget.extend({
    selector: ".o_rhema_radio_bar",
    disabledInEditableMode: true,
    events: {
        "click .o_rhema_radio_bar_toggle": "_onToggleClicked",
        "input .o_rhema_radio_bar_range": "_onVolumeChanged",
        "click .o_rhema_radio_bar_close": "_onCloseClicked",
    },

    /**
     * @override
     */
    async start() {
        this.toggleEl = this.el.querySelector(".o_rhema_radio_bar_toggle");
        this.stationEl = this.el.querySelector(".o_rhema_radio_bar_station");
        this.statusEl = this.el.querySelector(".o_rhema_radio_bar_status");
        this.rangeEl = this.el.querySelector(".o_rhema_radio_bar_range");

        // The radio page has the real player a few lines up the page; two of
        // them side by side would only be a way to confuse the visitor.
        this.onRadioPage = !!document.querySelector(".s_rhema_radio");

        this.onStreamChange = () => this._sync();
        radioStream.addEventListener("change", this.onStreamChange);

        await this._super(...arguments);
        this._sync();
        if (!this.onRadioPage) {
            await radioStream.resume();
        }
    },

    /**
     * @override
     */
    destroy() {
        radioStream.removeEventListener("change", this.onStreamChange);
        this._super(...arguments);
    },

    _sync() {
        // Deliberately not tied to whether sound is coming out: a browser that
        // refused to pick the stream back up must still leave the visitor a
        // play button here, which is the whole point of the bar.
        const hidden = this.onRadioPage || !radioStream.attached || !radioStream.canPlay;
        this.el.classList.toggle("d-none", hidden);
        if (hidden) {
            return;
        }

        const isOn = radioStream.playing || radioStream.loading;
        this.toggleEl.innerHTML = isOn ? ICONS.pause : ICONS.play;
        this.toggleEl.setAttribute("aria-label", isOn ? _t("Pause") : _t("Play"));
        this.stationEl.textContent = radioStream.station || _t("Church Radio");
        this.statusEl.textContent = radioStream.loading
            ? _t("Connecting…")
            : radioStream.playing
            ? _t("Live")
            : _t("Paused");
        this.rangeEl.value = radioStream.volume;
        this.rangeEl.style.setProperty("--rm-range-fill", `${radioStream.volume}%`);
    },

    _onToggleClicked() {
        radioStream.toggle();
    },

    _onVolumeChanged(ev) {
        radioStream.setVolume(parseInt(ev.currentTarget.value, 10));
    },

    _onCloseClicked() {
        radioStream.dismiss();
    },
});

publicWidget.registry.rhemaRadioBar = RadioBar;

export default RadioBar;
