from pipeline.calcul_poids import calculer_poids


def test_calculer_poids():

    plaintes = {}

    # 20 plaintes correspondent au symptôme S4.
    for i in range(20):
        plaintes[str(i)] = { # str(i) transforme en texte
            "description": "grinding noise brake",
            "gravite": "faible",
            "categories": {"autre"},
        }

    # 3 plaintes concernent la cause C2 et ont une gravité élevée.
    for i in range(3):
        plaintes[str(i)]["gravite"] = "elevee"
        plaintes[str(i)]["categories"] = {"brakes"}

    categories_par_cause = {
        "C2": {"brakes"},
    }

    resultats = calculer_poids(plaintes, categories_par_cause)

    assert len(resultats) == 1

    resultat = resultats[0]

    assert resultat["symptome"] == "S4"
    assert resultat["cause"] == "C2"
    assert resultat["plaintes"] == 3
    assert round(resultat["poids"], 1) == 25.0