from odoo import fields, models


class KName(models.Model):
    _name = "k.name"
    _description = "K-name"

    name = fields.Char(string="K-name:", required=True)
