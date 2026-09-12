/** @odoo-module **/

const SESSION_KEY = "rm_radio.session";
const VOLUME_KEY = "rm_radio.volume";
const DEFAULT_VOLUME = 75;

/**
 * Read a storage that may not be there.
 *
 * Private browsing and a few locked-down mobile browsers throw on access rather
 * than merely returning nothing, and losing the stream over it would be worse
 * than forgetting where the visitor was.
 */
function readStore(store, key) {
    try {
        return window[store].getItem(key);
    } catch {
        return null;
    }
}

function writeStore(store, key, value) {
    try {
        if (value === null) {
            window[store].removeItem(key);
        } else {
            window[store].setItem(key, value);
        }
    } catch {
        // Nothing to do: the player still works, it just will not be picked up
        // again after the next page load.
    }
}

/**
 * The one audio element the site owns.
 *
 * The radio page and the bar at the bottom of every other page both drive this,
 * so the two can never end up fetching the stream twice or fighting over who is
 * playing. It also carries what the visitor was listening to across a page load,
 * which is as close to uninterrupted as a server-rendered site gets.
 */
class RadioStream extends EventTarget {
    constructor() {
        super();
        this.audio = null;
        this.playing = false;
        this.loading = false;
        this.failed = false;

        const stored = parseInt(readStore("localStorage", VOLUME_KEY), 10);
        this.volume = Number.isFinite(stored) ? Math.min(100, Math.max(0, stored)) : DEFAULT_VOLUME;

        const session = this._readSession();
        this.url = session.url || "";
        this.station = session.station || "";
        // Whether this visitor has the radio on the go at all, which is what
        // decides that the bar belongs on screen. Pausing keeps it: they may
        // well pick it up again. Only closing the bar gives it up.
        this.attached = !!session.attached;
        // Whether they were actually listening when the previous page went
        // away. Only ever used to decide about resuming; it is not a play state.
        this.wasPlaying = !!session.playing;
    }

    //--------------------------------------------------------------------------
    // State
    //--------------------------------------------------------------------------

    _readSession() {
        try {
            return JSON.parse(readStore("sessionStorage", SESSION_KEY)) || {};
        } catch {
            return {};
        }
    }

    _saveSession() {
        writeStore(
            "sessionStorage",
            SESSION_KEY,
            JSON.stringify({
                url: this.url,
                station: this.station,
                attached: this.attached,
                // The intent counts until it has been acted on: anything that
                // saves before resume() runs would otherwise record a page that
                // is not playing yet as a visitor who stopped listening.
                playing: this.playing || this.wasPlaying,
            })
        );
    }

    _notify() {
        this.dispatchEvent(new CustomEvent("change"));
    }

    _changed() {
        this._saveSession();
        this._notify();
    }

    /** Tell the stream what to play. Called by the radio page, which alone knows. */
    configure(url, station) {
        if (!url || url === this.url) {
            this.station = station || this.station;
            return;
        }
        const wasPlaying = this.playing;
        this.stop();
        this.url = url;
        this.station = station || "";
        this.failed = false;
        if (wasPlaying) {
            this.play();
        } else {
            this._changed();
        }
    }

    get canPlay() {
        return !!this.url;
    }

    //--------------------------------------------------------------------------
    // Playback
    //--------------------------------------------------------------------------

    /**
     * Build the audio element, the first time something actually needs it.
     *
     * Nothing is fetched until then: the page is read on mobile connections
     * where opening a live stream nobody asked for would cost more than the
     * whole site.
     */
    _getAudio() {
        if (!this.audio) {
            this.audio = new Audio();
            this.audio.preload = "none";
            this.audio.volume = this.volume / 100;
            this.audio.addEventListener("playing", () => {
                this.loading = false;
                this.failed = false;
                this.playing = true;
                this._changed();
            });
            this.audio.addEventListener("waiting", () => {
                this.loading = true;
                this._notify();
            });
            this.audio.addEventListener("pause", () => {
                this.loading = false;
                this.playing = false;
                this._changed();
            });
            this.audio.addEventListener("error", () => this._onError());
        }
        return this.audio;
    }

    _onError() {
        // Clearing the source to stop the download makes some browsers raise an
        // error of their own. Being told the stream is unreachable right after
        // pressing pause would be nonsense, so a deliberate stop stays quiet.
        if (this.stopping) {
            return;
        }
        this.loading = false;
        this.playing = false;
        this.failed = true;
        this._changed();
    }

    async play() {
        if (!this.canPlay) {
            return false;
        }
        const audio = this._getAudio();
        this.stopping = false;
        // A live stream has no position to resume from, so the source is set
        // afresh each time rather than picking up a buffer minutes behind.
        audio.src = this.url;
        this.loading = true;
        this.failed = false;
        this.attached = true;
        this._changed();
        try {
            await audio.play();
            return true;
        } catch {
            // Autoplay refused, or the stream would not open. Either way the
            // visitor is shown a play button again, never an error.
            this.loading = false;
            this.playing = false;
            this._changed();
            return false;
        }
    }

    stop() {
        if (this.audio) {
            this.stopping = true;
            this.audio.pause();
            // Dropping the source and reloading is what actually ends the
            // download; pausing alone leaves a live stream filling the buffer.
            this.audio.removeAttribute("src");
            this.audio.load();
            // Left standing until the next play(): the error the reload raises
            // arrives after this method has returned.
        }
        this.loading = false;
        this.playing = false;
        this._changed();
    }

    toggle() {
        return this.playing || this.loading ? this.stop() : this.play();
    }

    setVolume(value) {
        this.volume = Math.min(100, Math.max(0, Math.round(value)));
        if (this.audio) {
            this.audio.volume = this.volume / 100;
        }
        writeStore("localStorage", VOLUME_KEY, String(this.volume));
        this._notify();
    }

    /** Put the radio away for the rest of the session. */
    dismiss() {
        this.attached = false;
        this.stop();
    }

    /**
     * Pick up what the previous page was playing.
     *
     * Browsers rightly refuse to start audio without a gesture, and iOS Safari
     * refuses across page loads whatever happened before. A refusal is not worth
     * reporting: the bar simply shows a play button, one tap from where the
     * visitor left off.
     */
    async resume() {
        if (!this.wasPlaying || !this.attached || !this.canPlay || this.playing) {
            return false;
        }
        this.wasPlaying = false;
        return this.play();
    }
}

export const radioStream = new RadioStream();
