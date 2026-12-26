from odoo import _, fields, models
from odoo.exceptions import UserError


class SaleOrder(models.Model):
    _inherit = "sale.order"

    sh_requisition_id = fields.Many2one(
        "sh.resort.requisition",
        string="Resort Requisition",
        readonly=True,
        copy=False,
    )
    sh_credit_pending_warning = fields.Boolean(
        related="sh_requisition_id.sh_credit_pending_warning",
    )

    def action_confirm(self):
        for order in self:
            req = order.sh_requisition_id
            if req and not req.sh_credit_approved:
                if req.sh_validated_paid < req.sh_required_advance:
                    raise UserError(
                        _(
                            "Cannot confirm Sale Order %s: validated payments (%.2f) are less than the required advance (%.2f), and Credit is not approved.",
                            order.name,
                            req.sh_validated_paid,
                            req.sh_required_advance,
                        )
                    )
        res = super().action_confirm()
        for order in self:
            if order.sh_requisition_id and order.sh_requisition_id.sh_state in ("quotation_sent", "po_received"):
                order.sh_requisition_id.sh_state = "confirmed"
        return res


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    sh_requisition_id = fields.Many2one(
        related="order_id.sh_requisition_id",
        string="Resort Request",
        store=True,
    )
    sh_resort_id = fields.Many2one(
        related="order_id.sh_requisition_id.sh_resort_id",
        string="Resort Name",
        store=True,
    )
    sh_resort_po_ref = fields.Char(
        related="order_id.sh_requisition_id.sh_resort_po_ref",
        string="Resort PO",
    )
    sh_advance_paid = fields.Monetary(
        related="order_id.sh_requisition_id.sh_validated_paid",
        string="Advance Details",
        currency_field="currency_id",
    )
    sh_order_date = fields.Datetime(
        related="order_id.date_order",
        string="Sale Order Date",
    )
    sh_eta_date = fields.Datetime(
        related="order_id.commitment_date",
        string="ETA",
    )
    sh_balance_qty = fields.Float(
        string="Balance Qty",
        compute="_compute_sh_eta_fields",
    )
    sh_delivery_names = fields.Char(
        string="Delivery No.",
        compute="_compute_sh_eta_fields",
    )
    sh_delivery_date = fields.Datetime(
        string="Delivery Date",
        compute="_compute_sh_eta_fields",
    )
    sh_invoice_names = fields.Char(
        string="Invoice No.",
        compute="_compute_sh_eta_fields",
    )
    sh_invoice_date = fields.Date(
        string="Invoice Date",
        compute="_compute_sh_eta_fields",
    )

    def _compute_sh_eta_fields(self):
        for line in self:
            line.sh_balance_qty = max(line.product_uom_qty - line.qty_delivered, 0.0)
            done_pickings = line.order_id.picking_ids.filtered(lambda p: p.state == "done")
            line.sh_delivery_names = ", ".join(done_pickings.mapped("name")) if done_pickings else ""
            line.sh_delivery_date = done_pickings[:1].date_done if done_pickings else False
            posted_invoices = line.order_id.invoice_ids.filtered(lambda m: m.state == "posted")
            line.sh_invoice_names = ", ".join(posted_invoices.mapped("name")) if posted_invoices else ""
            line.sh_invoice_date = posted_invoices[:1].invoice_date if posted_invoices else False
