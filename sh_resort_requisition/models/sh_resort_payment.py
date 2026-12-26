from odoo import _, fields, models
from odoo.exceptions import UserError


class ShResortPayment(models.Model):
    _name = "sh.resort.payment"
    _description = "Resort Payment Tracker"
    _order = "sh_date desc, id desc"

    sh_requisition_id = fields.Many2one(
        "sh.resort.requisition",
        string="Requisition",
        required=True,
        ondelete="cascade",
    )
    sh_currency_id = fields.Many2one(
        related="sh_requisition_id.sh_currency_id",
        readonly=True,
    )
    sh_payment_mode = fields.Selection(
        [("cheque", "Cheque"), ("online", "Online")],
        string="Payment Mode",
        required=True,
        default="cheque",
    )
    sh_amount = fields.Monetary(
        string="Amount",
        currency_field="sh_currency_id",
        required=True,
    )
    sh_date = fields.Date(
        string="Payment Date",
        required=True,
        default=fields.Date.context_today,
    )
    sh_reference = fields.Char(string="Reference", required=True)
    sh_state = fields.Selection(
        [
            ("draft", "Pending"),
            ("validated", "Validated"),
            ("rejected", "Rejected"),
        ],
        string="Status",
        default="draft",
        readonly=True,
    )
    sh_validated_by_id = fields.Many2one(
        "res.users",
        string="Validated By",
        readonly=True,
    )
    sh_validated_date = fields.Datetime(
        string="Validated Date",
        readonly=True,
    )

    def action_validate(self):
        if not self.env.user.has_group("sh_resort_requisition.group_hos_finance"):
            raise UserError(_("Only HOS Finance can validate payments."))
        self.write({
            "sh_state": "validated",
            "sh_validated_by_id": self.env.user.id,
            "sh_validated_date": fields.Datetime.now(),
        })

    def action_reject(self):
        if not self.env.user.has_group("sh_resort_requisition.group_hos_finance"):
            raise UserError(_("Only HOS Finance can reject payments."))
        self.write({"sh_state": "rejected"})
