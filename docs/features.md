# Documentation des fonctionnalités

## Sommaire

- [calculator.py](#calculatorpy)
- [tools.py](#toolspy)
  - [--info](#--info)
  - [--download](#--download)
  - [--clean](#--clean)
  - [--tokenize](#--tokenize)
  - [--postag](#--postag)
  - [--normalize](#--normalize)
- [bookworm.py](#bookwormpy)
  - [--lexdiv](#--lexdiv)
  - [--entities](#--entities)
  - [--topics](#--topics)
  - [--summarize](#--summarize)
  - [--similar](#--similar)
  - [--card](#--card)
- [Bonus](#bonus)
  - [--author](#--author)
  - [--category](#--category)
  - [--export](#--export)

---

## calculator.py

Calculatrice en ligne de commande utilisant `argparse`.

**Options :**

| Flag | Description |
|------|-------------|
| `--add` | Addition |
| `--sub` | Soustraction |
| `--mul` | Multiplication |
| `--div` | Division |
| `--float` | Division flottante (avec `--div`) |
| `--int` | Division entière (avec `--div`) |

**Exemples :**

```bash
./calculator.py --add 42 10
# 42.0 + 10.0 = 52.0

./calculator.py --div --int 42 -4.0
# 42.0 // -4.0 = -11

./calculator.py --div --float 42 0
# Error: Division by zero is not allowed.
```

---

## tools.py

Boîte à outils NLP pour Project Gutenberg. Toutes les options sont mutuellement exclusives.

---

### `--info`

Retourne les informations d'un livre depuis le catalogue CSV de Gutenberg.

```bash
./tools.py --info 11
```

```python
{
  'id': '11',
  'title': "Alice's Adventures in Wonderland",
  'authors': 'Carroll, Lewis, 1832-1898',
  'bookshelves': "Children's Literature; ..."
}
```

> Nécessite `data/pg_catalog.csv`.

---

### `--download`

Télécharge un livre en Plain Text UTF-8 depuis Project Gutenberg et le sauvegarde dans `books/<ID>.txt`.

```bash
./tools.py --download 11
# Downloading book 11 from https://...
# Book 11 saved to 'books/11.txt'.
```

> Si le livre existe déjà localement, il n'est pas retéléchargé.

---

### `--clean`

Nettoie un texte brut provenant de Gutenberg.

**Ce que ça fait :**
- Supprime le header et le footer Gutenberg (`*** START OF ***` / `*** END OF ***`)
- Remplace les espaces et tabulations multiples par un seul espace
- Met en minuscules si `--lower` est fourni

```bash
./tools.py --clean "Oh dear!      Oh dear!" --lower
# oh dear! oh dear!
```

---

### `--tokenize`

Découpe un texte en tokens (mots ou phrases).

| Flag | Description |
|------|-------------|
| *(aucun)* | Découpe en mots |
| `--sent` | Découpe en phrases |
| `--stop` | Supprime les stopwords |
| `--punct` | Supprime la ponctuation |

```bash
./tools.py --tokenize "Alice had begun to think." --stop --punct
# ['Alice', 'begun', 'think']

./tools.py --tokenize "Alice had begun to think." --sent
# ['Alice had begun to think.']
```

---

### `--postag`

Assigne un tag grammatical (POS) à chaque token.

```bash
./tools.py --postag The Caterpillar was the first to speak
# [('The', 'DT'), ('Caterpillar', 'NNP'), ('was', 'VBD'), ...]
```

**Tags principaux :**

| Tag | Signification |
|-----|---------------|
| `NNP` | Nom propre |
| `NN` | Nom commun |
| `VB` | Verbe |
| `DT` | Déterminant |
| `JJ` | Adjectif |
| `PRP` | Pronom |

---

### `--normalize`

Réduit les tokens à leur forme canonique.

| Flag | Méthode |
|------|---------|
| *(aucun)* | Lemmatisation (forme du dictionnaire) |
| `--stem` | Stemming (suppression de suffixes) |

```bash
./tools.py --normalize The game is going on rather better now
# ['The', 'game', 'be', 'go', 'on', 'rather', 'good', 'now']

./tools.py --normalize The game is going on rather better now --stem
# ['the', 'game', 'is', 'go', 'on', 'rather', 'better', 'now']
```

> **Lemmatisation** : retourne la forme du dictionnaire (`better` → `good`).
> **Stemming** : coupe les suffixes (`going` → `go`). Plus rapide mais moins précis.

---

## bookworm.py

Moteur NLP principal. Les résultats coûteux sont automatiquement mis en cache dans `cache/` au format JSON.

---

### `--lexdiv`

Calcule les métriques de diversité lexicale d'un livre.

```bash
./bookworm.py --lexdiv 11
```

```python
{
  "tok": 27175,   # Nombre total de mots
  "typ": 2567,    # Nombre de mots uniques
  "hap": 1103,    # Mots apparaissant une seule fois (hapax legomena)
  "ttr": 0.0945,  # Type-Token Ratio = typ / tok
  "mwl": 3.9433,  # Longueur moyenne des mots (en caractères)
  "mwf": 10.5863  # Mean Word Frequency = tok / typ
}
```

> Un TTR proche de 1 indique un vocabulaire très varié.

---

### `--entities`

Extrait les personnages et les lieux d'un livre via la reconnaissance d'entités nommées (NER) avec spaCy.

```bash
./bookworm.py --entities 11
```

```python
{
  "characters": ["Alice", "Hatter", "Queen", "King", ...],
  "locations":  ["Wonderland", "London", "Paris", ...]
}
```

> Utilise le modèle léger `en_core_web_sm` de spaCy.
> Les résultats sont triés par fréquence d'apparition décroissante.

---

### `--topics`

Extrait les thèmes principaux de chaque section du livre (topic modeling).

```bash
./bookworm.py --topics 11
```

```python
{
  1: ["alice", "rabbit", "door", "key", ...],
  2: ["queen", "court", "head", "card", ...],
  ...
}
```

---

### `--summarize`

Génère un résumé du livre en quelques phrases.

```bash
./bookworm.py --summarize 11
# "Alice follows a White Rabbit down a rabbit hole..."
```

---

### `--similar`

Retourne les 5 livres les plus similaires, triés par similarité décroissante.
Utilise la vectorisation TF-IDF et la similarité cosinus sur une collection de 21 livres.

```bash
./bookworm.py --similar 11
# ["Through the Looking-Glass", "Peter Pan", ...]
```

---

### `--card`

Compile toutes les informations d'un livre en un seul dictionnaire structuré.

```bash
./bookworm.py --card 11
```

```python
{
  "info":     {"id": "11", "authors": "...", "bookshelves": "..."},
  "lexdiv":   {"tok": ..., "typ": ..., "hap": ..., "ttr": ..., "mwl": ..., "mwf": ...},
  "topics":   {1: [...], 2: [...], 3: [...], 4: [...]},
  "entities": {"characters": [...], "locations": [...]},
  "summary":  "...",
  "similar":  ["title1", ..., "title5"]
}
```

> Réutilise automatiquement les résultats en cache si disponibles.

---

## Bonus

### `--author`

Télécharge tous les livres écrits par un auteur donné.

```bash
./tools.py --author "Carroll, Lewis"
```

---

### `--category`

Télécharge tous les livres d'une catégorie donnée.

```bash
./tools.py --category "Science Fiction"
```

---

### `--export`

Exporte la book card dans un format externe. À utiliser avec `--card`.

```bash
./bookworm.py --card 11 --export json
# Sauvegarde : data/card_11.json

./bookworm.py --card 11 --export pdf
# Sauvegarde : data/card_11.pdf
```