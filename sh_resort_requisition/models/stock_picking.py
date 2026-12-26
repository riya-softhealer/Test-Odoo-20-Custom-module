from odoo import _, models
from odoo.exceptions import UserError


class StockPicking(models.Model):
    _inherit = "stock.picking"

    def _get_report_base_filename(self):
        self.ensure_one()
        return f"Delivery_{self.name}"

    def button_validate(self):
        for picking in self:
            req = picking.sale_id.sh_requisition_id if picking.sale_id else False
            if req and not req.sh_credit_approved:
                if req.sh_validated_paid < req.sh_required_advance:
                    raise UserError(
                        _(
                            "Cannot validate delivery %s: validated payments (%.2f) are less than the required advance (%.2f), and Credit is not approved.",
                            picking.name,
                            req.sh_validated_paid,
                            req.sh_required_advance,
                        )
                    )
        return super().button_validate()
