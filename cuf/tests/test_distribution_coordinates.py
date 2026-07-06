# -*- coding: utf-8 -*-
"""Vérifie la détection d'inversion latitude/longitude sur
avis.distribution.ligne (piège fréquent avec Leaflet, qui attend [lat, lng]
alors que GeoJSON utilise [lng, lat])."""

from odoo.tests.common import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestDistributionCoordinates(TransactionCase):

    def test_coordonnees_valides_fianarantsoa(self):
        """Un point réel de Fianarantsoa doit passer la validation."""
        line = self.env['avis.distribution.ligne'].new({
            'latitude': -21.452,
            'longitude': 47.086,
        })
        self.assertTrue(line._coordonnees_valides())

    def test_coordonnees_suspectes_inversion_lat_lng(self):
        """Le même point avec lat/lng inversés doit être détecté comme
        suspect (hors fourchette Madagascar)."""
        line = self.env['avis.distribution.ligne'].new({
            'latitude': 47.086,
            'longitude': -21.452,
        })
        self.assertFalse(line._coordonnees_valides())
