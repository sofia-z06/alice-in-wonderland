# Alice's Adventures in Wonderland

Projet Epitech | Moteur NLP léger pour analyser des livres de [Project Gutenberg](https://www.gutenberg.org).

## Présentation

Ce projet transforme des livres en texte brut en données structurées : diversité lexicale, entités nommées, thèmes, résumés et similarités entre livres.

## Installation

```bash
git clone https://github.com/EpitechBachelorPromo2028/B-AIA-200-NCE-2-1-aliceinwonderland-3.git
cd https://github.com/EpitechBachelorPromo2028/B-AIA-200-NCE-2-1-aliceinwonderland-3.git

pip install requests spacy fpdf2
python -m spacy download en_core_web_sm
```

> Le fichier `pg_catalog.csv` doit être téléchargé depuis [gutenberg.org](https://www.gutenberg.org/cache/epub/feeds/pg_catalog.csv.gz) et placé dans `data/`.

## Structure

```
projet/
├── calculator.py       # Calculatrice CLI
├── tools.py            # Outils NLP
├── bookworm.py         # Moteur NLP principal
├── notebooks/          # Notebooks de développement
├── books/              # Livres téléchargés
├── cache/              # Résultats mis en cache
├── data/               # Catalogue CSV Gutenberg
└── docs/
    └── features.md     # Documentation complète des fonctionnalités
```

## Usage rapide

```bash
# Bootstrap
./calculator.py --add 42 10
./tools.py --info 11
./tools.py --download 11
./tools.py --clean "Oh dear!   Oh dear!" --lower

# Moteur NLP
./bookworm.py --lexdiv 11
./bookworm.py --entities 11
./bookworm.py --topics 11
./bookworm.py --summarize 11
./bookworm.py --similar 11
./bookworm.py --card 11
./bookworm.py --card 11 --export json
./bookworm.py --card 11 --export pdf
```

## Auteurs

- **Sofia Zguiri**
- **Sarra Boukadida**