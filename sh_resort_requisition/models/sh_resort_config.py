from odoo import fields, models


class ShResortConfig(models.Model):
    _name = "sh.resort.config"
    _description = "Resort Configuration"
    _rec_name = "sh_name"

    sh_name = fields.Char(string="Resort Name", required=True)
    sh_company_id = fields.Many2one(
        "res.company",
        string="Company",
        required=True,
        default=lambda self: self.env.company,
    )
    sh_partner_id = fields.Many2one(
        "res.partner",
        string="Resort Customer",
        required=True,
    )
    sh_manager_user_id = fields.Many2one(
        "res.users",
        string="Purchase Manager",
    )
    sh_director_user_id = fields.Many2one(
        "res.users",
        string="Director of Finance",
    )
    sh_product_ids = fields.Many2many(
        "product.product",
        "sh_resort_config_product_rel",
        "resort_id",
        "product_id",
        string="Allowed Catalogue Products",
    )
    active = fields.Boolean(default=True)
