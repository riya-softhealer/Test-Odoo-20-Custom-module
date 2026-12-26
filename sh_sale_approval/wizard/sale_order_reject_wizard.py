from odoo import fields, models


class SaleOrderRejectWizard(models.TransientModel):
    _name = "sale.order.reject.wizard"
    _description = "Sale Order Reject Wizard"

    sh_order_id = fields.Many2one("sale.order", string="Sale Order", required=True)
    sh_reason = fields.Text(string="Rejection Reason", required=True)

    def action_confirm_reject(self):
        self.ensure_one()
        self.sh_order_id.write({"sh_rejection_reason": self.sh_reason})
        return self.sh_order_id._action_cancel()
