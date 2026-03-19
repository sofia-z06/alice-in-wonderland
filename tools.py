#!/usr/bin/env python3
import argparse
import sys
import re
import csv
import os
import requests

CATALOG_PATH = "data/pg_catalog.csv"
BOOKS_DIR = "books"
GUTENBERG_URL = "https://www.gutenberg.org/cache/epub/{id}/pg{id}.txt"
GUTENBERG_START = "*** START OF THE PROJECT GUTENBERG EBOOK"
GUTENBERG_END = "*** END OF THE PROJECT GUTENBERG EBOOK"

STOPWORDS = {
    'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
    'of', 'with', 'by', 'from', 'is', 'are', 'was', 'were', 'be', 'been',
    'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could',
    'should', 'may', 'might', 'can', 'i', 'you', 'he', 'she', 'it', 'we',
    'they', 'what', 'which', 'who', 'when', 'where', 'why', 'how', 'that',
    'this', 'these', 'those', 'not', 'no', 'yes', 'as', 'if', 'so', 'than'
}

PUNCTUATION = set('!"#$%&\'()*+,-./:;<=>?@[\\]^_`{|}~')

POS_TAGS = {
    'the': 'DT', 'a': 'DT', 'an': 'DT', 'this': 'DT', 'that': 'DT',
    'is': 'VBZ', 'are': 'VBP', 'was': 'VBD', 'were': 'VBD',
    'be': 'VB', 'been': 'VBN', 'being': 'VBG',
    'have': 'VB', 'has': 'VBZ', 'had': 'VBD',
    'do': 'VB', 'does': 'VBZ', 'did': 'VBD',
    'can': 'MD', 'could': 'MD', 'will': 'MD', 'would': 'MD',
    'should': 'MD', 'may': 'MD', 'might': 'MD', 'must': 'MD',
    'i': 'PRP', 'you': 'PRP', 'he': 'PRP', 'she': 'PRP', 'it': 'PRP',
    'we': 'PRP', 'they': 'PRP',
    'my': 'PRP$', 'your': 'PRP$', 'his': 'PRP$', 'her': 'PRP$',
    'its': 'PRP$', 'our': 'PRP$', 'their': 'PRP$',
    'and': 'CC', 'or': 'CC', 'but': 'CC',
    'in': 'IN', 'on': 'IN', 'at': 'IN', 'to': 'TO', 'for': 'IN',
    'of': 'IN', 'with': 'IN', 'by': 'IN', 'from': 'IN',
    'not': 'RB', 'no': 'RB', 'very': 'RB', 'well': 'RB', 'just': 'RB',
    'first': 'JJ', 'speak': 'VB', 'what': 'WP', 'size': 'NN', 'want': 'VB',
}

LEMMA_DICT = {
    'running': 'run', 'runs': 'run', 'ran': 'run',
    'going': 'go', 'goes': 'go', 'went': 'go', 'gone': 'go',
    'being': 'be', 'been': 'be', 'is': 'be', 'are': 'be',
    'was': 'be', 'were': 'be', 'am': 'be',
    'having': 'have', 'has': 'have', 'had': 'have',
    'getting': 'get', 'gets': 'get', 'got': 'get',
    'making': 'make', 'makes': 'make', 'made': 'make',
    'doing': 'do', 'does': 'do', 'did': 'do',
    'saying': 'say', 'says': 'say', 'said': 'say',
    'taking': 'take', 'takes': 'take', 'took': 'take', 'taken': 'take',
    'coming': 'come', 'comes': 'come', 'came': 'come',
    'better': 'good', 'best': 'good',
    'worse': 'bad', 'worst': 'bad',
    'bigger': 'big', 'biggest': 'big',
    'smaller': 'small', 'smallest': 'small',
}

