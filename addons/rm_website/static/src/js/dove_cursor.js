/** @odoo-module **/

import publicWidget from "@web/legacy/js/public/public_widget";

const DOVE_SVG = `
<svg class="o_rhema_dove_svg" viewBox="0 0 40 32" width="36" height="29" aria-hidden="true">
    <path class="o_rhema_dove_wing o_rhema_dove_wing_back"
          d="M17 13 C19 5 26 1 34 2 C30 6 28 10 24 14 Z"/>
    <path class="o_rhema_dove_body"
          d="M4 9.5 C4 6 6.5 4.5 9 4.5 C12 4.5 13 7 14 9.5 C18 12 24 13 30 14 L39 12 L36 17 L39 22 L30 19 C22 21 12 20 8 14 C6.5 12.5 4 11.5 4 9.5 Z"/>
    <path class="o_rhema_dove_beak" d="M4.4 8.4 L0.5 9.6 L4.4 10.8 Z"/>
    <circle class="o_rhema_dove_eye" cx="8" cy="8.2" r="1"/>
    <path class="o_rhema_dove_wing o_rhema_dove_wing_front"
          d="M14 13 C15 4 22 -0.5 31 0.5 C27 5 25 10 21 15 Z"/>
</svg>`;

// Beak tip inside the rendered 36px dove: this is the real click point.
const HOTSPOT_X = 0.5;
const HOTSPOT_Y = 8.6;
// Tail, relative to the beak tip, where the cloud trail leaves the dove.
const TAIL_DX = 30;
const TAIL_DY = 7;

const PUFF_POOL_SIZE = 14;
const PUFF_SPACING = 18;

const INTERACTIVE = "a, button, .btn, [role='button'], label, summary, select, input[type='checkbox'], input[type='radio'], input[type='submit'], input[type='button']";
// Text fields keep the native I-beam; iframes swallow pointer events, so the
// dove would freeze at their edge instead of following.
const NATIVE_CURSOR = "input:not([type='checkbox']):not([type='radio']):not([type='submit']):not([type='button']):not([type='range']), textarea, [contenteditable]:not([contenteditable='false']), iframe";

