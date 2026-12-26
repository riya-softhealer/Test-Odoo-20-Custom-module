import base64
import re
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class KName(models.Model):
    _name = "k.name"
    _description = "K-name"
    _rec_name = "sh_name"

    sh_reference = fields.Char(
        string="Reference",
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: _("New"),
    )
    sh_partner_id = fields.Many2one("res.partner", string="Contact Name", required=True)
    sh_name = fields.Char(string="Nickname", required=True)
    sh_email = fields.Char(string="Email")
    sh_phone = fields.Char(string="Phone")
    sh_website = fields.Char(string="Website")
    sh_category_id = fields.Many2many("res.partner.category", string="Contact Tags")
    sh_street = fields.Char(string="Street")
    sh_city = fields.Char(string="City")
    sh_state_id = fields.Many2one(
        "res.country.state",
        string="State",
        domain="[('country_id', '=?', sh_country_id)]",
    )
    sh_zip = fields.Char(string="ZIP")
    sh_country_id = fields.Many2one("res.country", string="Country")
    sh_notes = fields.Text(string="Notes")
    sh_minute = fields.Float(string="Minute")
    sh_hour = fields.Float(string="Hour")
    sh_data = fields.Binary(string="Data")
    sh_file_name = fields.Char(string="File Name")
    sh_file_size = fields.Char(string="File Size", compute="_compute_sh_file_size", store=True)

    @api.onchange("sh_partner_id")
    def _onchange_sh_partner_id(self):
        if not self.sh_partner_id:
            return
        partner = self.sh_partner_id
        if partner.sh_nickname:
            self.sh_name = partner.sh_nickname
        self.sh_email = partner.email
        self.sh_phone = partner.phone
        self.sh_website = partner.website
        self.sh_category_id = partner.category_id
        self.sh_street = partner.street
        self.sh_city = partner.city
        self.sh_state_id = partner.state_id
        self.sh_zip = partner.zip
        self.sh_country_id = partner.country_id

    @api.onchange("sh_country_id")
    def _onchange_sh_country_id(self):
        if self.sh_country_id and self.sh_state_id and self.sh_state_id.country_id != self.sh_country_id:
            self.sh_state_id = False

    @api.onchange("sh_state_id")
    def _onchange_sh_state_id(self):
        if self.sh_state_id and self.sh_state_id.country_id:
            self.sh_country_id = self.sh_state_id.country_id

    @api.depends("sh_data")
    def _compute_sh_file_size(self):
        for rec in self:
            if not rec.sh_data:
                rec.sh_file_size = False
                continue
            size_bytes = len(base64.b64decode(rec.sh_data))
            if size_bytes < 1024:
                rec.sh_file_size = f"{size_bytes} B"
            elif size_bytes < 1024 * 1024:
                rec.sh_file_size = f"{size_bytes / 1024:.2f} KB"
            else:
                rec.sh_file_size = f"{size_bytes / (1024 * 1024):.2f} MB"

    @api.constrains("sh_name")
    def _check_unique_name(self):
        for rec in self:
            if not rec.sh_name:
                continue
            duplicate = self.search(
                [("id", "!=", rec.id), ("sh_name", "=ilike", rec.sh_name.strip())],
                limit=1,
            )
            if duplicate:
                raise ValidationError(
                    _("A record with the name '%s' already exists.", rec.sh_name)
                )

    @api.constrains("sh_partner_id")
    def _check_unique_partner(self):
        for rec in self:
            if not rec.sh_partner_id:
                continue
            duplicate = self.search(
                [("id", "!=", rec.id), ("sh_partner_id", "=", rec.sh_partner_id.id)],
                limit=1,
            )
            if duplicate:
                raise ValidationError(
                    _("The contact '%s' is already linked to another K-name record.", rec.sh_partner_id.display_name)
                )

    @api.constrains("sh_website")
    def _check_website(self):
        url_pattern = re.compile(
            r"^https?://([a-zA-Z0-9-]+\.)+[a-zA-Z]{2,}(/.*)?$"
        )
        for rec in self:
            if not rec.sh_website:
                continue
            url = rec.sh_website.strip()
            if not url_pattern.match(url):
                raise ValidationError(
                    _("Please enter a valid website URL starting with http:// or https://.")
                )
            try:
                req = Request(url, method="HEAD", headers={"User-Agent": "Mozilla/5.0"})
                with urlopen(req, timeout=5) as resp:
                    if resp.status >= 400:
                        raise ValidationError(
                            _("The website '%s' is not reachable (status %s).", url, resp.status)
                        )
            except HTTPError as e:
                if e.code == 405:
                    try:
                        req = Request(url, method="GET", headers={"User-Agent": "Mozilla/5.0"})
                        with urlopen(req, timeout=5) as resp:
                            if resp.status >= 400:
                                raise ValidationError(
                                    _("The website '%s' is not reachable (status %s).", url, resp.status)
                                )
                    except (URLError, HTTPError, TimeoutError) as err:
                        raise ValidationError(
                            _("The website '%s' does not exist or is not reachable: %s", url, err)
                        )
                else:
                    raise ValidationError(
                        _("The website '%s' is not reachable (status %s).", url, e.code)
                    )
            except (URLError, TimeoutError) as err:
                raise ValidationError(
                    _("The website '%s' does not exist or is not reachable: %s", url, err)
                )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("sh_reference", _("New")) == _("New"):
                vals["sh_reference"] = self.env["ir.sequence"].next_by_code("k.name") or _("New")
            if "sh_hour" in vals:
                vals["sh_minute"] = (vals["sh_hour"] or 0.0) * 60.0
        return super().create(vals_list)

    def write(self, vals):
        if "sh_hour" in vals:
            vals = dict(vals, sh_minute=(vals["sh_hour"] or 0.0) * 60.0)
        res = super().write(vals)
        if not self.env.context.get("skip_partner_sync"):
            sync_map = (
                ("sh_email", "email"),
                ("sh_phone", "phone"),
                ("sh_website", "website"),
                ("sh_category_id", "category_id"),
                ("sh_street", "street"),
                ("sh_city", "city"),
                ("sh_state_id", "state_id"),
                ("sh_zip", "zip"),
                ("sh_country_id", "country_id"),
            )
            changed = {p_field: vals[k_field] for k_field, p_field in sync_map if k_field in vals}
            if "sh_name" in vals:
                changed["sh_nickname"] = vals["sh_name"]
            if changed:
                partners = self.mapped("sh_partner_id")
                if partners:
                    partners.sudo().with_context(skip_k_name_sync=True).write(changed)
        return res