def get_book_info(book_id):
    """
    Lit le fichier pg_catalog.csv et retourne les informations
    du livre correspondant a l'ID donne.
    """
    if not os.path.exists(CATALOG_PATH):
        print(f"Error: Catalog file not found at '{CATALOG_PATH}'.")
        sys.exit(1)

    with open(CATALOG_PATH, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row.get("Text#") == str(book_id):
                return {
                    "id": str(book_id),
                    "title": row.get("Title", ""),
                    "authors": row.get("Authors", ""),
                    "bookshelves": row.get("Bookshelves", "")
                }

    print(f"Error: Book with ID {book_id} not found in catalog.")
    sys.exit(1)

def download_book(book_id):
    """
    Telecharge le livre depuis Project Gutenberg et le sauvegarde dans books/.
    """
    os.makedirs(BOOKS_DIR, exist_ok=True)
    output_path = os.path.join(BOOKS_DIR, f"{book_id}.txt")

    if os.path.exists(output_path):
        print(f"Book {book_id} already exists at '{output_path}'.")
        return output_path

    url = GUTENBERG_URL.format(id=book_id)
    print(f"Downloading book {book_id} from {url}...")

    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
    except requests.exceptions.ConnectionError:
        print("Error: No internet connection.")
        sys.exit(1)
    except requests.exceptions.Timeout:
        print("Error: The request timed out.")
        sys.exit(1)
    except requests.exceptions.HTTPError as e:
        print(f"Error: Failed to download book {book_id}. {e}")
        sys.exit(1)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(response.text)

    print(f"Book {book_id} saved to '{output_path}'.")
    return output_path

# ========== BONUS: AUTHOR & CATEGORY ==========
def get_books_by_author(author_name):
    """Recherche tous les livres d'un auteur dans le catalogue."""
    if not os.path.exists(CATALOG_PATH):
        print(f"Error: Catalog file not found at '{CATALOG_PATH}'.")
        sys.exit(1)

    books = []
    with open(CATALOG_PATH, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if author_name.lower() in row.get("Authors", "").lower():
                book_id = row.get("Text#")
                if book_id:
                    books.append((int(book_id), {
                        "id": book_id,
                        "title": row.get("Title", ""),
                        "authors": row.get("Authors", ""),
                        "bookshelves": row.get("Bookshelves", "")
                    }))
    return books

def get_books_by_category(category_name):
    """Recherche tous les livres d'une categorie dans le catalogue."""
    if not os.path.exists(CATALOG_PATH):
        print(f"Error: Catalog file not found at '{CATALOG_PATH}'.")
        sys.exit(1)

    books = []
    with open(CATALOG_PATH, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if category_name.lower() in row.get("Bookshelves", "").lower():
                book_id = row.get("Text#")
                if book_id:
                    books.append((int(book_id), {
                        "id": book_id,
                        "title": row.get("Title", ""),
                        "authors": row.get("Authors", ""),
                        "bookshelves": row.get("Bookshelves", "")
                    }))
    return books

def clean_text(text, lower=False):
    """
    Nettoie un texte brut de Project Gutenberg.
    Supprime header/footer, normalise les espaces, lowercase optionnel.
    """
    # Suppression du header
    start_index = text.find(GUTENBERG_START)
    if start_index != -1:
        start_index = text.find("\n", start_index) + 1
        text = text[start_index:]

    # Suppression du footer
    end_index = text.find(GUTENBERG_END)
    if end_index != -1:
        text = text[:end_index]

    # Normalisation des espaces et tabulations multiples
    text = re.sub(r"[ \t]+", " ", text)
    lines = [line.strip() for line in text.splitlines()]
    text = "\n".join(lines)
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = text.strip()

    if lower:
        text = text.lower()

    return text

def tokenize(text, sent=False, stop=False, punct=False):
    """
    Decoupe un texte en tokens (mots ou phrases).
    - sent=True  : decoupe en phrases
    - stop=True  : supprime les stopwords
    - punct=True : supprime la ponctuation
    """
    if sent:
        tokens = re.split(r'[.!?]+', text)
        tokens = [s.strip() for s in tokens if s.strip()]
    else:
        tokens = re.findall(r'\b\w+\b', text)

    if stop:
        tokens = [t for t in tokens if t.lower() not in STOPWORDS]

    if punct:
        tokens = [t for t in tokens if t not in PUNCTUATION]

    return tokens

def postag(tokens):
    """
    Assigne un tag grammatical (POS) a chaque token.
    Retourne une liste de tuples : [('token', 'TAG'), ...]
    """
    tagged = []
    for token in tokens:
        token_lower = token.lower().rstrip('.,!?;:')

        if token_lower in POS_TAGS:
            tag = POS_TAGS[token_lower]
        elif token[0].isupper():
            tag = 'NNP'  # Nom propre
        elif token.lower().endswith('s') and len(token) > 1:
            tag = 'NNS'  # Nom pluriel
        else:
            tag = 'NN'   # Nom commun par defaut

        tagged.append((token, tag))

    return tagged

def normalize(tokens, stem=False):
    """
    Reduit une liste de tokens a leur forme canonique.
    - stem=False : lemmatisation (par defaut)
    - stem=True  : stemming (suppression de suffixes)
    """
    result = []

    for token in tokens:
        token_lower = token.lower()

        if stem:
            # Stemming : suppression des suffixes courants
            if token_lower.endswith('ing'):
                result.append(token_lower[:-3])
            elif token_lower.endswith('ed'):
                result.append(token_lower[:-2])
            elif token_lower.endswith('ly'):
                result.append(token_lower[:-2])
            elif token_lower.endswith('tion'):
                result.append(token_lower[:-4])
            elif token_lower.endswith('s') and len(token_lower) > 2:
                result.append(token_lower[:-1])
            else:
                result.append(token_lower)
        else:
            # Lemmatisation : cherche dans le dictionnaire
            result.append(LEMMA_DICT.get(token_lower, token_lower))

    return result

def create_parser():
    """
    Cree et configure le parser d'arguments pour tools.py.
    """
    parser = argparse.ArgumentParser(
        description="Outils NLP pour Project Gutenberg."
    )

    # Une seule action principale a la fois
    group = parser.add_mutually_exclusive_group(required=True)

    group.add_argument("--info", type=int, metavar="ID",
                       help="Affiche les informations d'un livre.")
    group.add_argument("--download", type=int, metavar="ID",
                       help="Telecharge un livre depuis Project Gutenberg.")
    group.add_argument("--author", type=str, metavar="NAME",
                       help="[BONUS] Telecharge tous les livres d'un auteur.")
    group.add_argument("--category", type=str, metavar="CATEGORY",
                       help="[BONUS] Telecharge tous les livres d'une categorie.")
    group.add_argument("--clean", type=str, metavar="TEXT",
                       help="Nettoie un texte Gutenberg.")
    group.add_argument("--tokenize", type=str, metavar="TEXT",
                       help="Decoupe un texte en tokens.")
    group.add_argument("--postag", nargs="+", metavar="TOKEN",
                       help="Assigne des tags grammaticaux a une liste de tokens.")
    group.add_argument("--normalize", nargs="+", metavar="TOKEN",
                       help="Normalise une liste de tokens.")

    # Flags optionnels
    parser.add_argument("--lower", action="store_true",
                        help="Met en minuscules (avec --clean).")
    parser.add_argument("--sent", action="store_true",
                        help="Decoupe en phrases (avec --tokenize).")
    parser.add_argument("--stop", action="store_true",
                        help="Supprime les stopwords (avec --tokenize).")
    parser.add_argument("--punct", action="store_true",
                        help="Supprime la ponctuation (avec --tokenize).")
    parser.add_argument("--stem", action="store_true",
                        help="Utilise le stemming (avec --normalize).")

    return parser

def main():
    parser = create_parser()
    args = parser.parse_args()

    if args.info:
        print(get_book_info(args.info))

    elif args.download:
        download_book(args.download)

    elif args.author:
        books = get_books_by_author(args.author)
        if books:
            print(f"Found {len(books)} book(s) by {args.author}:")
            for book_id, info in books[:10]:
                download_book(book_id)
                print(f"  - {info['title']} (ID: {book_id})")
            if len(books) > 10:
                print(f"  ... and {len(books) - 10} more books")
        else:
            print(f"No books found by author: {args.author}")

    elif args.category:
        books = get_books_by_category(args.category)
        if books:
            print(f"Found {len(books)} book(s) in category {args.category}:")
            for book_id, info in books[:10]:
                download_book(book_id)
                print(f"  - {info['title']} (ID: {book_id})")
            if len(books) > 10:
                print(f"  ... and {len(books) - 10} more books")
        else:
            print(f"No books found in category: {args.category}")

    elif args.clean is not None:
        print(clean_text(args.clean, lower=args.lower))

    elif args.tokenize is not None:
        print(tokenize(args.tokenize, sent=args.sent,
                       stop=args.stop, punct=args.punct))

    elif args.postag:
        print(postag(args.postag))

    elif args.normalize:
        print(normalize(args.normalize, stem=args.stem))


if __name__ == "__main__":
    main()