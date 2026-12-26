{
    "name": "Sale Order Approval",
    "version": "20.0.1.0.0",
    "summary": "Custom approval workflow for Sale Orders above a configured amount",
    "category": "Sales",
    "author": "Custom",
    "license": "LGPL-3",
    "depends": ["sale_management"],
    "data": [
        "security/ir.access.csv",
        "wizard/sale_order_reject_wizard_views.xml",
        "views/res_config_settings_views.xml",
        "views/sale_order_views.xml",
    ],
    "installable": True,
    "application": False,
}
