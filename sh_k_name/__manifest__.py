{
    "name": "K-name",
    "version": "20.0.1.0.0",
    "summary": "Simple module to manage K-name records",
    "category": "Tools",
    "author": "Custom",
    "license": "LGPL-3",
    "depends": ["base", "mail"],
    "data": [
        "security/ir.access.csv",
        "data/ir_sequence_data.xml",
        "data/ir_cron_data.xml",
        "views/k_name_views.xml",
        "report/k_name_report.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "sh_k_name/static/src/js/k_name_form_confirm.js",
        ],
    },
    "installable": True,
    "application": True,
}
