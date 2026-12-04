"""Tests de l'enregistrement des exécutions (tables lues par le tableau de bord)."""

from fastapi.testclient import TestClient

from app.depots.recommandation import connexion
from app.main import app


client = TestClient(app)


def test_execution_heuristique_enregistree():
    """Après une recommandation, l'exécution et ses résultats sont en base."""
    response = client.post(
        "/api/recommandations",
        json={
            "id_vehicule": 1,
            "description": "Le voyant moteur est allumé",
            "carburant": "essence",
            "boite": "manuelle",
            "symptomes": [2],
        },
    )
    data = response.json()

    with connexion() as conn:
        execution = conn.execute(
            """
            SELECT id_execution, temps_calcul_ms, nb_resultats
            FROM execution_recommandation
            WHERE id_requete = %s AND approche = 'heuristique'
            """,
            (data["id_requete"],),
        ).fetchone()

        nb_lignes = conn.execute(
            "SELECT COUNT(*) AS nb FROM resultat_recommandation WHERE id_execution = %s",
            (execution["id_execution"],),
        ).fetchone()["nb"]

    # Le temps et le nombre de résultats enregistrés sont ceux renvoyés au front
    assert float(execution["temps_calcul_ms"]) == data["heuristique"]["temps_calcul_ms"]
    assert execution["nb_resultats"] == data["heuristique"]["nb_resultats"]
    # Une ligne par résultat renvoyé
    assert nb_lignes == data["heuristique"]["nb_resultats"]