const DoveCursor = publicWidget.Widget.extend({
    selector: "#wrapwrap",
    // Anything appended to the page while editing could end up in the saved arch.
    disabledInEditableMode: true,

    /**
     * @override
     */
    start() {
        const finePointer = window.matchMedia("(hover: hover) and (pointer: fine)").matches;
        const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
        if (finePointer && !reducedMotion) {
            this._setup();
        }
        return this._super(...arguments);
    },

    /**
     * @override
     */
    destroy() {
        if (this.cursorEl) {
            document.removeEventListener("pointermove", this._onPointerMove);
            document.removeEventListener("pointerover", this._onPointerOver);
            document.removeEventListener("pointerdown", this._onPointerDown);
            document.removeEventListener("pointerup", this._onPointerUp);
            document.documentElement.removeEventListener("mouseleave", this._onLeave);
            window.removeEventListener("blur", this._onLeave);
            cancelAnimationFrame(this.frame);
            this.cursorEl.remove();
            this.trailEl.remove();
            document.documentElement.classList.remove("o_rhema_dove_cursor_on");
        }
        this._super(...arguments);
    },

    /**
     * Build the dove and its pool of cloud puffs, then start listening.
     */
    _setup() {
        this.trailEl = document.createElement("div");
        this.trailEl.className = "o_rhema_dove_trail";
        this.trailEl.setAttribute("aria-hidden", "true");
        this.puffs = Array.from({ length: PUFF_POOL_SIZE }, () => {
            const puff = document.createElement("span");
            puff.className = "o_rhema_dove_puff";
            this.trailEl.appendChild(puff);
            return puff;
        });

        this.cursorEl = document.createElement("div");
        this.cursorEl.className = "o_rhema_dove_cursor is-hidden is-idle";
        this.cursorEl.setAttribute("aria-hidden", "true");
        this.cursorEl.innerHTML = `<div class="o_rhema_dove">${DOVE_SVG}</div>`;
        this.doveEl = this.cursorEl.firstElementChild;

        document.body.append(this.trailEl, this.cursorEl);

        Object.assign(this, {
            x: 0, y: 0, prevX: 0, prevY: 0, vx: 0, vy: 0,
            flip: 1, flipTarget: 1, tilt: 0,
            lastPuffX: 0, lastPuffY: 0, puffIndex: 0,
            idleFrames: 0, frame: null, visible: false, overNative: false,
        });

        this._onPointerMove = this._onPointerMove.bind(this);
        this._onPointerOver = this._onPointerOver.bind(this);
        this._onPointerDown = this._onPointerDown.bind(this);
        this._onPointerUp = this._onPointerUp.bind(this);
        this._onLeave = this._onLeave.bind(this);
        this._tick = this._tick.bind(this);

        document.addEventListener("pointermove", this._onPointerMove, { passive: true });
        document.addEventListener("pointerover", this._onPointerOver, { passive: true });
        document.addEventListener("pointerdown", this._onPointerDown, { passive: true });
        document.addEventListener("pointerup", this._onPointerUp, { passive: true });
        document.documentElement.addEventListener("mouseleave", this._onLeave);
        window.addEventListener("blur", this._onLeave);
    },

    /**
     * Run the animation loop only while the dove is moving or settling.
     */
    _wake() {
        this.idleFrames = 0;
        this.cursorEl.classList.remove("is-idle");
        if (!this.frame) {
            this.frame = requestAnimationFrame(this._tick);
        }
    },

    _tick() {
        const dx = this.x - this.prevX;
        const dy = this.y - this.prevY;
        this.prevX = this.x;
        this.prevY = this.y;
        this.vx = this.vx * 0.8 + dx * 0.2;
        this.vy = this.vy * 0.8 + dy * 0.2;

        // The dove faces left at rest, like an arrow cursor; it turns to face
        // where it's heading once the motion is clear enough.
        if (this.vx > 0.8) {
            this.flipTarget = -1;
        } else if (this.vx < -0.8) {
            this.flipTarget = 1;
        }
        this.flip += (this.flipTarget - this.flip) * 0.25;
        const tiltTarget = Math.max(-28, Math.min(28, -this.vy * 2.5));
        this.tilt += (tiltTarget - this.tilt) * 0.2;

        this.cursorEl.style.transform =
            `translate3d(${this.x - HOTSPOT_X}px, ${this.y - HOTSPOT_Y}px, 0)`;
        this.doveEl.style.transform = `scaleX(${this.flip.toFixed(3)}) rotate(${this.tilt.toFixed(2)}deg)`;

        if (this.visible && Math.hypot(this.x - this.lastPuffX, this.y - this.lastPuffY) > PUFF_SPACING) {
            this._spawnPuff();
        }

        const settled = Math.abs(this.vx) < 0.05 && Math.abs(this.vy) < 0.05
            && Math.abs(this.flipTarget - this.flip) < 0.01;
        if (settled && ++this.idleFrames > 20) {
            this.frame = null;
            this.cursorEl.classList.add("is-idle");
            return;
        }
        this.frame = requestAnimationFrame(this._tick);
    },

    /**
     * Release one cloud puff from the dove's tail; it swells, drifts back and fades.
     */
    _spawnPuff() {
        this.lastPuffX = this.x;
        this.lastPuffY = this.y;
        const puff = this.puffs[this.puffIndex];
        this.puffIndex = (this.puffIndex + 1) % PUFF_POOL_SIZE;

        const side = Math.sign(this.flip) || 1;
        const size = 8 + Math.random() * 12;
        const x = this.x + TAIL_DX * side - size / 2;
        const y = this.y + TAIL_DY - size / 2;
        const driftX = -this.vx * 3 + (Math.random() - 0.5) * 10;
        const driftY = -4 - Math.random() * 8;

        puff.style.width = puff.style.height = `${size}px`;
        puff.animation?.cancel();
        puff.animation = puff.animate([
            { transform: `translate3d(${x}px, ${y}px, 0) scale(.35)`, opacity: 0.95 },
            { transform: `translate3d(${x + driftX}px, ${y + driftY}px, 0) scale(1.5)`, opacity: 0 },
        ], {
            duration: 900 + Math.random() * 400,
            easing: "cubic-bezier(.2, .7, .3, 1)",
            fill: "forwards",
        });
    },

    _setVisible(visible) {
        this.visible = visible;
        this.cursorEl.classList.toggle("is-hidden", !visible);
    },

    //--------------------------------------------------------------------------
    // Handlers
    //--------------------------------------------------------------------------

    _onPointerMove(ev) {
        if (ev.pointerType !== "mouse") {
            return;
        }
        if (!document.documentElement.classList.contains("o_rhema_dove_cursor_on")) {
            // First move: place everything under the pointer so the dove
            // doesn't sweep in from the corner trailing clouds.
            document.documentElement.classList.add("o_rhema_dove_cursor_on");
            this.prevX = this.lastPuffX = ev.clientX;
            this.prevY = this.lastPuffY = ev.clientY;
        }
        this.x = ev.clientX;
        this.y = ev.clientY;
        this._setVisible(!this.overNative);
        this._wake();
    },

    _onPointerOver(ev) {
        const target = ev.target instanceof Element ? ev.target : null;
        this.overNative = Boolean(target?.closest(NATIVE_CURSOR));
        this.cursorEl.classList.toggle("is-hover", Boolean(target?.closest(INTERACTIVE)));
        if (this.overNative) {
            this._setVisible(false);
        }
    },

    _onPointerDown(ev) {
        if (ev.pointerType === "mouse") {
            this.cursorEl.classList.add("is-pressed");
        }
    },

    _onPointerUp() {
        this.cursorEl.classList.remove("is-pressed");
    },

    _onLeave() {
        this._setVisible(false);
        this.cursorEl.classList.remove("is-pressed");
    },
});

publicWidget.registry.rhemaDoveCursor = DoveCursor;

export default DoveCursor;
