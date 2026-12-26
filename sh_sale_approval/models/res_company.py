from odoo import fields, models


class ResCompany(models.Model):
    _inherit = "res.company"

    sh_so_approval_limit = fields.Float(
        string="Sale Order Approval Limit",
        default=0.0,
    )
    sh_so_approver_ids = fields.Many2many(
        "res.users",
        "sh_res_company_so_approver_rel",
        "company_id",
        "user_id",
        string="Sale Order Approvers",
    )
