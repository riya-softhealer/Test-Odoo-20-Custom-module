{
    "name": "HOS Resort Purchase Requisition",
    "version": "20.0.1.0.0",
    "summary": "Resort Purchase Requisition Portal and Approval Workflow",
    "category": "Sales",
    "author": "Custom",
    "license": "LGPL-3",
    "depends": ["sale_management", "stock", "account", "portal", "mail"],
    "data": [
        "security/sh_resort_security.xml",
        "security/ir.access.csv",
        "data/ir_sequence_data.xml",
        "views/sh_resort_config_views.xml",
        "views/sh_resort_requisition_views.xml",
        "views/portal_templates.xml",
    ],
    "installable": True,
    "application": True,
}
