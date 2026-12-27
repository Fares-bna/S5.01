"""Compare trois façons de faire la recherche de l'approche B, sur la base pgvector.

actuelle  : toutes les plaintes du véhicule avec leurs composants, classement numpy
legere    : seulement les vecteurs, classement numpy, composants des 5 gagnants
pgvector  : classement fait par la base, seulement 5 lignes renvoyées
Tout est mesuré connexion comprise, sur le même serveur.
"""
import statistics
import time

from dotenv import load_dotenv

load_dotenv()

from app.depots.embeddings import problemes_avec_vecteur  # noqa: E402
from app.depots.recommandation import connexion  # noqa: E402
from app.services.embeddings import plus_proches  # noqa: E402

REPETITIONS = 20
LIMITE = 5

SQL_COMPOSANTS = """
    SELECT pc.id_probleme, ARRAY_AGG(DISTINCT c.categorie) AS composants
    FROM probleme_composant pc
    JOIN composant c ON c.id_composant = pc.id_composant
    WHERE pc.id_probleme = ANY(%s) AND c.categorie IS NOT NULL
    GROUP BY pc.id_probleme
"""


def p95(valeurs):
    valeurs = sorted(valeurs)
    return valeurs[int(0.95 * (len(valeurs) - 1))]


def actuelle(id_vehicule, modele, vecteur):
    lignes = problemes_avec_vecteur(id_vehicule, modele)
    return [l["id_probleme"] for l, _ in plus_proches(vecteur, lignes, LIMITE)]


def legere(id_vehicule, modele, vecteur):
    with connexion() as conn:
        lignes = conn.execute(
            """
            SELECT e.id_probleme, e.vecteur
            FROM vehicule_probleme vp
            JOIN embedding_probleme e
              ON e.id_probleme = vp.id_probleme AND e.modele = %s
            WHERE vp.id_vehicule = %s
            ORDER BY e.id_probleme
            """,
            (modele, id_vehicule),
        ).fetchall()
        ids = [l["id_probleme"] for l, _ in plus_proches(vecteur, lignes, LIMITE)]
        conn.execute(SQL_COMPOSANTS, (ids,)).fetchall()
    return ids


def pgvector(id_vehicule, modele, vecteur):
    texte = "[" + ",".join(str(x) for x in vecteur) + "]"
    with connexion() as conn:
        lignes = conn.execute(
            """
            SELECT e.id_probleme
            FROM vehicule_probleme vp
            JOIN embedding_probleme e
              ON e.id_probleme = vp.id_probleme AND e.modele = %s
            WHERE vp.id_vehicule = %s
            ORDER BY e.vecteur_pg <#> %s::vector, e.id_probleme
            LIMIT %s
            """,
            (modele, id_vehicule, texte, LIMITE),
        ).fetchall()
        ids = [l["id_probleme"] for l in lignes]
        conn.execute(SQL_COMPOSANTS, (ids,)).fetchall()
    return ids


def mesurer(fonction, id_vehicule, modele, vecteur):
    temps = []
    for essai in range(REPETITIONS + 1):
        t0 = time.perf_counter()
        fonction(id_vehicule, modele, vecteur)
        if essai > 0:
            temps.append((time.perf_counter() - t0) * 1000)
    return f"{statistics.median(temps):.1f}/{p95(temps):.1f}"


def main():
    with connexion() as conn:
        n = conn.execute(
            "SELECT count(vecteur_pg) AS n FROM embedding_probleme"
        ).fetchone()["n"]
        print(f"vecteurs pgvector : {n}")
        modele = conn.execute(
            "SELECT modele FROM embedding_probleme LIMIT 1"
        ).fetchone()["modele"]
        vehicules = conn.execute(
            """
            SELECT vp.id_vehicule, count(*) AS n
            FROM vehicule_probleme vp
            JOIN embedding_probleme e ON e.id_probleme = vp.id_probleme
            GROUP BY vp.id_vehicule ORDER BY n DESC
            """
        ).fetchall()
    print("véhicule | plaintes | actuelle | légère | pgvector (ms méd/p95) | mêmes 5 résultats")
    for i in (0, 10, 100, 1000):
        v = vehicules[i]
        vid = v["id_vehicule"]
        vecteur = problemes_avec_vecteur(vid, modele)[0]["vecteur"]
        memes = set(actuelle(vid, modele, vecteur)) == set(pgvector(vid, modele, vecteur))
        print(
            f"{vid} | {v['n']} | "
            f"{mesurer(actuelle, vid, modele, vecteur)} | "
            f"{mesurer(legere, vid, modele, vecteur)} | "
            f"{mesurer(pgvector, vid, modele, vecteur)} | "
            f"{'oui' if memes else 'NON'}"
        )


if __name__ == "__main__":
    main()
