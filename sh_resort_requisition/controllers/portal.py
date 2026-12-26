import base64

from odoo import http
from odoo.http import request
from odoo.addons.portal.controllers.portal import CustomerPortal


class ResortPortal(CustomerPortal):

    def _prepare_home_portal_values(self, counters):
        values = super()._prepare_home_portal_values(counters)
        if "resort_count" in counters:
            resort = self._get_user_resort()
            values["resort_count"] = (
                request.env["sh.resort.requisition"]
                .sudo()
                .search_count([("sh_resort_id", "=", resort.id)])
                if resort
                else 0
            )
        return values

    def _get_user_resort(self):
        user = request.env.user
        return request.env["sh.resort.config"].sudo().search([
            "|",
            ("sh_manager_user_id", "=", user.id),
            ("sh_director_user_id", "=", user.id),
        ], limit=1)

    @http.route(["/my/resort"], type="http", auth="user", website=True)
    def portal_my_resort_requests(self, **kw):
        resort = self._get_user_resort()
        reqs = request.env["sh.resort.requisition"].sudo().search([
            ("sh_resort_id", "=", resort.id)
        ]) if resort else request.env["sh.resort.requisition"].sudo()
        return request.render("sh_resort_requisition.portal_resort_list", {
            "resort": resort,
            "requisitions": reqs,
            "page_name": "resort_requests",
        })

    @http.route(["/my/resort/new"], type="http", auth="user", website=True, methods=["GET", "POST"])
    def portal_new_resort_request(self, **post):
        resort = self._get_user_resort()
        if not resort:
            return request.redirect("/my/resort")
        if request.httprequest.method == "POST":
            lines = []
            for product in resort.sh_product_ids:
                qty_str = post.get(f"qty_{product.id}", "0")
                try:
                    qty = float(qty_str or 0)
                except ValueError:
                    qty = 0
                if qty > 0:
                    lines.append((0, 0, {
                        "sh_product_id": product.id,
                        "sh_qty": qty,
                    }))
            if lines:
                req = request.env["sh.resort.requisition"].sudo().create({
                    "sh_resort_id": resort.id,
                    "sh_requested_by_id": request.env.user.id,
                    "sh_line_ids": lines,
                })
                req.action_submit()
                return request.redirect(f"/my/resort/{req.id}")
        products_data = [
            {
                "id": p.id,
                "name": p.display_name,
                "code": p.default_code or "",
                "categ_id": p.categ_id.id or 0,
                "categ_name": p.categ_id.name or "",
                "spec": p.description_sale or "",
                "uom": p.uom_id.name or "",
                "image": p.image_128,
            }
            for p in resort.sudo().sh_product_ids
        ]
        categories = [
            {"id": c.id, "name": c.name}
            for c in resort.sudo().sh_product_ids.mapped("categ_id")
        ]
        return request.render("sh_resort_requisition.portal_resort_new", {
            "resort": resort,
            "resort_name": resort.sudo().sh_name,
            "products": products_data,
            "categories": categories,
            "page_name": "resort_new",
        })

    @http.route(["/my/resort/<int:req_id>"], type="http", auth="user", website=True)
    def portal_resort_detail(self, req_id, **kw):
        resort = self._get_user_resort()
        req = request.env["sh.resort.requisition"].sudo().browse(req_id)
        if not req.exists() or req.sh_resort_id != resort:
            return request.redirect("/my/resort")
        is_director = resort.sh_director_user_id == request.env.user
        return request.render("sh_resort_requisition.portal_resort_detail", {
            "req": req,
            "resort": resort,
            "is_director": is_director,
            "page_name": "resort_detail",
        })

    @http.route(["/my/resort/<int:req_id>/approve"], type="http", auth="user", website=True, methods=["POST"])
    def portal_resort_approve(self, req_id, **post):
        resort = self._get_user_resort()
        req = request.env["sh.resort.requisition"].sudo().browse(req_id)
        if req.exists() and req.sh_resort_id == resort and resort.sh_director_user_id == request.env.user:
            req.action_director_approve()
        return request.redirect(f"/my/resort/{req_id}")

    @http.route(["/my/resort/<int:req_id>/pdf/quotation"], type="http", auth="user", website=True)
    def portal_resort_pdf_quotation(self, req_id, download=False, **kw):
        resort = self._get_user_resort()
        req = request.env["sh.resort.requisition"].sudo().browse(req_id)
        if not req.exists() or req.sh_resort_id != resort or not req.sh_sale_order_id:
            return request.redirect("/my/resort")
        return self._show_report(
            model=req.sh_sale_order_id,
            report_type="pdf",
            report_ref="sale.action_report_saleorder",
            download=bool(download),
        )

    @http.route(["/my/resort/<int:req_id>/pdf/delivery/<int:picking_id>"], type="http", auth="user", website=True)
    def portal_resort_pdf_delivery(self, req_id, picking_id, download=False, **kw):
        resort = self._get_user_resort()
        req = request.env["sh.resort.requisition"].sudo().browse(req_id)
        picking = request.env["stock.picking"].sudo().browse(picking_id)
        if (
            not req.exists()
            or req.sh_resort_id != resort
            or not picking.exists()
            or picking not in req.sh_sale_order_id.picking_ids
            or picking.state != "done"
        ):
            return request.redirect("/my/resort")
        return self._show_report(
            model=picking,
            report_type="pdf",
            report_ref="stock.action_report_delivery",
            download=bool(download),
        )

    @http.route(["/my/resort/<int:req_id>/pdf/invoice/<int:invoice_id>"], type="http", auth="user", website=True)
    def portal_resort_pdf_invoice(self, req_id, invoice_id, download=False, **kw):
        resort = self._get_user_resort()
        req = request.env["sh.resort.requisition"].sudo().browse(req_id)
        invoice = request.env["account.move"].sudo().browse(invoice_id)
        if (
            not req.exists()
            or req.sh_resort_id != resort
            or not invoice.exists()
            or invoice not in req.sh_sale_order_id.invoice_ids
            or invoice.state != "posted"
        ):
            return request.redirect("/my/resort")
        return self._show_report(
            model=invoice,
            report_type="pdf",
            report_ref="account.account_invoices",
            download=bool(download),
        )

    @http.route(["/my/resort/<int:req_id>/reject"], type="http", auth="user", website=True, methods=["POST"])
    def portal_resort_reject(self, req_id, **post):
        resort = self._get_user_resort()
        req = request.env["sh.resort.requisition"].sudo().browse(req_id)
        if req.exists() and req.sh_resort_id == resort and resort.sh_director_user_id == request.env.user:
            req.sh_director_note = post.get("reason", "")
            req.action_director_reject()
        return request.redirect(f"/my/resort/{req_id}")

    @http.route(["/my/resort/<int:req_id>/pdf/quotation"], type="http", auth="user", website=True)
    def portal_resort_pdf_quotation(self, req_id, download=False, **kw):
        resort = self._get_user_resort()
        req = request.env["sh.resort.requisition"].sudo().browse(req_id)
        if not req.exists() or req.sh_resort_id != resort or not req.sh_sale_order_id:
            return request.redirect("/my/resort")
        return self._show_report(
            model=req.sh_sale_order_id,
            report_type="pdf",
            report_ref="sale.action_report_saleorder",
            download=bool(download),
        )

    @http.route(["/my/resort/<int:req_id>/pdf/delivery/<int:picking_id>"], type="http", auth="user", website=True)
    def portal_resort_pdf_delivery(self, req_id, picking_id, download=False, **kw):
        resort = self._get_user_resort()
        req = request.env["sh.resort.requisition"].sudo().browse(req_id)
        picking = request.env["stock.picking"].sudo().browse(picking_id)
        if (
            not req.exists()
            or req.sh_resort_id != resort
            or not picking.exists()
            or picking not in req.sh_sale_order_id.picking_ids
            or picking.state != "done"
        ):
            return request.redirect("/my/resort")
        return self._show_report(
            model=picking,
            report_type="pdf",
            report_ref="stock.action_report_delivery",
            download=bool(download),
        )

    @http.route(["/my/resort/<int:req_id>/pdf/invoice/<int:invoice_id>"], type="http", auth="user", website=True)
    def portal_resort_pdf_invoice(self, req_id, invoice_id, download=False, **kw):
        resort = self._get_user_resort()
        req = request.env["sh.resort.requisition"].sudo().browse(req_id)
        invoice = request.env["account.move"].sudo().browse(invoice_id)
        if (
            not req.exists()
            or req.sh_resort_id != resort
            or not invoice.exists()
            or invoice not in req.sh_sale_order_id.invoice_ids
            or invoice.state != "posted"
        ):
            return request.redirect("/my/resort")
        return self._show_report(
            model=invoice,
            report_type="pdf",
            report_ref="account.account_invoices",
            download=bool(download),
        )

    @http.route(["/my/resort/<int:req_id>/accept_po"], type="http", auth="user", website=True, methods=["POST"])
    def portal_resort_accept_po(self, req_id, **post):
        resort = self._get_user_resort()
        req = request.env["sh.resort.requisition"].sudo().browse(req_id)
        if req.exists() and req.sh_resort_id == resort:
            po_file = request.httprequest.files.get("po_pdf") or post.get("po_pdf")
            vals = {"sh_resort_po_ref": post.get("po_ref", "")}
            if po_file and hasattr(po_file, "read"):
                vals["sh_resort_po_pdf"] = base64.b64encode(po_file.read()).decode("utf-8")
                vals["sh_resort_po_filename"] = po_file.filename
            req.write(vals)
            req.action_accept_quotation()
        return request.redirect(f"/my/resort/{req_id}")

    @http.route(["/my/resort/<int:req_id>/pdf/quotation"], type="http", auth="user", website=True)
    def portal_resort_pdf_quotation(self, req_id, download=False, **kw):
        resort = self._get_user_resort()
        req = request.env["sh.resort.requisition"].sudo().browse(req_id)
        if not req.exists() or req.sh_resort_id != resort or not req.sh_sale_order_id:
            return request.redirect("/my/resort")
        return self._show_report(
            model=req.sh_sale_order_id,
            report_type="pdf",
            report_ref="sale.action_report_saleorder",
            download=bool(download),
        )

    @http.route(["/my/resort/<int:req_id>/pdf/delivery/<int:picking_id>"], type="http", auth="user", website=True)
    def portal_resort_pdf_delivery(self, req_id, picking_id, download=False, **kw):
        resort = self._get_user_resort()
        req = request.env["sh.resort.requisition"].sudo().browse(req_id)
        picking = request.env["stock.picking"].sudo().browse(picking_id)
        if (
            not req.exists()
            or req.sh_resort_id != resort
            or not picking.exists()
            or picking not in req.sh_sale_order_id.picking_ids
            or picking.state != "done"
        ):
            return request.redirect("/my/resort")
        return self._show_report(
            model=picking,
            report_type="pdf",
            report_ref="stock.action_report_delivery",
            download=bool(download),
        )

    @http.route(["/my/resort/<int:req_id>/pdf/invoice/<int:invoice_id>"], type="http", auth="user", website=True)
    def portal_resort_pdf_invoice(self, req_id, invoice_id, download=False, **kw):
        resort = self._get_user_resort()
        req = request.env["sh.resort.requisition"].sudo().browse(req_id)
        invoice = request.env["account.move"].sudo().browse(invoice_id)
        if (
            not req.exists()
            or req.sh_resort_id != resort
            or not invoice.exists()
            or invoice not in req.sh_sale_order_id.invoice_ids
            or invoice.state != "posted"
        ):
            return request.redirect("/my/resort")
        return self._show_report(
            model=invoice,
            report_type="pdf",
            report_ref="account.account_invoices",
            download=bool(download),
        )

    @http.route(["/my/resort/<int:req_id>/report_payment"], type="http", auth="user", website=True, methods=["POST"])
    def portal_resort_report_payment(self, req_id, **post):
        resort = self._get_user_resort()
        req = request.env["sh.resort.requisition"].sudo().browse(req_id)
        if req.exists() and req.sh_resort_id == resort:
            request.env["sh.resort.payment"].sudo().create({
                "sh_requisition_id": req.id,
                "sh_payment_mode": post.get("payment_mode", "cheque"),
                "sh_amount": float(post.get("amount", 0) or 0),
                "sh_date": post.get("payment_date"),
                "sh_reference": post.get("reference", ""),
            })
        return request.redirect(f"/my/resort/{req_id}")

    @http.route(["/my/resort/<int:req_id>/pdf/quotation"], type="http", auth="user", website=True)
    def portal_resort_pdf_quotation(self, req_id, download=False, **kw):
        resort = self._get_user_resort()
        req = request.env["sh.resort.requisition"].sudo().browse(req_id)
        if not req.exists() or req.sh_resort_id != resort or not req.sh_sale_order_id:
            return request.redirect("/my/resort")
        return self._show_report(
            model=req.sh_sale_order_id,
            report_type="pdf",
            report_ref="sale.action_report_saleorder",
            download=bool(download),
        )

    @http.route(["/my/resort/<int:req_id>/pdf/delivery/<int:picking_id>"], type="http", auth="user", website=True)
    def portal_resort_pdf_delivery(self, req_id, picking_id, download=False, **kw):
        resort = self._get_user_resort()
        req = request.env["sh.resort.requisition"].sudo().browse(req_id)
        picking = request.env["stock.picking"].sudo().browse(picking_id)
        if (
            not req.exists()
            or req.sh_resort_id != resort
            or not picking.exists()
            or picking not in req.sh_sale_order_id.picking_ids
            or picking.state != "done"
        ):
            return request.redirect("/my/resort")
        return self._show_report(
            model=picking,
            report_type="pdf",
            report_ref="stock.action_report_delivery",
            download=bool(download),
        )

    @http.route(["/my/resort/<int:req_id>/pdf/invoice/<int:invoice_id>"], type="http", auth="user", website=True)
    def portal_resort_pdf_invoice(self, req_id, invoice_id, download=False, **kw):
        resort = self._get_user_resort()
        req = request.env["sh.resort.requisition"].sudo().browse(req_id)
        invoice = request.env["account.move"].sudo().browse(invoice_id)
        if (
            not req.exists()
            or req.sh_resort_id != resort
            or not invoice.exists()
            or invoice not in req.sh_sale_order_id.invoice_ids
            or invoice.state != "posted"
        ):
            return request.redirect("/my/resort")
        return self._show_report(
            model=invoice,
            report_type="pdf",
            report_ref="account.account_invoices",
            download=bool(download),
        )
