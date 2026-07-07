# -*- coding: utf-8 -*-
"""
Introduction de l'état intermédiaire 'facture' sur installation.details
(distinct de 'draft' réellement en brouillon et de 'regularise' payé).

Corrige rétroactivement les installations déjà facturées (move_id renseigné)
mais restées à tort en 'draft' faute de cet état à l'époque de leur
facturation.
"""

import logging

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    cr.execute(
        """
        UPDATE installation_details
        SET state = 'facture'
        WHERE state = 'draft'
          AND move_id IS NOT NULL
        """
    )
    _logger.info(
        "installation.details : %s enregistrement(s) passé(s) de 'draft' à "
        "'facture' (facture déjà liée).",
        cr.rowcount,
    )
