/** @odoo-module **/

import publicWidget from "@web/legacy/js/public/public_widget";
import { rpc } from "@web/core/network/rpc";
import { _t } from "@web/core/l10n/translation";
import { radioStream } from "@rm_radio/js/radio_stream";

const SVG_OPEN =
    '<svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor" stroke="none" aria-hidden="true">';

const ICONS = {
    play: `${SVG_OPEN}<polygon points="6 3 20 12 6 21 6 3"/></svg>`,
    pause: `${SVG_OPEN}<rect x="6" y="4" width="4" height="16" rx="1"/><rect x="14" y="4" width="4" height="16" rx="1"/></svg>`,
};

const RadioPlayer = publicWidget.Widget.extend({
    selector: ".s_rhema_radio",
    // The schedule must stay inert in the builder: what it injects would end up
    // in the saved page arch, freezing today's programme into the page.
    disabledInEditableMode: true,
    events: {
        "click .o_rhema_radio_toggle": "_onToggleClicked",
        "input .o_rhema_radio_volume_range": "_onVolumeChanged",
        "click .o_rhema_radio_request_open": "_onRequestClicked",
        "submit .o_rhema_radio_form": "_onFormSubmit",
    },

    /**
     * @override
     */
    async start() {
        this.wording = this._readWording();
        this.toggleEl = this.el.querySelector(".o_rhema_radio_toggle");
        this.rangeEl = this.el.querySelector(".o_rhema_radio_volume_range");
        this.volumeValueEl = this.el.querySelector(".o_rhema_radio_volume_value");
        this.artEl = this.el.querySelector(".o_rhema_radio_art");
        this.artLabelEl = this.el.querySelector(".o_rhema_radio_art_label");
        this.programEl = this.el.querySelector(".o_rhema_radio_art_program");
        this.nowPlaying = null;
        this.eqEl = this.el.querySelector(".o_rhema_radio_eq");
        this.schedEl = this.el.querySelector(".o_rhema_radio_sched");
        this.infoTextEl = this.el.querySelector(".o_rhema_radio_info_text");
        this.modalEl = this.el.querySelector(".o_rhema_radio_modal");
        this.formEl = this.el.querySelector(".o_rhema_radio_form");
        this.requestFeedbackEl = this.el.querySelector(".o_rhema_radio_request_feedback");

        radioStream.configure(this.el.dataset.streamUrl, this.el.dataset.stationName);
        this.onStreamChange = () => this._syncPlayer();
        radioStream.addEventListener("change", this.onStreamChange);

        await this._super(...arguments);
        this._syncPlayer();
        await this._loadSchedule();
        // Only once the page is standing: a visitor arriving here mid-listen
        // should find it already going rather than have to press play again.
        radioStream.resume();
    },

    /**
     * @override
     */
    destroy() {
        radioStream.removeEventListener("change", this.onStreamChange);
        this._super(...arguments);
    },

    //--------------------------------------------------------------------------
    // Data
    //--------------------------------------------------------------------------

    async _loadSchedule() {
        let data;
        try {
            data = await rpc("/radio/schedule");
        } catch {
            this._renderMessage(_t("The schedule could not be loaded. Please try again later."));
            return;
        }
        this._renderNowPlaying(data.now_playing);
        if (!data.schedule.length) {
            this._renderMessage(_t("No program is scheduled for today."));
            return;
        }
        this._renderSchedule(data.schedule);
    },

    //--------------------------------------------------------------------------
    // Rendering
    //--------------------------------------------------------------------------

    _renderNowPlaying(program) {
        this.nowPlaying = program || null;
        this._renderArtText();
        if (this.infoTextEl) {
            this.infoTextEl.textContent = program
                ? program.description ||
                  (program.host
                      ? _t("Presented by %s.", program.host)
                      : _t("On air now on the church radio."))
                : _t("The programme picks up again at the next slot on today's schedule.");
        }
    },

    /**
     * Name the station's state over the cover art.
     *
     * Being off air is the station's own state, not the visitor's: a paused
     * player, or an hour with nothing booked in the grid, still leaves the
     * radio broadcasting, so only a stream nobody can reach turns the label.
     */
    _renderArtText() {
        const offAir = !radioStream.canPlay || radioStream.failed;
        this.artLabelEl.textContent = offAir ? this.wording.offair : this.wording.onair;
        this.programEl.textContent = offAir || !this.nowPlaying ? "" : this.nowPlaying.name;
    },

    _renderSchedule(schedule) {
        this.schedEl.replaceChildren(...schedule.map((slot) => this._makeSlot(slot)));
    },

    _makeSlot(slot) {
        const row = document.createElement("div");
        row.className = "o_rhema_radio_slot";
        row.classList.toggle("o_rhema_radio_slot_live", !!slot.is_live);

        const time = document.createElement("div");
        time.className = "o_rhema_radio_slot_time";
        time.textContent = slot.time;

        const program = document.createElement("div");
        program.className = "o_rhema_radio_slot_program";
        program.textContent = slot.program;

        row.append(time, program);
        if (slot.host) {
            const host = document.createElement("div");
            host.className = "o_rhema_radio_slot_host";
            host.textContent = slot.host;
            row.appendChild(host);
        }
        return row;
    },

    _renderMessage(message) {
        const line = document.createElement("p");
        line.className = "o_rhema_radio_placeholder";
        line.textContent = message;
        this.schedEl.replaceChildren(line);
    },

    /**
     * Bring the player in line with the stream.
     *
     * Opening a live stream takes a moment on a slow connection, so the button
     * says so rather than sitting there looking ignored.
     */
    _syncPlayer() {
        const isOn = radioStream.playing || radioStream.loading;
        if (this.toggleEl) {
            this.toggleEl.innerHTML = isOn ? ICONS.pause : ICONS.play;
            const label = document.createElement("span");
            label.textContent = radioStream.loading
                ? _t("Connecting…")
                : radioStream.playing
                ? this.wording.pause
                : this.wording.play;
            this.toggleEl.appendChild(label);
            this.toggleEl.disabled = !radioStream.canPlay;
        }
        if (this.rangeEl) {
            this.rangeEl.value = radioStream.volume;
            this.rangeEl.style.setProperty("--rm-range-fill", `${radioStream.volume}%`);
            this.volumeValueEl.textContent = `${radioStream.volume}%`;
        }
        this._renderArtText();
        this.artEl.classList.toggle("o_rhema_radio_art_live", radioStream.playing);
        this.eqEl.classList.toggle("d-none", !radioStream.playing);

        if (radioStream.failed && this.requestFeedbackEl) {
            this.requestFeedbackEl.textContent = _t(
                "The stream could not be reached. Please try again in a moment."
            );
        }
    },

    /**
     * Collect the button wordings the template carries.
     *
     * The _t() values are only a safety net for a page whose wording block was
     * dropped in the builder: they go through the shared javascript dictionary,
     * where another module can win the common words.
     */
    _readWording() {
        const wording = {
            play: _t("Play"),
            pause: _t("Pause"),
            onair: _t("On Air Now"),
            offair: _t("Off air right now"),
        };
        for (const el of this.el.querySelectorAll(".o_rhema_radio_wording [data-wording]")) {
            const text = el.textContent.trim();
            if (text) {
                wording[el.dataset.wording] = text;
            }
        }
        return wording;
    },

    //--------------------------------------------------------------------------
    // Handlers
    //--------------------------------------------------------------------------

    _onToggleClicked() {
        if (this.requestFeedbackEl) {
            this.requestFeedbackEl.textContent = "";
        }
        radioStream.toggle();
    },

    _onVolumeChanged(ev) {
        radioStream.setVolume(parseInt(ev.currentTarget.value, 10));
    },

    _onRequestClicked() {
        if (this.requestFeedbackEl) {
            this.requestFeedbackEl.textContent = "";
        }
        // Global from the Bootstrap bundle the frontend assets already load.
        Modal.getOrCreateInstance(this.modalEl).show();
    },

    async _onFormSubmit(ev) {
        ev.preventDefault();
        const submitEl = this.formEl.querySelector("[type='submit']");
        const feedbackEl = this.formEl.querySelector(".o_rhema_radio_form_feedback");
        const data = new FormData(this.formEl);

        submitEl.disabled = true;
        feedbackEl.textContent = _t("Sending…");
        let result;
        try {
            result = await rpc("/radio/request-song", {
                song_title: data.get("song_title"),
                artist: data.get("artist"),
                message: data.get("message"),
            });
        } catch {
            result = { error: _t("Your request could not be sent. Please try again later.") };
        }
        submitEl.disabled = false;
        feedbackEl.textContent = "";

        if (result.error) {
            feedbackEl.textContent = result.error;
            return;
        }
        this.formEl.reset();
        Modal.getOrCreateInstance(this.modalEl).hide();
        if (this.requestFeedbackEl) {
            this.requestFeedbackEl.textContent = _t(
                "Thank you. Your request has been sent to the team."
            );
        }
    },
});

publicWidget.registry.rhemaRadioPlayer = RadioPlayer;

export default RadioPlayer;
