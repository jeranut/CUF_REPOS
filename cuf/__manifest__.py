{
    'name': 'PANNEAUX PUB CUF',
    'version': '17.0.1.0.0',
    'category': 'Sales',
    'summary': 'Wizard pour les commandes de vente',
    'description': """
        Ajoute un bouton dans sale.order pour ouvrir un wizard
    """,
    'author': 'Votre Nom',
    'depends': ['sale'],
    'data': [
        'security/ir.model.access.csv',
        'data/sequence_data.xml',
        'reports/avis_paiement_report.xml',
        'views/sale_order_views.xml',
        'views/sale_wizard_views.xml',
        'views/sale_wizard_base_views.xml',
        'views/installation_details_views.xml',
        'views/account_move_views.xml',


    ],
    'assets': {
        'web.assets_backend': [
        'cuf/static/src/css/form_style.css',
    ],},
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}