# -*- coding: utf-8 -*-
"""
- Relie fokontany_id (Many2one) aux fiches existantes à partir de l'ancien
  champ texte libre fokontany, en se basant sur les enregistrements
  cuf.fokontany déjà chargés par data/fokontany_data.xml (exécuté avant ce
  script).
- Normalise installation_base.prop (trim + majuscules) pour que le "Grouper
  par Propriétaire" de la vue liste regroupe correctement les doublons de
  forme ("Orange " / "Orange" / "orange" -> "ORANGE").
"""


def migrate(cr, version):
    for table in ('installation_base', 'installation_details'):
        cr.execute(
            f"""
            UPDATE {table} t
            SET fokontany_id = f.id
            FROM cuf_fokontany f
            WHERE t.fokontany_id IS NULL
              AND t.fokontany IS NOT NULL
              AND btrim(t.fokontany) != ''
              AND upper(btrim(t.fokontany)) = upper(f.name)
            """
        )

    cr.execute(
        """
        UPDATE installation_base
        SET prop = upper(btrim(prop))
        WHERE prop IS NOT NULL
          AND prop != upper(btrim(prop))
        """
    )
