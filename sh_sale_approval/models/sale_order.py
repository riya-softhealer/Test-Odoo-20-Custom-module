from odoo import _, api, fields, models
from odoo.exceptions import UserError


class SaleOrder(models.Model):
    _inherit = "sale.order"

    state = fields.Selection(
        selection_add=[("waiting_approval", "Waiting Approval")],
        ondelete={"waiting_approval": "set default"},
    )
    sh_rejection_reason = fields.Text(
        string="Rejection Reason",
        readonly=True,
        copy=False,
    )
    sh_is_so_approver = fields.Boolean(
        compute="_compute_sh_is_so_approver",
    )

    @api.depends("company_id.sh_so_approver_ids")
    def _compute_sh_is_so_approver(self):
        user = self.env.user
        for order in self:
            order.sh_is_so_approver = user in order.company_id.sh_so_approver_ids

    def _compute_rental_status(self):
        waiting = self.filtered(lambda o: o.state == "waiting_approval")
        for order in waiting:
            order.rental_status = "draft"
        others = self - waiting
        if others:
            super(SaleOrder, others)._compute_rental_status()

    def action_confirm(self):
        if self.env.context.get("skip_so_approval"):
            return super().action_confirm()
        to_approve = self.filtered(
            lambda o: o.state in ("draft", "sent")
            and o.company_id.sh_so_approval_limit > 0
            and o.amount_total > o.company_id.sh_so_approval_limit
        )
        if to_approve:
            to_approve.write({"state": "waiting_approval"})
        remaining = self - to_approve
        if remaining:
            return super(SaleOrder, remaining).action_confirm()
        return True

    def action_approve(self):
        for order in self:
            if self.env.user not in order.company_id.sh_so_approver_ids:
                raise UserError(_("You are not authorized to approve this Sale Order."))
        self.filtered(lambda o: o.state == "waiting_approval").write({"state": "draft"})
        return self.with_context(skip_so_approval=True).action_confirm()

    def action_reject(self):
        self.ensure_one()
        if self.env.user not in self.company_id.sh_so_approver_ids:
            raise UserError(_("You are not authorized to reject this Sale Order."))
        return {
            "name": _("Reject Sale Order"),
            "type": "ir.actions.act_window",
            "res_model": "sale.order.reject.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {"default_sh_order_id": self.id},
        }
