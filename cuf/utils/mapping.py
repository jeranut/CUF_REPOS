# -*- coding: utf-8 -*-
"""Normalisation partagée des libellés libres "nature"/"support" saisis dans
la base panneau (installation.base) ou les wizards, vers les valeurs de
Selection utilisées par installation.details.

Avant ce module, `installation_base.action_valider` et
`sale_wizard_base.default_get` avaient chacun leur propre mapping, avec des
clés différentes (casse, accents, entrées manquantes) : une même valeur
source pouvait donc être convertie différemment selon le chemin emprunté.
"""

import unicodedata


def _normalize_text(value):
    """"Bôis", "bois", " Bois " -> "bois" (minuscule, sans accents, sans espaces)."""
    if not value:
        return ''
    return unicodedata.normalize('NFKD', value).encode('ascii', 'ignore').decode().lower().strip()


NATURE_MAP = {
    'bois': 'bois',
    'beton': 'beton',
    'metalique': 'metalique',
    'metallique': 'metalique',
}

SUPPORT_MAP = {
    'poteau': 'poteau',
    'facade': 'facade',
    'mur': 'mur',
    'habillage mural': 'mur',
    'totem': 'totem',
    'abribus': 'abribus',
    'autre': 'autre',
    'fixe': 'autre',
    'mobile': 'autre',
    'plaque amovible': 'autre',
}


def normalize_nature(value, default='metalique'):
    return NATURE_MAP.get(_normalize_text(value), default)


def normalize_support(value, default='autre'):
    return SUPPORT_MAP.get(_normalize_text(value), default)
