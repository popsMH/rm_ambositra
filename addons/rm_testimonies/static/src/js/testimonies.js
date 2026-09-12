/** @odoo-module **/

import publicWidget from "@web/legacy/js/public/public_widget";
import { rpc } from "@web/core/network/rpc";
import { _t } from "@web/core/l10n/translation";

const SVG_OPEN =
    '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" ' +
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">';

const ICONS = {
    user: `${SVG_OPEN}<path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>`,
    clock: `${SVG_OPEN}<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/></svg>`,
    play: `${SVG_OPEN}<polygon points="6 3 20 12 6 21 6 3"/></svg>`,
    pause: `${SVG_OPEN}<rect x="6" y="4" width="4" height="16"/><rect x="14" y="4" width="4" height="16"/></svg>`,
    stop: `${SVG_OPEN}<rect x="5" y="5" width="14" height="14" rx="2"/></svg>`,
};

const MAX_AUDIO_BYTES = 10 * 1024 * 1024;

const Testimonies = publicWidget.Widget.extend({
    selector: ".s_rhema_testimonies",
    // The list must stay inert in the builder: what it injects would end up in
    // the saved page arch, freezing today's testimonies into the page.
    disabledInEditableMode: true,
    events: {
        "click .o_rhema_tst_play": "_onPlayClicked",
        "click .o_rhema_tst_stop": "_onStopClicked",
        "click .o_rhema_tst_share_open": "_onShareClicked",
        "change .o_rhema_tst_file": "_onAudioChosen",
        "submit .o_rhema_tst_form": "_onFormSubmit",
    },

    /**
     * @override
     */
    async start() {
        this.listEl = this.el.querySelector(".o_rhema_tst_list");
        this.modalEl = this.el.querySelector(".o_rhema_tst_modal");
        this.formEl = this.el.querySelector(".o_rhema_tst_form");
        this.shareFeedbackEl = this.el.querySelector(".o_rhema_tst_share_feedback");
        this.wording = this._readWording();
        // The card that holds the loaded recording, and whether it is paused
        // rather than running: pause keeps the position, stop gives it up.
        this.activeId = null;
        this.isPaused = false;
        this.audioEl = null;

        await this._super(...arguments);
        await this._loadTestimonies();
    },

    /**
     * @override
     */
    destroy() {
        if (this.audioEl) {
            this.audioEl.pause();
            this.audioEl.removeAttribute("src");
            this.audioEl = null;
        }
        if (this.previewUrl) {
            URL.revokeObjectURL(this.previewUrl);
            this.previewUrl = null;
        }
        this._super(...arguments);
    },

    //--------------------------------------------------------------------------
    // Data
    //--------------------------------------------------------------------------

    async _loadTestimonies() {
        let data;
        try {
            data = await rpc("/fijoroana-vavolombelona/list");
        } catch {
            this._renderMessage(_t("The testimonies could not be loaded. Please try again later."));
            return;
        }
        if (!data.testimonies.length) {
            this._renderMessage(_t("No testimony has been published yet."));
            return;
        }
        this._renderTestimonies(data.testimonies);
    },

    //--------------------------------------------------------------------------
    // Playback
    //--------------------------------------------------------------------------

    /**
     * Build the single audio element the whole list shares, so starting a
     * testimony always stops the one before it.
     *
     * Nothing is fetched until a visitor actually presses play: the page is
     * read on mobile connections where preloading every recording would cost
     * far more than the page itself.
     */
    _getAudio() {
        if (!this.audioEl) {
            this.audioEl = new Audio();
            this.audioEl.preload = "none";
            this.audioEl.addEventListener("timeupdate", () => this._onTimeUpdate());
            this.audioEl.addEventListener("ended", () => this._stop());
            this.audioEl.addEventListener("error", () => this._onAudioError());
        }
        return this.audioEl;
    },

    /**
     * Start a recording, or pick up a paused one where it was left.
     */
    async _play(id, src) {
        const audio = this._getAudio();
        if (this.activeId !== id) {
            audio.src = src;
            audio.currentTime = 0;
        }
        this.activeId = id;
        this.isPaused = false;
        this._syncCards();
        try {
            await audio.play();
        } catch {
            this._onAudioError();
        }
    },

    /** Hold the position, so pressing play again carries on from there. */
    _pause() {
        if (this.audioEl) {
            this.audioEl.pause();
        }
        this.isPaused = true;
        this._syncCards();
    },

    /** Give the position up and put the card back to how it started. */
    _stop() {
        if (this.audioEl) {
            this.audioEl.pause();
            this.audioEl.currentTime = 0;
        }
        this.activeId = null;
        this.isPaused = false;
        this._syncCards();
    },

    _onTimeUpdate() {
        const card = this._cardOf(this.activeId);
        const audio = this.audioEl;
        if (!card || !audio || !audio.duration) {
            return;
        }
        const percent = Math.min(100, (audio.currentTime / audio.duration) * 100);
        card.querySelector(".o_rhema_tst_progress_bar").style.width = `${percent}%`;
    },

    _onAudioError() {
        const card = this._cardOf(this.activeId);
        this._stop();
        if (card) {
            card.querySelector(".o_rhema_tst_note").textContent = _t(
                "This recording could not be played."
            );
            card.querySelector(".o_rhema_tst_note").classList.remove("d-none");
        }
    },

    //--------------------------------------------------------------------------
    // Rendering
    //--------------------------------------------------------------------------

    _cardOf(id) {
        return id === null
            ? null
            : this.listEl.querySelector(`.o_rhema_tst_card[data-testimony-id="${id}"]`);
    },

    _renderTestimonies(testimonies) {
        this.listEl.replaceChildren(...testimonies.map((t) => this._makeCard(t)));
        this._syncCards();
    },

    _makeCard(testimony) {
        const column = document.createElement("div");
        column.className = "col-md-6";

        const card = document.createElement("div");
        card.className = "o_rhema_tst_card h-100 d-flex flex-column";
        card.dataset.testimonyId = testimony.id;
        if (testimony.audio_src) {
            card.dataset.audioSrc = testimony.audio_src;
        }

        card.append(
            this._makeHead(testimony),
            this._makeDescription(testimony.description),
            this._makeProgress(),
            this._makeActions(testimony)
        );
        column.appendChild(card);
        return column;
    },

    _makeHead(testimony) {
        const head = document.createElement("div");
        head.className = "o_rhema_tst_head d-flex align-items-start";

        const avatar = document.createElement("span");
        avatar.className = "o_rhema_tst_avatar flex-shrink-0";
        avatar.textContent = this._initials(testimony.speaker);
        avatar.setAttribute("aria-hidden", "true");

        const body = document.createElement("div");
        body.className = "o_rhema_tst_head_body";

        const title = document.createElement("h3");
        title.className = "o_rhema_tst_title";
        title.textContent = testimony.title;

        const meta = document.createElement("div");
        meta.className = "o_rhema_tst_meta d-flex flex-wrap";
        meta.appendChild(this._makeMeta(ICONS.user, testimony.speaker));
        if (testimony.duration) {
            meta.appendChild(this._makeMeta(ICONS.clock, testimony.duration));
        }

        body.append(title, meta);
        head.append(avatar, body);
        return head;
    },

    _makeMeta(icon, text) {
        const item = document.createElement("span");
        item.className = "o_rhema_tst_meta_item d-inline-flex align-items-center";
        item.innerHTML = icon;
        const label = document.createElement("span");
        label.textContent = text;
        item.appendChild(label);
        return item;
    },

    _makeDescription(text) {
        const description = document.createElement("p");
        description.className = "o_rhema_tst_desc flex-grow-1";
        description.textContent = text;
        return description;
    },

    _makeProgress() {
        const track = document.createElement("div");
        track.className = "o_rhema_tst_progress d-none";
        const bar = document.createElement("span");
        bar.className = "o_rhema_tst_progress_bar";
        track.appendChild(bar);
        return track;
    },

    _makeActions(testimony) {
        const actions = document.createElement("div");
        actions.className = "o_rhema_tst_actions d-flex align-items-center flex-wrap";

        if (testimony.audio_src) {
            const play = document.createElement("button");
            play.type = "button";
            play.className = "o_rhema_tst_btn o_rhema_tst_btn_outline o_rhema_tst_play";
            actions.appendChild(play);

            // Only of use once something is playing, so it stays out of the way
            // until then rather than sitting there dead.
            const stop = document.createElement("button");
            stop.type = "button";
            stop.className = "o_rhema_tst_btn o_rhema_tst_btn_outline o_rhema_tst_stop d-none";
            stop.innerHTML = ICONS.stop;
            const stopLabel = document.createElement("span");
            stopLabel.textContent = this.wording.stop;
            stop.appendChild(stopLabel);
            actions.appendChild(stop);
        }

        // A testimony the church has published as text, or one whose recording
        // is not uploaded yet, keeps its card rather than being held back.
        const note = document.createElement("span");
        note.className = "o_rhema_tst_note";
        if (testimony.audio_src) {
            note.classList.add("d-none");
        } else {
            note.textContent = _t("Audio coming soon");
        }
        actions.appendChild(note);

        const date = document.createElement("span");
        date.className = "o_rhema_tst_date ms-auto";
        date.textContent = testimony.date;
        actions.appendChild(date);

        return actions;
    },

    /**
     * Bring every card in line with the player.
     *
     * The active card offers Pause and Stop while it runs, and Play and Stop
     * once paused so the visitor can either carry on or give the position up.
     * Every other card is back to a single Play.
     */
    _syncCards() {
        for (const card of this.listEl.querySelectorAll(".o_rhema_tst_card")) {
            const isActive = parseInt(card.dataset.testimonyId, 10) === this.activeId;
            const isPlaying = isActive && !this.isPaused;
            const button = card.querySelector(".o_rhema_tst_play");
            const stop = card.querySelector(".o_rhema_tst_stop");
            const track = card.querySelector(".o_rhema_tst_progress");

            if (button) {
                button.innerHTML = isPlaying ? ICONS.pause : ICONS.play;
                const label = document.createElement("span");
                label.textContent = isPlaying ? this.wording.pause : this.isPaused && isActive
                    ? this.wording.resume : this.wording.play;
                button.appendChild(label);
                button.classList.toggle("o_rhema_tst_btn_primary", isPlaying);
                button.classList.toggle("o_rhema_tst_btn_outline", !isPlaying);
            }
            if (stop) {
                stop.classList.toggle("d-none", !isActive);
            }
            track.classList.toggle("d-none", !isActive);
            if (!isActive) {
                track.querySelector(".o_rhema_tst_progress_bar").style.width = "0%";
            }
        }
    },

    _renderMessage(message) {
        const column = document.createElement("div");
        column.className = "col-12";
        const line = document.createElement("p");
        line.className = "o_rhema_tst_placeholder text-center";
        line.textContent = message;
        column.appendChild(line);
        this.listEl.replaceChildren(column);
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
            resume: _t("Resume"),
            stop: _t("Stop"),
        };
        for (const el of this.el.querySelectorAll(".o_rhema_tst_wording [data-wording]")) {
            const text = el.textContent.trim();
            if (text) {
                wording[el.dataset.wording] = text;
            }
        }
        return wording;
    },

    _initials(speaker) {
        return speaker
            .split(/\s+/)
            .filter(Boolean)
            .slice(0, 2)
            .map((word) => word[0].toUpperCase())
            .join("");
    },

    //--------------------------------------------------------------------------
    // Handlers
    //--------------------------------------------------------------------------

    _onPlayClicked(ev) {
        const card = ev.currentTarget.closest(".o_rhema_tst_card");
        const id = parseInt(card.dataset.testimonyId, 10);
        if (id === this.activeId && !this.isPaused) {
            this._pause();
        } else {
            this._play(id, card.dataset.audioSrc);
        }
    },

    _onStopClicked() {
        this._stop();
    },

    _resetForm() {
        this.formEl.reset();
        this.audioDuration = 0;
        if (this.previewUrl) {
            URL.revokeObjectURL(this.previewUrl);
            this.previewUrl = null;
        }
        const preview = this.formEl.querySelector(".o_rhema_tst_preview");
        preview.classList.add("d-none");
        preview.removeAttribute("src");
    },

    /**
     * Play back what was chosen and measure it, so the visitor can check the
     * right file went in and the church gets the length without typing it.
     */
    _onAudioChosen(ev) {
        const input = ev.currentTarget;
        const preview = this.formEl.querySelector(".o_rhema_tst_preview");
        const feedbackEl = this.formEl.querySelector(".o_rhema_tst_form_feedback");
        const file = input.files[0];

        this.audioDuration = 0;
        feedbackEl.textContent = "";
        if (this.previewUrl) {
            URL.revokeObjectURL(this.previewUrl);
            this.previewUrl = null;
        }
        if (!file) {
            preview.classList.add("d-none");
            preview.removeAttribute("src");
            return;
        }
        if (file.size > MAX_AUDIO_BYTES) {
            input.value = "";
            preview.classList.add("d-none");
            feedbackEl.textContent = _t(
                "That recording is larger than %s MB. Please choose a shorter one.",
                MAX_AUDIO_BYTES / (1024 * 1024)
            );
            return;
        }
        this.previewUrl = URL.createObjectURL(file);
        preview.src = this.previewUrl;
        preview.classList.remove("d-none");
        preview.addEventListener(
            "loadedmetadata",
            () => {
                this.audioDuration = isFinite(preview.duration) ? Math.round(preview.duration) : 0;
            },
            { once: true }
        );
    },

    _onShareClicked() {
        if (this.shareFeedbackEl) {
            this.shareFeedbackEl.textContent = "";
        }
        // Global from the Bootstrap bundle the frontend assets already load.
        Modal.getOrCreateInstance(this.modalEl).show();
    },

    async _onFormSubmit(ev) {
        ev.preventDefault();
        const submitEl = this.formEl.querySelector("[type='submit']");
        const feedbackEl = this.formEl.querySelector(".o_rhema_tst_form_feedback");
        // Multipart rather than rpc(): the recording goes as bytes, and the
        // route refuses an oversized body before reading it.
        const payload = new FormData(this.formEl);
        payload.set("duration", this.audioDuration || 0);
        payload.set("csrf_token", odoo.csrf_token);

        submitEl.disabled = true;
        feedbackEl.textContent = _t("Sending…");
        let result;
        try {
            const response = await fetch("/fijoroana-vavolombelona/submit", {
                method: "POST",
                body: payload,
            });
            result = response.ok
                ? await response.json()
                : {
                      error:
                          response.status === 413
                              ? _t("That recording is too large to send.")
                              : _t("Your testimony could not be sent. Please try again later."),
                  };
        } catch {
            result = { error: _t("Your testimony could not be sent. Please try again later.") };
        }
        submitEl.disabled = false;
        feedbackEl.textContent = "";

        if (result.error) {
            feedbackEl.textContent = result.error;
            return;
        }
        this._resetForm();
        Modal.getOrCreateInstance(this.modalEl).hide();
        if (this.shareFeedbackEl) {
            this.shareFeedbackEl.textContent = _t(
                "Thank you. Your testimony has been sent and our team will read it."
            );
        }
    },
});

publicWidget.registry.rhemaTestimonies = Testimonies;

export default Testimonies;
