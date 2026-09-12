/** @odoo-module **/

import { registry } from "@web/core/registry";
import { BinaryField, binaryField } from "@web/views/fields/binary/binary_field";
import { _t } from "@web/core/l10n/translation";
import { onWillUnmount, onWillUpdateProps } from "@odoo/owl";

/**
 * Binary field for a testimony recording.
 *
 * Adds two things a reviewer needs and the plain binary field does not: the
 * length of the file, read from its metadata so nobody has to type it, and a
 * player, so a submission can be listened to before it is validated.
 */
export class TestimonyAudioField extends BinaryField {
    static template = "rm_testimonies.TestimonyAudioField";
    static props = {
        ...BinaryField.props,
        durationField: { type: String, optional: true },
    };

    setup() {
        super.setup();
        this.objectUrl = null;
        // Which record the blob above belongs to. The form reuses one field
        // component as the pager moves along, so without this the recording
        // just chosen would go on showing under every testimony after it.
        this.objectUrlResId = null;
        onWillUpdateProps((nextProps) => {
            if (nextProps.record.resId !== this.props.record.resId) {
                this._releaseObjectUrl();
            }
        });
        onWillUnmount(() => this._releaseObjectUrl());
    }

    /**
     * Source the player reads: the file just chosen, otherwise the stored one.
     *
     * The module's own route is used rather than /web/content because it sets a
     * real audio mimetype, where /web/content falls back to octet-stream and
     * leaves the browser to guess. It serves a testimony still under review to
     * whoever may read the record, so a reviewer can listen before deciding.
     */
    get audioSrc() {
        const { record, name } = this.props;
        if (!record.data[name]) {
            return null;
        }
        if (this.objectUrl && this.objectUrlResId === record.resId) {
            return this.objectUrl;
        }
        if (!record.resId) {
            return null;
        }
        return `/fijoroana-vavolombelona/audio/${record.resId}?v=${
            record.data.write_date || ""
        }`;
    }

    /**
     * @override
     */
    async update({ data, name }) {
        this._releaseObjectUrl();
        await super.update(...arguments);

        const { durationField, record } = this.props;
        if (!durationField || !(durationField in record.fields)) {
            return;
        }
        if (!data) {
            return record.update({ [durationField]: 0 });
        }
        const duration = await this._measureChosenFile(data, name);
        // Nothing readable means leaving the field alone: the server parses the
        // file on save as well, and the card simply hides an unset duration.
        if (duration) {
            await record.update({ [durationField]: duration });
        }
    }

    /**
     * Read the length of the file the user just chose.
     *
     * The blob URL is kept afterwards rather than revoked: the player above the
     * field plays it, so the reviewer hears the recording before saving.
     *
     * @param {string} data base64 payload of the chosen file
     * @param {string} name its filename, only used to guess a mimetype
     * @returns {Promise<number>} length in whole seconds, 0 when unreadable
     */
    _measureChosenFile(data, name) {
        try {
            const bytes = Uint8Array.from(atob(data), (char) => char.charCodeAt(0));
            const blob = new Blob([bytes], { type: this._mimetype(name) });
            this.objectUrl = URL.createObjectURL(blob);
            this.objectUrlResId = this.props.record.resId;
        } catch {
            return Promise.resolve(0);
        }
        return new Promise((resolve) => {
            const probe = new Audio();
            probe.addEventListener("loadedmetadata", () =>
                resolve(isFinite(probe.duration) ? Math.round(probe.duration) : 0)
            );
            probe.addEventListener("error", () => resolve(0));
            probe.preload = "metadata";
            probe.src = this.objectUrl;
        });
    }

    _mimetype(name) {
        const extension = (name || "").split(".").pop().toLowerCase();
        return {
            mp3: "audio/mpeg",
            m4a: "audio/mp4",
            mp4: "audio/mp4",
            aac: "audio/aac",
            ogg: "audio/ogg",
            oga: "audio/ogg",
            opus: "audio/ogg",
            wav: "audio/wav",
            webm: "audio/webm",
        }[extension] || "audio/mpeg";
    }

    _releaseObjectUrl() {
        if (this.objectUrl) {
            URL.revokeObjectURL(this.objectUrl);
            this.objectUrl = null;
        }
        this.objectUrlResId = null;
    }
}

export const testimonyAudioField = {
    ...binaryField,
    component: TestimonyAudioField,
    displayName: _t("Testimony Audio"),
    supportedTypes: ["binary"],
    extractProps: ({ attrs, options }) => ({
        ...binaryField.extractProps({ attrs, options }),
        durationField: options.duration_field,
    }),
    supportedOptions: [
        ...binaryField.supportedOptions,
        {
            label: _t("Field filled with the recording's length in seconds"),
            name: "duration_field",
            type: "field",
            availableTypes: ["integer"],
        },
    ],
};

registry.category("fields").add("testimony_audio", testimonyAudioField);
