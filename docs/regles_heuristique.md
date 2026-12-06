# Règles de l'heuristique (approche A)

Les poids sont désormais calculés à partir du fichier COMPLAINTS RECEIVED qui est le fichier complet.

## Principe

Des règles attribuent un poids à une cause selon les symptômes que l'utilisateur a cochés. Les poids sont ensuite additionnés, puis les causes sont classées par score.
Chaque règle a une source, et on peut dire pourquoi chaque score est ce qu'il est.

- Cause : une des 15 causes du document des libellés (C1 à C15, fichier `bdd/donnees/cause.csv`). Chaque cause est
  reliée à une ou plusieurs catégories de composants NHTSA par la table `cause_composant`
  (fichier `bdd/donnees/cause_composant.csv`) : c'est ce lien qui permet de compter les plaintes d'une cause.
- Symptôme : un des 10 symptômes du document des libellés (S1 à S10).
- Entrées : les symptômes cochés, le carburant et la boîte saisis dans le formulaire. L'heuristique n'utilise pas le
  texte libre (réservé à l'approche B). Le carburant et la boîte ne sont pas dans les données NHTSA : ils servent
  seulement à écarter les causes qui ne concernent pas la voiture (voir « Filtres carburant et boîte »).
- Sortie : une liste de causes classées par score. Plus le score est élevé, plus la cause est considérée comme pertinente pour les symptômes sélectionnés.

## Mots clés

| N° | Symptôme (libellé français) | Mots-clés anglais | Mot de contexte |
|---|---|---|---|
| S1 | La voiture démarre difficilement ou pas du tout | `fail* to start`, `not start`, `no start`, `hard start`, `slow crank`, `no crank` | aucun |
| S2 | Le voyant moteur est allumé | `check engine`, `engine light`, `malfunction indicator`, `dtc` | aucun |
| S3 | Perte de puissance quand j'accélère | `stall*`, `loss of power`, `lost power`, `hesitat*`, `lag in`, `loss of acceleration`, `reduced power` | aucun |
| S4 | Bruit métallique ou grincement au freinage | `grind*`, `squeal*`, `squeak*`, `screech*`, `noise` | `brake` |
| S5 | La pédale de frein est molle ou s'enfonce trop | `spongy`, `soft pedal`, `pedal to the floor`, `brake fluid`, `brakes failed`, `not brake`, `loss of brak*` | aucun |
| S6 | La direction est dure ou fait du bruit | `power steering`, `hard to steer`, `difficult to steer`, `steering wheel locked`, `steering became stiff`, `stiff steering`, `heavy steering` | aucun |
| S7 | Vibrations dans le volant ou dans la voiture | `vibrat*`, `shak*`, `shudder*`, `wobbl*` | aucun |
| S8 | Fumée ou odeur de brûlé | `smoke`, `smoking`, `burning smell`, `burnt smell`, `smell of burning`, `burning odor`, `burning oil` | aucun |
| S9 | Le moteur chauffe (voyant de température) | `coolant`, `head gasket`, `engine overheat*`, `overheating engine`, `temperature gauge`, `overheat*` | aucun |
| S10 | Les vitesses passent mal (à-coups, la voiture patine) | `hard shift*`, `harsh shift*`, `shifting`, `jerk*`, `slipping`, `transmission slip*`, `clutch` | aucun |

- `*` en fin de mot = début de mot (`vibrat*` repère vibration, vibrating).
- Mot de contexte : il doit aussi apparaître dans le texte (ex. `brake` pour « bruit au freinage »).
- Mots-clés écrits sans apostrophe : le fichier contient des caractères abîmés (`wasnât`).

## Comment les poids sont calculés

1. Le texte de chaque plainte (`CDESCR`) est mis en minuscules. Les mots-clés associés à chaque symptôme sont ensuite recherchés dans le texte (voir mots-clés ci-dessus).
2. Pour ces plaintes, on regarde leurs composants (`COMPDESC`), regroupés en catégorie : la partie avant le premier `:`, comme dans l'ingestion (`SERVICE BRAKES` et `SERVICE BRAKES, HYDRAULIC` restent deux catégories différentes).
3. Une règle relie un symptôme à une cause seulement si le document des libellés les relie (colonne « Symptômes » des causes).
4. Pour chaque couple symptôme-cause, on calcule : la fréquence (nombre de plaintes de la cause / nombre de plaintes du symptôme ) et la gravité moyenne des plaintes de la cause.
5. Les niveaux de gravité sont convertis en valeurs numériques :
   - faible = 0 ,
   - modérée = 1/3 ,
   - élevée = 2/3 ,
   - critique = 1
6. La formule du poids est : poids = fréquence × (1 + gravité moyenne) × 100
7. Une règle qui repose sur moins de 3 plaintes n'est pas conservée. Les poids d'un symptôme ne totalisent donc pas 100.
8. Un symptôme avec moins de 20 plaintes n'a **pas de règle** pour l'instant (fiabilité insuffisante).

## Table de règles

Source de toutes les lignes : fichier NHTSA 2025-2026 complet, soit 210 698 lignes et 140 481 plaintes de véhicules (un ODINO = une plainte).
« Plaintes » = nombre de plaintes associées à la cause pour le symptôme considéré.


| Symptôme | Cause | Poids | Plaintes |
|---|---|---:|---:|
| S1 | C3 | 49,4 | 793 |
| S1 | C7 | 49,3 | 791 |
| S1 | C1 | 49,2 | 782 |
| S1 | C13 | 49,2 | 782 |
| S1 | C14 | 49,2 | 782 |
| S2 | C3 | 68,9 | 8669 |
| S2 | C12 | 68,9 | 8669 |
| S2 | C15 | 66,5 | 8430 |
| S2 | C7 | 58,6 | 7419 |
| S2 | C8 | 58,6 | 7419 |
| S2 | C9 | 58,6 | 7419 |
| S2 | C1 | 17,8 | 2249 |
| S2 | C13 | 17,8 | 2249 |
| S3 | C15 | 63,0 | 9181 |
| S3 | C3 | 57,4 | 8276 |
| S3 | C8 | 52,3 | 7601 |
| S3 | C9 | 52,3 | 7601 |
| S3 | C5 | 32,2 | 4710 |
| S3 | C6 | 32,2 | 4710 |
| S4 | C2 | 71,5 | 771 |
| S5 | C2 | 92,9 | 1102 |
| S6 | C10 | 79,6 | 3540 |
| S7 | C2 | 9,4 | 568 |
| S7 | C11 | 6,0 | 373 |
| S8 | C4 | 77,4 | 2813 |
| S8 | C12 | 77,4 | 2813 |
| S8 | C8 | 65,1 | 2369 |
| S8 | C9 | 65,1 | 2369 |
| S8 | C5 | 12,5 | 479 |
| S9 | C4 | 82,8 | 6501 |
| S10 | C5 | 65,2 | 5293 |
| S10 | C6 | 65,2 | 5293 |


**Limites connues** :
- Des causes qui partagent la même catégorie ont le même poids (par exemple C7, C8 et C9 pour S2, toutes
  reliées à `ENGINE`). Le comptage seul ne les départage pas : ce sont les autres symptômes cochés et les filtres
  carburant et boîte qui font la différence.
- Le diesel est presque absent des plaintes américaines.
  Les poids de C7, C8 et C9 viennent surtout de la catégorie `ENGINE`, qui regroupe des voitures essence.

## Filtres carburant et boîte

Avant le calcul, les causes qui ne concernent pas la voiture sont écartées, d'après les colonnes `carburant` et
`boite` de la table `cause` :

| Règle | Condition | Effet |
|---|---|---|
| E1 | carburant = diesel | C3 (bougies d'allumage) est écartée |
| E2 | carburant = essence | C7, C8 et C9 (causes diesel) sont écartées |
| E3 | boîte = automatique | C5 (embrayage) est écartée |
| E4 | boîte = manuelle | C6 (boîte automatique) est écartée |

Si le carburant ou la boîte n'est pas renseigné, aucune cause n'est écartée pour ce critère.

Les règles diesel D1 à D3 (diesel + S1 → C7 ; diesel + S2 ou S3 → C8 et C9 ; diesel + S8 → C8 et C9) sont
couvertes par la table de règles : C7, C8 et C9 n'y apparaissent qu'avec ces symptômes, et les filtres les
écartent pour une voiture essence.

## Algorithme

1. Récupérer les symptômes cochés. Ceux qui n'ont pas de règle sont ignorés.
2. Écarter les causes qui ne correspondent pas au carburant ou à la boîte saisis (règles E1 à E4).
3. Pour chaque règle d'un symptôme coché dont la cause n'est pas écartée, ajouter son **poids** au score de la cause.
4. Calculer le score affiché : `score de la cause ÷ somme des scores × 100`, arrondi à l'entier.
5. Classer les causes par score décroissant. En cas d'égalité : le plus grand nombre de plaintes sous-jacentes
   (somme de la colonne « Plaintes »), puis l'ordre des identifiants (C1, C2…).
6. Pour chaque cause classée, chercher les problèmes connus **du véhicule choisi** liés aux catégories de la cause.
7. Remplir l'explication : quels symptômes ont apporté combien de points à la cause, et combien de signalements
   existent pour ce véhicule et ces catégories.

### Exemple chiffré

Voiture essence, boîte manuelle. L'utilisateur coche « Perte de puissance » (S3) et « Les vitesses passent mal » (S10).

C6 est écartée (boîte manuelle), C8 et C9 sont écartées (essence).

| Cause | Points de S3 | Points de S10 | Score | Score affiché |
|---|---:|---:|---:|---:|
| C5. Embrayage usé | 32,2 | 65,2 | 97,4 | 45 % |
| C15. Sonde lambda défaillante | 63,0 | | 63,0 | 29 % |
| C3. Bougies ou bobines d'allumage usées | 57,4 | | 57,4 | 26 % |

Somme des scores : 97,4 + 63,0 + 57,4 = 217,8, donc C5 = 97,4 ÷ 217,8 = 45 %.
Avec une boîte automatique, C6 prendrait la place de C5 avec les mêmes points.

## Cas limites

- **Aucun symptôme coché, ou seulement des symptômes sans règle** : aucune règle ne s'applique, le résultat est une
  liste vide (réponse `200` avec `"resultats": []`, pas une erreur).
- **Carburant ou boîte non renseignés** : aucune cause n'est écartée pour ce critère.
- **`description`** : ignorée par l'heuristique (réservée à l'approche B).
- **Véhicule** : les poids sont calculés à partir des données de tous les véhicules. Le véhicule sélectionné sert ensuite à rechercher les problèmes qui lui sont associés.
- **Aucun problème connu pour ce véhicule et cette cause** : la cause apparaît dans le classement, mais aucun problème n'est associé.
- **Égalité de scores** : règle de l'étape 5 de l'algorithme.

## Complexité

Soit s le nombre de symptômes sélectionnés, avec un maximum de 10, k le nombre de règles par symptôme, avec un maximum de 8, et c le nombre de causes différentes obtenues, avec un maximum de 15.

- Le filtrage carburant et boîte est en O(c).
- Le calcul des scores est en O(s × k).
- Le classement des causes est en O(c log c).
- Le calcul des scores ne dépend pas directement du nombre de plaintes présentes dans la base, car les poids sont calculés à l'avance.
- La recherche des problèmes associés au véhicule dépend de la base de données. Les index prévus sur probleme_composant et vehicule_probleme permettent de faciliter cette recherche.
