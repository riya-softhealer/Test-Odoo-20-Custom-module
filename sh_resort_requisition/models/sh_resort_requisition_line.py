from odoo import fields, models


class ShResortRequisitionLine(models.Model):
    _name = "sh.resort.requisition.line"
    _description = "Resort Purchase Requisition Line"

    sh_requisition_id = fields.Many2one(
        "sh.resort.requisition",
        string="Requisition",
        required=True,
        ondelete="cascade",
    )
    sh_resort_id = fields.Many2one(
        related="sh_requisition_id.sh_resort_id",
        string="Resort",
        store=True,
    )
    sh_date = fields.Date(
        related="sh_requisition_id.sh_date",
        string="Requisition Date",
        store=True,
    )
    sh_requested_by_id = fields.Many2one(
        related="sh_requisition_id.sh_requested_by_id",
        string="Ordered By",
        store=True,
    )
    sh_state = fields.Selection(
        related="sh_requisition_id.sh_state",
        string="Stage",
        store=True,
    )
    sh_allowed_product_ids = fields.Many2many(
        related="sh_requisition_id.sh_resort_id.sh_product_ids",
    )
    sh_product_id = fields.Many2one(
        "product.product",
        string="Product",
        required=True,
        domain="[('id', 'in', sh_allowed_product_ids)]",
    )
    sh_uom_id = fields.Many2one(
        related="sh_product_id.uom_id",
        string="Unit",
        readonly=True,
    )
    sh_description = fields.Text(
        related="sh_product_id.description_sale",
        string="Specification",
        readonly=True,
    )
    sh_image = fields.Image(
        related="sh_product_id.image_128",
        string="Picture",
        readonly=True,
    )
    sh_qty = fields.Float(
        string="Quantity",
        default=1.0,
        required=True,
    )
