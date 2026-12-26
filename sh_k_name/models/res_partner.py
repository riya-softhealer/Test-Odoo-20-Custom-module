from odoo import api, fields, models

SYNC_FIELDS = (
    ("email", "sh_email"),
    ("phone", "sh_phone"),
    ("website", "sh_website"),
    ("category_id", "sh_category_id"),
    ("street", "sh_street"),
    ("city", "sh_city"),
    ("state_id", "sh_state_id"),
    ("zip", "sh_zip"),
    ("country_id", "sh_country_id"),
)


class ResPartner(models.Model):
    _inherit = "res.partner"

    sh_k_name_ids = fields.One2many("k.name", "sh_partner_id", string="K-names")
    sh_has_k_name = fields.Boolean(
        string="Has K-name",
        compute="_compute_sh_has_k_name",
        store=True,
    )
    sh_nickname = fields.Char(string="Nickname")

    @api.depends("sh_k_name_ids")
    def _compute_sh_has_k_name(self):
        for rec in self:
            rec.sh_has_k_name = bool(rec.sh_k_name_ids)

    @api.model
    def _cron_check_missing_k_name(self):
        partners = self.search([
            ("sh_nickname", "!=", False),
            ("sh_nickname", "!=", ""),
            ("sh_has_k_name", "=", False),
        ])
        for partner in partners:
            partner.message_post(
                body="this record k-name record is not created",
                subtype_xmlid="mail.mt_note",
            )
            partner.activity_schedule(
                "mail.mail_activity_data_todo",
                summary="Create K-name record",
            )

    def write(self, vals):
        res = super().write(vals)
        changed = {k_field: vals[p_field] for p_field, k_field in SYNC_FIELDS if p_field in vals}
        if "sh_nickname" in vals and vals["sh_nickname"]:
            changed["sh_name"] = vals["sh_nickname"]
        if changed and not self.env.context.get("skip_k_name_sync"):
            k_names = self.env["k.name"].sudo().search([("sh_partner_id", "in", self.ids)])
            if k_names:
                k_names.with_context(skip_partner_sync=True).write(changed)
        return res
