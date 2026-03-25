# Documentation technique approfondie

## Sommaire

- [Architecture du projet](#architecture)
- [tools.py | Outils bootstrap](#toolspy)
- [bookworm.py | Moteur NLP](#bookwormpy)
- [Choix techniques](#choix-techniques)
- [Gestion des erreurs](#gestion-des-erreurs)
- [Système de cache](#système-de-cache)

---

## Architecture

```
projet/
├── calculator.py   # Bootstrap : calculatrice CLI (argparse)
├── tools.py        # Bootstrap : outils NLP de base
├── bookworm.py     # Moteur NLP principal
├── notebooks/      # Développement et démonstration
├── books/          # Livres téléchargés
├── cache/          # Résultats mis en cache
├── data/           # CSV catalog + exports
└── docs/
    ├── features.md          # Guide d'utilisation rapide
    └── technical_doc.md     # Ce fichier
```

**Principe de dépendance :** `bookworm.py` importe `tools.py`. Les fonctions de `tools.py` sont réutilisées dans `bookworm.py` plutôt que dupliquées.

---

## tools.py

### `--info` : Récupération d'informations

**Ce que ça fait :** Parcourt `pg_catalog.csv` ligne par ligne à la recherche de l'ID donné.

**Pourquoi `csv.DictReader` ?**
`DictReader` lit chaque ligne comme un dictionnaire Python (`{'Text#': '11', 'Title': "Alice's...", ...}`), ce qui permet d'accéder aux colonnes par nom plutôt que par index. C'est plus robuste si les colonnes changent d'ordre.

**Validation :**
- Existence du fichier CSV
- Fichier non vide
- Présence des colonnes `Text#`, `Title`, `Authors`, `Bookshelves`
- Encodage UTF-8 valide

---

### `--download` : Téléchargement

**Ce que ça fait :** Envoie une requête HTTP GET à l'URL de Project Gutenberg et sauvegarde le contenu.

**URL utilisée :**
```
https://www.gutenberg.org/cache/epub/<ID>/pg<ID>.txt
```
C'est le format d'URL pour les fichiers Plain Text UTF-8 de Gutenberg. C'est préférable à l'API officielle car elle est plus stable et directe.

**Pourquoi `requests` plutôt que `urllib` ?**
`requests` gère automatiquement les redirections, les encodages et propose une API plus claire. La librairie standard `urllib` est plus verbeuse pour le même résultat.

**Validation post-téléchargement :**
On vérifie que `*** START OF THE PROJECT GUTENBERG EBOOK` est présent dans le fichier téléchargé. Si ce marqueur est absent, le fichier n'est pas un livre Gutenberg valide (ex: page d'erreur HTML téléchargée à la place).

---

### `--clean` : Nettoyage

**Ce que ça fait :** Extrait le contenu réel du livre en supprimant l'en-tête et le pied de page ajoutés par Project Gutenberg.

**Les marqueurs Gutenberg :**
```
*** START OF THE PROJECT GUTENBERG EBOOK <TITRE> ***
[contenu du livre]
*** END OF THE PROJECT GUTENBERG EBOOK <TITRE> ***
```
Tout ce qui est avant le `START` et après le `END` est du texte légal de Gutenberg, pas du contenu littéraire.

**Normalisation des espaces :**
`re.sub(r'[ \t]+', ' ', text)` remplace une ou plusieurs espaces/tabulations consécutives par une seule espace. On utilise `[ \t]` et non `\s` pour **préserver les sauts de ligne**, qui structurent les paragraphes.

---

### `--tokenize` : Tokenisation

**Ce que ça fait :** Découpe un texte en unités (tokens), soit des mots soit des phrases.

**Tokenisation en mots :** `re.findall(r'\b\w+\b', text)`
Le pattern `\b\w+\b` extrait les séquences de caractères alphanumériques délimitées par des frontières de mots. Cela ignore automatiquement la ponctuation.

**Tokenisation en phrases :** `re.split(r'[.!?]+', text)`
On découpe sur les fins de phrases standard. Le `+` gère les `...` ou `!!`.

**Stopwords :**
Les stopwords sont des mots grammaticaux très fréquents (`the`, `a`, `and`...) qui n'apportent pas de sens sémantique. Les supprimer améliore la qualité des analyses (topics, similarité).

---

### `--postag` : POS Tagging

**Ce que ça fait :** Assigne un tag grammatical à chaque token (nom, verbe, adjectif...).

**Méthode :** Approche par règles avec un dictionnaire de mots courants. Les tags utilisés suivent le standard Penn Treebank :

| Tag | Signification | Exemple |
|-----|---------------|---------|
| `NNP` | Nom propre | Alice, London |
| `NN` | Nom commun | rabbit, door |
| `NNS` | Nom pluriel | rabbits, doors |
| `VB` | Verbe base | run, speak |
| `VBD` | Verbe passé | ran, spoke |
| `DT` | Déterminant | the, a |
| `JJ` | Adjectif | small, curious |
| `PRP` | Pronom | she, it |
| `MD` | Modal | can, would |

**Limite :** Notre implémentation utilise un dictionnaire limité + quelques règles heuristiques. Pour une précision maximale, on utiliserait spaCy (déjà utilisé pour `--entities`).

---

### `--normalize` : Normalisation

**Ce que ça fait :** Réduit les tokens à leur forme de base.

**Lemmatisation (défaut) :**
Retourne la forme canonique du dictionnaire. `better` → `good`, `going` → `go`, `was` → `be`. Produit toujours un mot valide.

**Stemming (`--stem`) :**
Coupe mécaniquement les suffixes courants selon des règles : `-ing` → supprime 3 chars, `-ed` → supprime 2 chars, etc. Plus rapide mais moins précis : `running` → `runn`, `better` reste `better`.

**Quand choisir l'un ou l'autre ?**
- Lemmatisation : pour les analyses où la qualité du mot importé (topics, résumé)
- Stemming : pour les recherches full-text où la vitesse prime

---

## bookworm.py

### `--lexdiv` : Diversité lexicale

**Ce que ça fait :** Mesure la richesse du vocabulaire d'un auteur.

**Les 6 métriques expliquées :**

| Métrique | Formule | Interprétation |
|----------|---------|----------------|
| `tok` | `len(tokens)` | Taille totale du texte |
| `typ` | `len(set(tokens))` | Vocabulaire unique utilisé |
| `hap` | `count(freq == 1)` | Mots n'apparaissant qu'une fois (hapax legomena) |
| `ttr` | `typ / tok` | Richesse : proche de 1 = très varié |
| `mwl` | `mean(len(t))` | Style : mots longs = texte plus technique |
| `mwf` | `tok / typ` | Répétitivité : élevé = beaucoup de répétitions |

**Hapax legomena** : terme latin pour "dit une seule fois". Un texte avec beaucoup d'hapax a un vocabulaire très riche car l'auteur utilise des mots rares.

**Résultats pour Alice in Wonderland :**
- TTR de 0.09 indique que Lewis Carroll répète beaucoup ses mots -> style narratif accessible aux enfants
- MWL de 3.94 : mots courts, style simple

---

### `--entities` : Reconnaissance d'entités nommées

**Ce que ça fait :** Identifie automatiquement les noms de personnes et de lieux dans le texte.

**Pourquoi spaCy ?**
Coder manuellement un détecteur d'entités nommées est extrêmement complexe. spaCy utilise un modèle de deep learning pré-entraîné sur des millions de phrases annotées. Le modèle `en_core_web_sm` (12MB) est suffisamment léger pour respecter la contrainte du sujet.

**Types d'entités utilisés :**
- `PERSON` → personnages
- `GPE` (Geo-Political Entity) → pays, villes, régions
- `LOC` → lieux géographiques (montagnes, rivières...)

**Les 8 filtres de nettoyage :**
spaCy fait des erreurs. Nos filtres corrigent les cas les plus fréquents :
1. Trop court (< 2 chars) → bruit
2. Contient des chiffres → pas un nom
3. Forme possessive (`Alice's`) → doublon du vrai nom
4. Contient `_` → artefact de formatage
5. Contient `. ` → titre de chapitre
6. `PERSON` en minuscule → nom commun mal classé
7. `FALSE_POSITIVES` → liste manuelle de faux positifs connus
8. `LOCATION_BLACKLIST` → personnages classés en lieux par erreur

---

### `--topics` : Topic Modeling

**Ce que ça fait :** Identifie les thèmes dominants de chaque section du livre.

**Méthode :** Extraction par fréquence de mots (bag-of-words simplifié).

**Pipeline :**
1. Divise le texte en `N` sections égales (par défaut 4)
2. Pour chaque section : tokenise, supprime les stopwords, compte les fréquences
3. Retourne les 10 mots les plus fréquents de chaque section

**Pourquoi cette méthode plutôt que LDA ou LSA ?**
Le sujet impose de ne pas utiliser de modèles lourds. LDA (Latent Dirichlet Allocation) et LSA (Latent Semantic Analysis) nécessitent plus de ressources et de temps de calcul. La méthode par fréquence est plus rapide et donne des résultats lisibles pour des livres bien structurés.

**Limite :** Deux sections consécutives peuvent avoir des mots similaires si le livre est thématiquement homogène.

---

### `--summarize` : Résumé extractif

**Ce que ça fait :** Sélectionne les phrases les plus représentatives du livre.

**Méthode : Résumé extractif par fréquence**

Contrairement au résumé abstractif (qui génère de nouvelles phrases, comme ChatGPT), le résumé extractif sélectionne des phrases existantes du texte.

**Algorithme :**
1. Découpe le texte en phrases
2. Compte la fréquence de chaque mot dans tout le texte
3. Score chaque phrase = somme des fréquences de ses mots
4. Sélectionne les `N` phrases avec les scores les plus élevés
5. Les remet dans l'ordre d'apparition original

**Pourquoi cette méthode ?**
- Légère : pas de modèle à charger
- Rapide : O(n) sur le texte
- Produit un résultat cohérent car les phrases viennent directement du livre

**Limite :** Les phrases les plus représentatives sont souvent des passages récurrents, pas forcément les plus importants narrativement.

---

### `--similar` : Similarité entre livres

**Ce que ça fait :** Classe les 21 livres de la collection par similarité avec le livre cible.

**Méthode : TF-IDF + Similarité cosinus**

**TF-IDF (Term Frequency - Inverse Document Frequency) :**

```
TF(mot, livre)  = fréquence du mot dans ce livre
IDF(mot)        = log(N / nb_livres_contenant_ce_mot)
TF-IDF          = TF × IDF
```

L'IDF pénalise les mots présents dans tous les livres (`the`, `said`) et valorise les mots spécifiques à un livre (`holmes`, `wonderland`). Chaque livre devient un vecteur de 5000 dimensions.

**Similarité cosinus :**
```
cos(A, B) = (A · B) / (||A|| × ||B||)
```
Mesure l'angle entre deux vecteurs. Une valeur proche de 1 signifie que les deux livres utilisent un vocabulaire similaire.

**Pourquoi cosinus plutôt que distance euclidienne ?**
La distance euclidienne est sensible à la longueur des vecteurs (un livre plus long aurait des scores plus élevés). Le cosinus normalise par la norme, rendant la comparaison indépendante de la longueur des textes.

**Résultats attendus :**
- Alice (11) → livres jeunesse (Through the Looking-Glass, Peter Pan...)
- Sherlock Holmes (1661) → autres policiers (Poirot, Agatha Christie...)

---

### `--card` : Assemblage

**Ce que ça fait :** Appelle les 5 fonctions précédentes et les compile dans un dictionnaire.

**Résilience :**
Chaque section est calculée dans un `try/except` indépendant. Si `--entities` échoue (spaCy non installé, par exemple), les autres sections sont quand même calculées et la card est retournée avec `entities: null`.

---

## Choix techniques

| Besoin | Solution choisie | Alternative écartée | Raison |
|--------|-----------------|---------------------|--------|
| NER | spaCy `en_core_web_sm` | NLTK | spaCy plus précis et plus rapide |
| Similarité | TF-IDF + cosinus (scikit-learn) | Word2Vec, BERT | Trop lourd, contre les contraintes du sujet |
| Résumé | Extractif par fréquence | Transformers (BART) | Trop lourd |
| Topic modeling | Bag-of-words par section | LDA, LSA | Plus léger, résultats lisibles |
| PDF export | fpdf2 | reportlab, WeasyPrint | Plus léger, pas de dépendances système |
| HTTP | requests | urllib | API plus claire, meilleure gestion des erreurs |

---

## Gestion des erreurs

Chaque fonction valide ses entrées avant de les traiter. Les erreurs sont classées en deux catégories :

**Erreurs fatales** (`sys.exit(1)`) : l'opération ne peut pas continuer.
- Fichier CSV manquant ou corrompu
- Livre introuvable sur Gutenberg (404)
- Texte trop court après nettoyage (fichier corrompu)

**Avertissements** (`print("Warning: ...")`) : l'opération continue avec une dégradation.
- Pas de marqueur Gutenberg dans le texte → nettoyage partiel
- Cache JSON corrompu → recalcul
- Livre de la collection non chargeable → ignoré pour `--similar`

**Exemple de comportement robuste :**
```bash
# Fichier books/11.txt remplacé par du texte aléatoire
$ ./bookworm.py --lexdiv 11
Error: Book 11 appears to be corrupted or not a valid text book.
  Only 12 words found after cleaning (minimum: 100).
  Try deleting the file and re-downloading: rm books/11.txt
```

---

## Système de cache

**Principe :** Les opérations coûteuses (spaCy NER, TF-IDF sur 21 livres) sont exécutées une seule fois, puis leur résultat est sauvegardé en JSON.

**Nommage des fichiers :**
```
cache/<book_id>_<feature>.json
ex: cache/11_lexdiv.json
    cache/11_entities.json
    cache/11_similar.json
    cache/11_card.json
```

**Validation du cache :**
Avant de charger un fichier cache, on vérifie :
1. Le fichier existe
2. Il n'est pas vide (`os.path.getsize > 0`)
3. Il est JSON valide (try/except `json.JSONDecodeError`)

Si le cache est invalide, il est ignoré et l'opération est recalculée.

**Note :** Le dossier `cache/` est exclu du repo git (`.gitignore`) car les fichiers peuvent être volumineux et sont regénérables.
