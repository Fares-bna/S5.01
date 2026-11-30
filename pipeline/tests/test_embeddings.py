from pipeline.embeddings.calculer_embeddings import decouper_en_lots, empreinte

def test_lots():
    assert [len(l) for l in decouper_en_lots(list(range(130)), 64)] == [64, 64, 2]

def test_empreinte_stable_et_sensible():
    assert empreinte("frein") == empreinte("frein")
    assert empreinte("frein") != empreinte("freins")