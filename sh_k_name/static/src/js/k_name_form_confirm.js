/** @odoo-module **/

import { ConfirmationDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { FormController } from "@web/views/form/form_controller";
import { patch } from "@web/core/utils/patch";

const SYNC_FIELDS = [
    "sh_name",
    "sh_email",
    "sh_phone",
    "sh_website",
    "sh_category_id",
    "sh_street",
    "sh_city",
    "sh_state_id",
    "sh_zip",
    "sh_country_id",
];

patch(FormController.prototype, {
    async save(params) {
        const record = this.model.root;
        if (
            record &&
            record.resModel === "k.name" &&
            !record.isNew &&
            record.data.sh_partner_id
        ) {
            const changes = record._changes || {};
            const hasContactChanges = SYNC_FIELDS.some((f) => f in changes);
            if (hasContactChanges) {
                const partner = record.data.sh_partner_id;
                const partnerName = Array.isArray(partner)
                    ? partner[1]
                    : partner.display_name || "contact";
                const confirmed = await new Promise((resolve) => {
                    this.env.services.dialog.add(ConfirmationDialog, {
                        body: `Are you sure you want to update the ${partnerName} details?`,
                        confirmLabel: "Yes",
                        cancelLabel: "No",
                        confirm: () => resolve(true),
                        cancel: () => resolve(false),
                    });
                });
                if (!confirmed) {
                    await record.discard();
                    return false;
                }
            }
        }
        return super.save(params);
    },
});
