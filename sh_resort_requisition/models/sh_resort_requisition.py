from odoo import _, api, fields, models
from odoo.exceptions import UserError


class ShResortRequisition(models.Model):
    _name = "sh.resort.requisition"
    _description = "Resort Purchase Requisition"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "id desc"
    _rec_name = "sh_name"

    sh_name = fields.Char(
        string="Requisition Number",
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: _("New"),
    )
    sh_resort_id = fields.Many2one(
        "sh.resort.config",
        string="Resort",
        required=True,
        tracking=True,
    )
    sh_partner_id = fields.Many2one(
        related="sh_resort_id.sh_partner_id",
        string="Customer",
        store=True,
    )
    sh_company_id = fields.Many2one(
        related="sh_resort_id.sh_company_id",
        string="Company",
        store=True,
    )
    sh_requested_by_id = fields.Many2one(
        "res.users",
        string="Requested By",
        default=lambda self: self.env.user,
        readonly=True,
    )
    sh_date = fields.Date(
        string="Requisition Date",
        default=fields.Date.context_today,
        required=True,
    )
    sh_state = fields.Selection(
        [
            ("draft", "Draft"),
            ("awaiting_director", "Awaiting Director"),
            ("submitted", "Submitted"),
            ("quotation_sent", "Quotation Sent"),
            ("po_received", "PO Received"),
            ("confirmed", "Order Confirmed"),
            ("delivered", "Delivered"),
            ("invoiced", "Invoiced"),
            ("closed", "Closed"),
            ("rejected", "Rejected"),
        ],
        string="Stage",
        default="draft",
        tracking=True,
    )
    sh_line_ids = fields.One2many(
        "sh.resort.requisition.line",
        "sh_requisition_id",
        string="Requisition Lines",
    )
    sh_director_note = fields.Text(string="Director Decision Note", readonly=True)
    sh_sale_order_id = fields.Many2one(
        "sale.order",
        string="Sales Order",
        readonly=True,
        copy=False,
    )
    sh_currency_id = fields.Many2one(
        related="sh_sale_order_id.currency_id",
        readonly=True,
    )
    sh_advance_percent = fields.Float(
        string="Required Advance (%)",
        default=0.0,
    )
    sh_eta_date = fields.Datetime(
        related="sh_sale_order_id.commitment_date",
        string="Expected Delivery (ETA)",
        readonly=False,
    )
    sh_required_advance = fields.Monetary(
        string="Required Advance Amount",
        currency_field="sh_currency_id",
        compute="_compute_sh_required_advance",
        store=True,
    )
    sh_note_to_resort = fields.Text(string="Note to Resort")
    sh_resort_po_ref = fields.Char(string="Resort PO Reference")
    sh_resort_po_pdf = fields.Binary(string="Resort PO (PDF)")
    sh_resort_po_filename = fields.Char(string="PO Filename")
    sh_payment_ids = fields.One2many(
        "sh.resort.payment",
        "sh_requisition_id",
        string="Payments",
    )
    sh_order_total = fields.Monetary(
        related="sh_sale_order_id.amount_total",
        string="Order Total",
        currency_field="sh_currency_id",
    )
    sh_validated_paid = fields.Monetary(
        string="Validated Paid",
        currency_field="sh_currency_id",
        compute="_compute_payment_totals",
        store=True,
    )
    sh_paid_percent = fields.Float(
        string="Paid (%)",
        compute="_compute_payment_totals",
        store=True,
    )
    sh_balance = fields.Monetary(
        string="Balance",
        currency_field="sh_currency_id",
        compute="_compute_payment_totals",
        store=True,
    )
    sh_advance_remaining = fields.Monetary(
        string="Advance Still Needed",
        currency_field="sh_currency_id",
        compute="_compute_payment_totals",
        store=True,
    )
    sh_credit_approved = fields.Boolean(
        string="Credit Approved",
        readonly=True,
        copy=False,
        tracking=True,
    )
    sh_credit_approved_by_id = fields.Many2one(
        "res.users",
        string="Credit Approved By",
        readonly=True,
    )
    sh_credit_approved_date = fields.Datetime(
        string="Credit Approved Date",
        readonly=True,
    )
    sh_credit_pending_warning = fields.Boolean(
        compute="_compute_sh_credit_pending_warning",
    )

    @api.depends("sh_advance_percent", "sh_order_total")
    def _compute_sh_required_advance(self):
        for rec in self:
            rec.sh_required_advance = (rec.sh_order_total * rec.sh_advance_percent) / 100.0

    @api.depends("sh_payment_ids.sh_amount", "sh_payment_ids.sh_state", "sh_sale_order_id.amount_total")
    def _compute_payment_totals(self):
        for rec in self:
            validated = sum(
                rec.sh_payment_ids.filtered(lambda p: p.sh_state == "validated").mapped("sh_amount")
            )
            total = rec.sh_sale_order_id.amount_total if rec.sh_sale_order_id else 0.0
            rec.sh_validated_paid = validated
            rec.sh_balance = max(total - validated, 0.0)
            rec.sh_advance_remaining = max(rec.sh_required_advance - validated, 0.0)
            rec.sh_paid_percent = (validated / total * 100.0) if total else 0.0

    @api.depends("sh_credit_approved", "sh_balance")
    def _compute_sh_credit_pending_warning(self):
        for rec in self:
            rec.sh_credit_pending_warning = bool(rec.sh_credit_approved and rec.sh_balance > 0)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("sh_name", _("New")) == _("New"):
                vals["sh_name"] = self.env["ir.sequence"].next_by_code("sh.resort.requisition") or _("New")
        return super().create(vals_list)

    def action_submit(self):
        for rec in self:
            if not rec.sh_line_ids:
                raise UserError(_("Please add at least one product line before submitting."))
            if rec.sh_resort_id.sh_director_user_id:
                rec.sh_state = "awaiting_director"
            else:
                rec.sh_state = "submitted"

    def action_director_approve(self):
        for rec in self:
            rec.sh_state = "submitted"

    def action_director_reject(self):
        for rec in self:
            rec.sh_state = "rejected"

    def action_create_quotation(self):
        self.ensure_one()
        if self.sh_sale_order_id:
            return self.action_view_sale_order()
        lines = [
            (0, 0, {
                "product_id": line.sh_product_id.id,
                "product_uom_qty": line.sh_qty,
            })
            for line in self.sh_line_ids
        ]
        so = self.env["sale.order"].create({
            "partner_id": self.sh_partner_id.id,
            "company_id": self.sh_company_id.id,
            "sh_requisition_id": self.id,
            "order_line": lines,
        })
        self.sh_sale_order_id = so.id
        return self.action_view_sale_order()

    def action_publish_quotation(self):
        for rec in self:
            if not rec.sh_sale_order_id:
                raise UserError(_("Please create a quotation first."))
            rec.sh_state = "quotation_sent"

    def action_accept_quotation(self):
        for rec in self:
            if not rec.sh_resort_po_ref or not rec.sh_resort_po_pdf:
                raise UserError(_("Please enter the Resort PO Reference and upload the PO PDF."))
            if rec.sh_sale_order_id:
                rec.sh_sale_order_id.client_order_ref = rec.sh_resort_po_ref
            rec.sh_state = "po_received"

    def action_approve_credit(self):
        if not self.env.user.has_group("sh_resort_requisition.group_hos_finance"):
            raise UserError(_("Only HOS Finance can approve credit release."))
        self.write({
            "sh_credit_approved": True,
            "sh_credit_approved_by_id": self.env.user.id,
            "sh_credit_approved_date": fields.Datetime.now(),
        })

    def action_view_sale_order(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "res_model": "sale.order",
            "view_mode": "form",
            "res_id": self.sh_sale_order_id.id,
        }
