"""Accès à la base pour l'approche B (embeddings).

Les vecteurs des plaintes sont calculés à l'avance par
pipeline/embeddings/calculer_embeddings.py et stockés dans embedding_probleme.
"""

from app.depots.recommandation import connexion


def problemes_avec_vecteur(id_vehicule: int, modele: str) -> list[dict]:
    """Récupère les plaintes du véhicule qui ont déjà un vecteur pour ce modèle.

    Chaque ligne contient les infos affichées (titre, description, gravité...),
    les catégories de composants de la plainte (comme l'heuristique)
    et le vecteur, renvoyé par psycopg sous forme de liste de nombres (REAL[]).
    """

    with connexion() as conn:
        lignes = conn.execute(
            """
            SELECT
                p.id_probleme,
                p.titre,
                p.description,
                p.gravite,
                p.type_probleme,
                e.vecteur,

                -- catégories des composants de la plainte, sans doublon et triées
                -- COALESCE : liste vide plutôt que NULL si la plainte n'a pas de composant
                COALESCE(
                    (
                        SELECT ARRAY_AGG(DISTINCT c.categorie ORDER BY c.categorie)
                        FROM probleme_composant pc
                        JOIN composant c
                            ON c.id_composant = pc.id_composant
                        WHERE pc.id_probleme = p.id_probleme
                          AND c.categorie IS NOT NULL
                    ),
                    '{}'
                ) AS composants

            FROM vehicule_probleme vp

            JOIN probleme p
                ON p.id_probleme = vp.id_probleme

            JOIN embedding_probleme e
                ON e.id_probleme = p.id_probleme
               AND e.modele = %s

            WHERE vp.id_vehicule = %s

            ORDER BY p.id_probleme
            """, # ORDER BY : même ordre à chaque appel, donc même classement en cas d'égalité
            (modele, id_vehicule),
        ).fetchall()

    return lignes


def libelles_symptomes(ids_symptomes: list[int]) -> list[str]:
    """Récupère les libellés des symptômes cochés (ex. « Voyant moteur allumé »)."""

    if not ids_symptomes:
        return []

    with connexion() as conn:
        lignes = conn.execute(
            """
            SELECT libelle
            FROM symptome
            WHERE id_symptome = ANY(%s)
            ORDER BY id_symptome
            """,
            (ids_symptomes,),
        ).fetchall()

    return [ligne["libelle"] for ligne in lignes]
