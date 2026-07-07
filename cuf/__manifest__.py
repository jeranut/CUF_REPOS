{
    'name': 'PANNEAUX PUB CUF',
    'version': '17.0.1.2.0',
    'category': 'Sales',
    'summary': 'Wizard pour les commandes de vente',
    'description': """
        Ajoute un bouton dans sale.order pour ouvrir un wizard
    """,
    'author': 'Votre Nom',
    'depends': ['base', 'sale'],
    'data': [
        'security/ir.model.access.csv',
        'data/sequence_data.xml',
        'data/fokontany_data.xml',
        'reports/avis_paiement_report.xml',
        'views/sale_order_views.xml',
        'views/sale_wizard_views.xml',
        'views/sale_wizard_base_views.xml',
        'views/installation_details_views.xml',
        'views/account_move_views.xml',
        'views/res_config_settings_views.xml',
        'views/avis_distribution_views.xml',
        'views/res_partner_views.xml',
        'wizard/avis_distribution_wizard_views.xml',

    ],
    'assets': {
        'web.assets_backend': [
            'cuf/static/src/css/form_style.css',
            # Leaflet servi depuis un CDN plutôt que vendoré localement :
            # cet environnement de build n'a pas d'accès internet pour
            # télécharger/valider les binaires réels de la lib (impossible de
            # les vendorer ici sans fabriquer un faux fichier). Le CDN ne
            # nécessite aucune clé API (contrairement à Google Maps, cf.
            # installation_base.py). Si la connectivité de l'hôtel de ville
            # est instable, remplacer ces deux URL par des fichiers sous
            # cuf/static/lib/leaflet/ (mêmes noms de fichiers, même ordre).
            'https://unpkg.com/leaflet@1.9.4/dist/leaflet.css',
            'https://unpkg.com/leaflet@1.9.4/dist/leaflet.js',
            'cuf/static/src/scss/distribution_map.scss',
            'cuf/static/src/js/distribution_map_widget.js',
            'cuf/static/src/xml/distribution_map_widget.xml',
        ],
    },
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}