-- ============================================================================
-- VUES SQL DES MÉTRIQUES (DiagDuo — US-06 & suivi des données)
-- Fichier : bdd/vues_metriques.sql
-- ============================================================================

-- 1. Métriques globales par approche : nombre d'exécutions, latences (min, max, moyenne, médiane, p95) et résultats moyens
CREATE OR REPLACE VIEW v_metriques_approche AS
SELECT
    approche,
    COUNT(*)                                                                                                  AS nb_executions,
    ROUND(MIN(temps_calcul_ms), 2)                                                                            AS min_ms,
    ROUND(MAX(temps_calcul_ms), 2)                                                                            AS max_ms,
    ROUND(AVG(temps_calcul_ms), 2)                                                                            AS moyen_ms,
    ROUND((percentile_cont(0.5)  WITHIN GROUP (ORDER BY temps_calcul_ms))::numeric, 2)::double precision      AS mediane_ms,
    ROUND((percentile_cont(0.95) WITHIN GROUP (ORDER BY temps_calcul_ms))::numeric, 2)::double precision      AS p95_ms,
    ROUND(AVG(nb_resultats), 2)                                                                               AS nb_resultats_moyen
FROM execution_recommandation
GROUP BY approche;

-- 2. Comparaison côte à côte sur une même requête utilisateur entre l'approche heuristique et l'approche embeddings
CREATE OR REPLACE VIEW v_comparaison_requetes AS
SELECT
    r.id_requete,
    v.marque,
    v.modele,
    v.annee,
    r.date_requete,
    eh.temps_calcul_ms                                   AS temps_heuristique_ms,
    ee.temps_calcul_ms                                   AS temps_embeddings_ms,
    ROUND((ee.temps_calcul_ms - eh.temps_calcul_ms), 2)  AS ecart_temps_ms,
    eh.nb_resultats                                      AS nb_resultats_heuristique,
    ee.nb_resultats                                      AS nb_resultats_embeddings,
    rh.score                                             AS top1_score_heuristique,
    re.score                                             AS top1_score_embeddings
FROM requete_utilisateur r
JOIN vehicule v
    ON v.id_vehicule = r.id_vehicule
JOIN execution_recommandation eh
    ON eh.id_requete = r.id_requete AND eh.approche = 'heuristique'
JOIN execution_recommandation ee
    ON ee.id_requete = r.id_requete AND ee.approche = 'embeddings'
LEFT JOIN resultat_recommandation rh
    ON rh.id_execution = eh.id_execution AND rh.rang = 1
LEFT JOIN resultat_recommandation re
    ON re.id_execution = ee.id_execution AND re.rang = 1;

-- 3. Couverture des données par cause métier (C1 à C15) : total de problèmes, rappels officiels, signalements et cas graves
CREATE OR REPLACE VIEW v_metriques_causes AS
SELECT
    c.id_cause,
    c.libelle,
    c.urgence,
    COUNT(DISTINCT p.id_probleme)                                                   AS nb_problemes,
    COUNT(DISTINCT p.id_probleme) FILTER (WHERE p.type_probleme = 'rappel')         AS nb_rappels,
    COUNT(DISTINCT p.id_probleme) FILTER (WHERE p.type_probleme = 'signalement')    AS nb_signalements,
    COUNT(DISTINCT p.id_probleme) FILTER (WHERE p.gravite IN ('elevee', 'critique')) AS nb_graves
FROM cause c
LEFT JOIN cause_composant cc
    ON cc.id_cause = c.id_cause
LEFT JOIN composant comp
    ON comp.categorie = cc.categorie
LEFT JOIN probleme_composant pc
    ON pc.id_composant = comp.id_composant
LEFT JOIN probleme p
    ON p.id_probleme = pc.id_probleme
GROUP BY c.id_cause, c.libelle, c.urgence
ORDER BY nb_problemes DESC, c.id_cause ASC;

-- 4. Répartition des problèmes par source de données (NHTSA, RappelConso, etc.) et niveau de gravité
CREATE OR REPLACE VIEW v_metriques_sources AS
SELECT
    sd.id_source,
    sd.nom                                                                  AS source,
    sd.licence,
    COUNT(p.id_probleme)                                                    AS total_problemes,
    COUNT(p.id_probleme) FILTER (WHERE p.type_probleme = 'rappel')          AS nb_rappels,
    COUNT(p.id_probleme) FILTER (WHERE p.type_probleme = 'signalement')     AS nb_signalements,
    COUNT(p.id_probleme) FILTER (WHERE p.gravite = 'critique')              AS nb_critiques,
    COUNT(p.id_probleme) FILTER (WHERE p.gravite = 'elevee')                AS nb_elevees
FROM source_donnees sd
LEFT JOIN probleme p
    ON p.id_source = sd.id_source
GROUP BY sd.id_source, sd.nom, sd.licence
ORDER BY total_problemes DESC;
