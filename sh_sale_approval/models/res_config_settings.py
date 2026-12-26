from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    sh_so_approval_limit = fields.Float(
        related="company_id.sh_so_approval_limit",
        readonly=False,
        string="Sale Order Approval Limit",
    )
    sh_so_approver_ids = fields.Many2many(
        related="company_id.sh_so_approver_ids",
        readonly=False,
        string="Sale Order Approvers",
    )
