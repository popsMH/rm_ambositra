/** @odoo-module **/

import { Component } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { standardFieldProps } from "@web/views/fields/standard_field_props";

// The minutes worth offering. A programme starts on the quarter or the half
// hour; anything finer is noise in a schedule read off a page.
const MINUTE_STEP = 5;
const HOURS = [...Array(12).keys()].map((i) => i + 1);

const pad = (n) => String(n).padStart(2, "0");

/**
 * Split a time held as a number of hours into the three things the picker shows.
 */
export function timeParts(value) {
    const abs = Math.abs(value || 0);
    let hour = Math.floor(abs);
    let minute = Math.round((abs - hour) * 60);
    if (minute === 60) {
        minute = 0;
        hour += 1;
    }
    hour = hour % 24;
    return { hour12: hour % 12 || 12, minute, meridiem: hour < 12 ? "am" : "pm" };
}

/**
 * Write a time the way the reader's language does.
 *
 * Malagasy tells the morning from the afternoon the way English does, with a
 * word after a twelve-hour clock, and that is not what the locale data holds
 * for it. The whole pattern is therefore a single translatable term: a language
 * written on a 24-hour clock translates it to "%(time24)s" alone and no period
 * is shown.
 */
export function formatMeridiemTime(value) {
    const { hour12, minute, meridiem } = timeParts(value);
    const hour24 = (hour12 % 12) + (meridiem === "pm" ? 12 : 0);
    return _t("%(time12)s %(period)s", {
        time12: `${hour12}:${pad(minute)}`,
        time24: `${pad(hour24)}:${pad(minute)}`,
        period: meridiem === "am" ? _t("AM") : _t("PM"),
    });
}

export class FloatTimePickerField extends Component {
    static template = "rm_radio.FloatTimePickerField";
    static props = { ...standardFieldProps };

    get parts() {
        return timeParts(this.props.record.data[this.props.name]);
    }

    get formatted() {
        return formatMeridiemTime(this.props.record.data[this.props.name]);
    }

    get hours() {
        return HOURS;
    }

    /**
     * A time already on the record that the step would not offer keeps its own
     * entry, so opening the picker can never quietly round someone's programme.
     */
    get minutes() {
        const stepped = [];
        for (let m = 0; m < 60; m += MINUTE_STEP) {
            stepped.push(m);
        }
        const { minute } = this.parts;
        if (!stepped.includes(minute)) {
            stepped.push(minute);
            stepped.sort((a, b) => a - b);
        }
        return stepped;
    }

    get meridiems() {
        return [
            ["am", _t("AM")],
            ["pm", _t("PM")],
        ];
    }

    label(minute) {
        return pad(minute);
    }

    _update({ hour12, minute, meridiem }) {
        const parts = this.parts;
        const hour = (hour12 ?? parts.hour12) % 12;
        const period = meridiem ?? parts.meridiem;
        const value = hour + (period === "pm" ? 12 : 0) + (minute ?? parts.minute) / 60;
        return this.props.record.update({ [this.props.name]: value });
    }

    onHourChange(ev) {
        this._update({ hour12: parseInt(ev.target.value, 10) });
    }

    onMinuteChange(ev) {
        this._update({ minute: parseInt(ev.target.value, 10) });
    }

    onMeridiemChange(ev) {
        this._update({ meridiem: ev.target.value });
    }
}

export const floatTimePickerField = {
    component: FloatTimePickerField,
    displayName: _t("Time (morning / afternoon)"),
    supportedTypes: ["float"],
    isEmpty: () => false,
};

registry.category("fields").add("float_time_picker", floatTimePickerField);
