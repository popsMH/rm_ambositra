/** @odoo-module **/

import publicWidget from "@web/legacy/js/public/public_widget";
import { rpc } from "@web/core/network/rpc";
import { _t } from "@web/core/l10n/translation";

const SVG_OPEN =
    '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" ' +
    'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">';

const ICONS = {
    copy: `${SVG_OPEN}<rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>`,
    check: `${SVG_OPEN}<path d="M20 6 9 17l-5-5"/></svg>`,
    phone: `${SVG_OPEN}<rect x="5" y="2" width="14" height="20" rx="2"/><path d="M12 18h.01"/></svg>`,
};

const COPIED_DELAY = 2000;

const Donation = publicWidget.Widget.extend({
    selector: ".s_rhema_donation",
    // What the lists inject would end up in the saved page arch otherwise.
    disabledInEditableMode: true,
    events: {
        "click .o_rhema_don_copy": "_onCopyClicked",
        "click .o_rhema_don_open": "_onOpenClicked",
        "change input[name='request_type']": "_onTypeChanged",
        "submit .o_rhema_don_form": "_onFormSubmit",
    },

    /**
     * @override
     */
    async start() {
        this.modalEl = this.el.querySelector(".o_rhema_don_modal");
        this.formEl = this.el.querySelector(".o_rhema_don_form");
        this.feedbackEl = this.el.querySelector(".o_rhema_don_feedback");
        this.wording = this._readWording();
        await this._super(...arguments);
        await this._loadInfo();
    },

    //--------------------------------------------------------------------------
    // Data
    //--------------------------------------------------------------------------

    async _loadInfo() {
        let info;
        try {
            info = await rpc("/fanomezana/info");
        } catch {
            for (const list of this.el.querySelectorAll(".o_rhema_don_list")) {
                this._renderMessage(list, _t("The ways to give could not be loaded. Please try again later."));
            }
            return;
        }
        this._renderChannels(info.channels);
        this._fillSelect("channel_id", info.channels);
        this._fillSelect("purpose_id", info.purposes);
        this._renderPhone(info.phone);
        for (const el of this.el.querySelectorAll(".o_rhema_don_currency")) {
            el.textContent = info.currency;
        }
    },

    //--------------------------------------------------------------------------
    // Rendering
    //--------------------------------------------------------------------------

    /**
     * A group with nothing to show is hidden rather than left saying so: a
     * church without a bank account simply has no bank section.
     */
    _renderChannels(channels) {
        for (const group of this.el.querySelectorAll(".o_rhema_don_group")) {
            const own = channels.filter((channel) => channel.kind === group.dataset.kind);
            group.classList.toggle("d-none", !own.length);
            group.querySelector(".o_rhema_don_list").replaceChildren(
                ...own.map((channel) => this._makeCard(channel))
            );
        }
    },

    _makeCard(channel) {
        const column = document.createElement("div");
        column.className = "col-md-6 col-lg-4";

        const card = document.createElement("div");
        card.className = "o_rhema_don_card h-100 d-flex flex-column";

        const head = document.createElement("div");
        head.className = "o_rhema_don_card_head d-flex align-items-center";
        head.append(this._makeLogo(channel), this._makeText("h4", "o_rhema_don_card_name", channel.name));

        const number = document.createElement("div");
        number.className = "o_rhema_don_number d-flex align-items-center";
        number.append(this._makeText("span", "o_rhema_don_number_value o_force_ltr", channel.number));
        number.appendChild(this._makeCopyButton(channel.number));

        card.append(head, number);
        card.appendChild(this._makeDetail(this.wording.holder, channel.holder));
        if (channel.swift) {
            card.appendChild(this._makeDetail(this.wording.swift, channel.swift));
        }
        if (channel.instructions) {
            card.appendChild(this._makeText("p", "o_rhema_don_instructions flex-grow-1", channel.instructions));
        }
        if (channel.ussd_href) {
            const dial = document.createElement("a");
            dial.className = "o_rhema_don_btn o_rhema_don_btn_outline o_rhema_don_dial mt-auto";
            dial.href = channel.ussd_href;
            dial.innerHTML = ICONS.phone;
            dial.appendChild(this._makeText("span", "", `${this.wording.dial} ${channel.ussd}`));
            card.appendChild(dial);
        }
        column.appendChild(card);
        return column;
    },

    _makeLogo(channel) {
        if (channel.logo) {
            const img = document.createElement("img");
            img.className = "o_rhema_don_logo flex-shrink-0";
            img.src = channel.logo;
            img.alt = "";
            img.loading = "lazy";
            return img;
        }
        const initial = this._makeText("span", "o_rhema_don_logo o_rhema_don_logo_text flex-shrink-0",
            channel.name.trim().charAt(0).toUpperCase());
        initial.setAttribute("aria-hidden", "true");
        return initial;
    },

    _makeDetail(label, value) {
        const line = document.createElement("p");
        line.className = "o_rhema_don_detail";
        line.append(this._makeText("span", "o_rhema_don_detail_label", label), this._makeText("span", "", value));
        return line;
    },

    _makeCopyButton(value) {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "o_rhema_don_copy ms-auto";
        button.dataset.value = value;
        this._setCopyState(button, false);
        return button;
    },

    _setCopyState(button, copied) {
        button.innerHTML = copied ? ICONS.check : ICONS.copy;
        button.appendChild(this._makeText("span", "", copied ? this.wording.copied : this.wording.copy));
        button.classList.toggle("o_rhema_don_copied", copied);
    },

    _makeText(tag, className, text) {
        const el = document.createElement(tag);
        el.className = className;
        el.textContent = text;
        return el;
    },

    _renderMessage(list, message) {
        const column = document.createElement("div");
        column.className = "col-12";
        column.appendChild(this._makeText("p", "o_rhema_don_placeholder", message));
        list.replaceChildren(column);
    },

    _fillSelect(name, records) {
        const select = this.formEl.querySelector(`select[name='${name}']`);
        const placeholder = document.createElement("option");
        placeholder.value = "";
        placeholder.textContent = this.wording.choose;
        select.replaceChildren(placeholder);
        for (const record of records) {
            const option = document.createElement("option");
            option.value = record.id;
            option.textContent = record.name;
            select.appendChild(option);
        }
    },

    _renderPhone(phone) {
        const call = this.el.querySelector(".o_rhema_don_call");
        if (!call || !phone) {
            return;
        }
        call.href = `tel:${phone.replace(/[^\d+]/g, "")}`;
        call.querySelector(".o_rhema_don_call_number").textContent = phone;
        call.classList.remove("d-none");
    },

    _readWording() {
        const wording = {
            copy: _t("Copy"),
            copied: _t("Copied"),
            dial: _t("Dial"),
            holder: _t("Name"),
            swift: "SWIFT / BIC",
            choose: _t("Choose…"),
        };
        for (const el of this.el.querySelectorAll(".o_rhema_don_wording [data-wording]")) {
            const text = el.textContent.trim();
            if (text) {
                wording[el.dataset.wording] = text;
            }
        }
        return wording;
    },

    //--------------------------------------------------------------------------
    // Form
    //--------------------------------------------------------------------------

    _requestType() {
        return this.formEl.querySelector("input[name='request_type']:checked").value;
    },

    /** Show the gift fields, and require them, only when reporting a gift. */
    _syncType() {
        const isGift = this._requestType() === "gift";
        for (const el of this.formEl.querySelectorAll(".o_rhema_don_gift_only")) {
            el.classList.toggle("d-none", !isGift);
        }
        this.formEl.querySelector("[name='amount']").required = isGift;
        this.formEl.querySelector("[name='channel_id']").required = isGift;
    },

    //--------------------------------------------------------------------------
    // Handlers
    //--------------------------------------------------------------------------

    async _onCopyClicked(ev) {
        const button = ev.currentTarget;
        const value = button.dataset.value;
        try {
            await navigator.clipboard.writeText(value);
        } catch {
            // The clipboard API needs a secure context; a hidden field still
            // works on a plain http address.
            const field = document.createElement("textarea");
            field.value = value;
            field.setAttribute("readonly", "");
            field.style.position = "fixed";
            field.style.opacity = "0";
            document.body.appendChild(field);
            field.select();
            document.execCommand("copy");
            field.remove();
        }
        this._setCopyState(button, true);
        setTimeout(() => this._setCopyState(button, false), COPIED_DELAY);
    },

    _onOpenClicked(ev) {
        const type = ev.currentTarget.dataset.requestType || "gift";
        this.formEl.querySelector(`input[name='request_type'][value='${type}']`).checked = true;
        this._syncType();
        this.formEl.querySelector(".o_rhema_don_form_feedback").textContent = "";
        this.feedbackEl.textContent = "";
        // Global from the Bootstrap bundle the frontend assets already load.
        Modal.getOrCreateInstance(this.modalEl).show();
    },

    _onTypeChanged() {
        this._syncType();
    },

    async _onFormSubmit(ev) {
        ev.preventDefault();
        const submitEl = this.formEl.querySelector("[type='submit']");
        const formFeedbackEl = this.formEl.querySelector(".o_rhema_don_form_feedback");
        const params = Object.fromEntries(new FormData(this.formEl).entries());

        submitEl.disabled = true;
        formFeedbackEl.textContent = _t("Sending…");
        let result;
        try {
            result = await rpc("/fanomezana/notice", params);
        } catch {
            result = { error: _t("Your message could not be sent. Please try again later.") };
        }
        submitEl.disabled = false;
        formFeedbackEl.textContent = "";

        if (result.error) {
            formFeedbackEl.textContent = result.error;
            return;
        }
        const isGift = params.request_type === "gift";
        this.formEl.reset();
        Modal.getOrCreateInstance(this.modalEl).hide();
        this.feedbackEl.textContent = isGift
            ? _t("Thank you for your gift. Our team will check it and may call you to confirm.")
            : _t("Thank you. Our team will call you soon to arrange your gift.");
    },
});

publicWidget.registry.rhemaDonation = Donation;

export default Donation;
