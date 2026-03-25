#!/usr/bin/env python3
import argparse
import sys
import os
import json
import re
from collections import Counter

from tools import get_book_info, download_book, clean_text

CACHE_DIR = "cache"
BOOKS_DIR = "books"

BOOK_COLLECTION = {
    11:    "Alice's Adventures in Wonderland",
    12:    "Through the Looking-Glass",
    16:    "Peter Pan",
    55:    "The Wonderful Wizard of Oz",
    113:   "The Secret Garden",
    120:   "Treasure Island",
    236:   "The Jungle Book",
    108:   "The Return of Sherlock Holmes",
    834:   "The Memoirs of Sherlock Holmes",
    863:   "The Mysterious Affair at Styles",
    1661:  "The Adventures of Sherlock Holmes",
    61262: "Poirot Investigates",
    69087: "The Murder of Roger Ackroyd",
    70114: "The Big Four",
    35:    "The Time Machine",
    36:    "The War of the Worlds",
    84:    "Frankenstein",
    159:   "The Island of Doctor Moreau",
    164:   "Twenty Thousand Leagues under the Sea",
    345:   "Dracula",
    68283: "The Call of Cthulhu",
}

FALSE_POSITIVES = {
    "Said", "Miss", "Beau", "Stolen", "Esq", "Hjckrrh",
    "Ma", "Brandy", "extras", "fig", "turkey", "Latin Grammar",
    "Majesty", "Down", "Latitude", "Longitude", "Hearthrug",
    "Caucus", "Dinn", "Pennyworth", "Kings", "O Mouse",
    "Beautiful Soup", "Lobster Quadrille", "Lobster",
}

LOCATION_BLACKLIST = {
    "King", "Queen", "Duchess", "Dinah", "Cat", "Mouse",
    "Crab", "Magpie", "Pigeon", "Tortoise", "Dodo", "Lory",
    "Tillie", "Cheshire Cat", "the Cheshire Cat",
    "the Lobster Quadrille", "Lobster Quadrille",
}

STOPWORDS = {
    'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
    'of', 'with', 'by', 'from', 'is', 'are', 'was', 'were', 'be', 'been',
    'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could',
    'should', 'may', 'might', 'can', 'i', 'you', 'he', 'she', 'it', 'we',
    'they', 'what', 'which', 'who', 'when', 'where', 'why', 'how', 'that',
    'this', 'these', 'those', 'not', 'no', 'yes', 'as', 'if', 'so', 'than',
    'its', 'your', 'our', 'their', 'my', 'his', 'her', 'am'
}

# Nombre minimum de mots pour qu'un texte soit considéré valide
MIN_WORD_COUNT = 100

def load_cache(book_id, feature):
    """Charge un résultat depuis le cache si disponible."""
    path = os.path.join(CACHE_DIR, f"{book_id}_{feature}.json")
    if os.path.exists(path):
        # Vérifie que le fichier cache n'est pas vide
        if os.path.getsize(path) == 0:
            print(f"Warning: Cache file for {feature} is empty. Recomputing...")
            return None
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        except json.JSONDecodeError:
            print(f"Warning: Cache file for {feature} is corrupted. Recomputing...")
            return None
    return None


def save_cache(book_id, feature, data):
    """Sauvegarde un résultat dans le cache."""
    os.makedirs(CACHE_DIR, exist_ok=True)
    path = os.path.join(CACHE_DIR, f"{book_id}_{feature}.json")
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except OSError as e:
        print(f"Warning: Could not save cache for {feature}: {e}")


def get_book_text(book_id):
    """
    Charge le texte nettoyé d'un livre.
    Vérifie que le contenu est valide avant de le retourner.
    """
    book_path = os.path.join(BOOKS_DIR, f"{book_id}.txt")

    # Télécharge si nécessaire
    if not os.path.exists(book_path):
        print(f"Book {book_id} not found locally. Downloading...")
        download_book(book_id)

    # Vérifie que le fichier n'est pas vide
    if os.path.getsize(book_path) == 0:
        print(f"Error: Book file '{book_path}' is empty.")
        sys.exit(1)

    try:
        with open(book_path, encoding="utf-8") as f:
            raw = f.read()
    except UnicodeDecodeError:
        print(f"Error: Book file '{book_path}' has an encoding issue. Expected UTF-8.")
        sys.exit(1)

    # Nettoie le texte
    text = clean_text(raw)

    # Vérifie que le texte nettoyé contient assez de contenu
    word_count = len(re.findall(r'\b[a-zA-Z]+\b', text))
    if word_count < MIN_WORD_COUNT:
        print(f"Error: Book {book_id} appears to be corrupted or not a valid text book.")
        print(f"  Only {word_count} words found after cleaning (minimum: {MIN_WORD_COUNT}).")
        print("  Try deleting the file and re-downloading: rm books/{book_id}.txt")
        sys.exit(1)

    return text

def lexdiv(book_id):
    """
    Calcule les métriques de diversité lexicale d'un livre.
    """
    cached = load_cache(book_id, "lexdiv")
    if cached:
        print("(Loaded from cache)")
        return cached

    text = get_book_text(book_id)
    tokens = re.findall(r'\b[a-zA-Z]+\b', text.lower())

    tok = len(tokens)
    if tok == 0:
        print(f"Error: No words found in book {book_id} after tokenization.")
        sys.exit(1)

    freq_map = {}
    for token in tokens:
        freq_map[token] = freq_map.get(token, 0) + 1

    typ = len(freq_map)
    hap = sum(1 for count in freq_map.values() if count == 1)
    ttr = round(typ / tok, 4)
    mwl = round(sum(len(t) for t in tokens) / tok, 4)
    mwf = round(tok / typ, 4)

    result = {"tok": tok, "typ": typ, "hap": hap,
              "ttr": ttr, "mwl": mwl, "mwf": mwf}

    save_cache(book_id, "lexdiv", result)
    return result

def entities(book_id):
    """
    Extrait les personnages et les lieux via spaCy NER.
    """
    cached = load_cache(book_id, "entities")
    if cached:
        print("(Loaded from cache)")
        return cached

    try:
        import spacy
    except ImportError:
        print("Error: spaCy is not installed. Run: pip install spacy")
        print("Then: python -m spacy download en_core_web_sm")
        sys.exit(1)

    try:
        nlp = spacy.load("en_core_web_sm")
    except OSError:
        print("Error: spaCy model not found. Run: python -m spacy download en_core_web_sm")
        sys.exit(1)

    text = get_book_text(book_id)
    print(f"Extracting entities from book {book_id}... (this may take a moment)")
    nlp.max_length = len(text) + 1

    try:
        doc = nlp(text)
    except Exception as e:
        print(f"Error: spaCy failed to process book {book_id}: {e}")
        sys.exit(1)

    characters_set = {}
    locations_set = {}

    for ent in doc.ents:
        name = " ".join(ent.text.strip().split())
        if len(name) < 2: continue
        if any(char.isdigit() for char in name): continue
        if "'s" in name or "\u2019s" in name: continue
        if "_" in name: continue
        if ". " in name: continue
        if ent.label_ == "PERSON" and name[0].islower(): continue
        if name in FALSE_POSITIVES: continue

        if ent.label_ == "PERSON":
            characters_set[name] = characters_set.get(name, 0) + 1
        elif ent.label_ in ("GPE", "LOC"):
            if name not in LOCATION_BLACKLIST:
                locations_set[name] = locations_set.get(name, 0) + 1

    characters = [n for n, _ in sorted(characters_set.items(), key=lambda x: x[1], reverse=True)]
    locations  = [n for n, _ in sorted(locations_set.items(),  key=lambda x: x[1], reverse=True)]

    result = {"characters": characters, "locations": locations}
    save_cache(book_id, "entities", result)
    return result

def topics(book_id, num_sections=4, top_n=10):
    """
    Extrait les thèmes principaux de chaque section du livre.
    """
    cached = load_cache(book_id, "topics")
    if cached:
        print("(Loaded from cache)")
        return {int(k): v for k, v in cached.items()}

    text = get_book_text(book_id)
    text = text.strip()

    # Vérifie que le texte est assez long pour être divisé
    if len(text) < num_sections * 100:
        print(f"Error: Book {book_id} is too short to be divided into {num_sections} sections.")
        sys.exit(1)

    section_size = len(text) // num_sections
    result = {}

    for i in range(num_sections):
        start = i * section_size
        end = len(text) if i == num_sections - 1 else (i + 1) * section_size
        section = text[start:end]

        tokens = re.findall(r'\b\w+\b', section.lower())
        tokens = [t for t in tokens if t not in STOPWORDS and len(t) > 2]

        if not tokens:
            print(f"Warning: Section {i + 1} of book {book_id} contains no meaningful words.")
            result[i + 1] = []
            continue

        counter = Counter(tokens)
        result[i + 1] = [word for word, _ in counter.most_common(top_n)]

    save_cache(book_id, "topics", result)
    return result

def summarize(book_id, num_sentences=3):
    """
    Résume un livre via extraction de phrases par fréquence.
    """
    cached = load_cache(book_id, "summary")
    if cached:
        print("(Loaded from cache)")
        return cached

    text = get_book_text(book_id)

    # Découpe en phrases
    parts = re.split(r'([.!?])', text)
    sentences = []
    for i in range(0, len(parts) - 1, 2):
        sentence = (parts[i] + parts[i + 1]).strip()
        if len(sentence) > 20:  # Ignore les phrases trop courtes
            sentences.append(sentence)

    if not sentences:
        print(f"Error: Could not extract any sentences from book {book_id}.")
        sys.exit(1)

    if len(sentences) <= num_sentences:
        result = '\n'.join(sentences)
        save_cache(book_id, "summary", result)
        return result

    # Fréquence des mots
    all_words = []
    for sentence in sentences:
        all_words.extend(re.findall(r'\b\w+\b', sentence.lower()))

    if not all_words:
        print(f"Error: No words found in book {book_id} for summarization.")
        sys.exit(1)

    word_freq = Counter(all_words)

    # Score des phrases
    sentence_scores = {}
    for i, sentence in enumerate(sentences):
        words = re.findall(r'\b\w+\b', sentence.lower())
        sentence_scores[i] = sum(word_freq.get(w, 0) for w in words)

    top_indices = sorted(
        sorted(sentence_scores, key=sentence_scores.get, reverse=True)[:num_sentences]
    )
    result = '\n'.join(sentences[i] for i in top_indices)

    save_cache(book_id, "summary", result)
    return result

def similar(book_id):
    """
    Retourne les 5 livres les plus similaires via TF-IDF et similarité cosinus.
    """
    cached = load_cache(book_id, "similar")
    if cached:
        print("(Loaded from cache)")
        return cached

    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity
    except ImportError:
        print("Error: scikit-learn is not installed. Run: pip install scikit-learn")
        sys.exit(1)

    if book_id not in BOOK_COLLECTION:
        print(f"Error: Book {book_id} is not in the similarity collection.")
        print(f"Available IDs: {list(BOOK_COLLECTION.keys())}")
        sys.exit(1)

    print("Loading and vectorizing book collection... (this may take a moment)")

    texts = {}
    failed = []
    for bid, title in BOOK_COLLECTION.items():
        try:
            texts[bid] = get_book_text(bid)
        except SystemExit:
            # get_book_text appelle sys.exit en cas d'erreur
            # on attrape ça pour continuer avec les autres livres
            failed.append(f"{bid} ({title})")

    if failed:
        print(f"Warning: Could not load {len(failed)} book(s): {', '.join(failed)}")

    if book_id not in texts:
        print(f"Error: Could not load the target book {book_id}.")
        sys.exit(1)

    if len(texts) < 2:
        print("Error: Not enough books loaded to compute similarity (need at least 2).")
        sys.exit(1)

    book_ids = list(texts.keys())
    corpus = [texts[bid] for bid in book_ids]

    try:
        vectorizer = TfidfVectorizer(max_features=5000, stop_words='english')
        tfidf_matrix = vectorizer.fit_transform(corpus)
    except ValueError as e:
        print(f"Error: TF-IDF vectorization failed: {e}")
        sys.exit(1)

    target_index = book_ids.index(book_id)
    similarities = cosine_similarity(tfidf_matrix[target_index], tfidf_matrix).flatten()

    similar_indices = similarities.argsort()[::-1]
    result = []
    for idx in similar_indices:
        if book_ids[idx] != book_id:
            result.append(BOOK_COLLECTION[book_ids[idx]])
        if len(result) == 5:
            break

    save_cache(book_id, "similar", result)
    return result

def card(book_id):
    """
    Compile toutes les informations d'un livre en un seul dictionnaire.
    """
    print(f"Building card for book {book_id}...")

    info = get_book_info(book_id)
    book_info = {
        "id": info["id"],
        "authors": info["authors"],
        "bookshelves": info["bookshelves"]
    }

    # Chaque section est calculée indépendamment
    # Si une section échoue, on affiche un avertissement et on continue
    card_data = {"info": book_info}

    sections = {
        "lexdiv":   lexdiv,
        "topics":   topics,
        "entities": entities,
        "summary":  summarize,
        "similar":  similar,
    }

    for key, func in sections.items():
        try:
            card_data[key] = func(book_id)
        except SystemExit:
            print(f"Warning: Could not compute '{key}' for book {book_id}. Skipping.")
            card_data[key] = None

    save_cache(book_id, "card", card_data)
    return card_data

def export_json(book_id, card_data):
    """Exporte la book card en JSON dans data/."""
    os.makedirs("data", exist_ok=True)
    path = os.path.join("data", f"card_{book_id}.json")
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(card_data, f, indent=2, ensure_ascii=False)
        print(f"Book card exported to '{path}'.")
    except OSError as e:
        print(f"Error: Could not write JSON file: {e}")
        sys.exit(1)
    return path


def export_pdf(book_id, card_data):
    """Exporte la book card en PDF dans data/."""
    try:
        from fpdf import FPDF, XPos, YPos
    except ImportError:
        print("Error: fpdf2 is not installed. Run: pip install fpdf2")
        sys.exit(1)

    import unicodedata

    def clean(text):
        replacements = {
            "\u2014": "-", "\u2013": "-", "\u2018": "'", "\u2019": "'",
            "\u201c": '"', "\u201d": '"', "\u2026": "...",
        }
        for char, replacement in replacements.items():
            text = text.replace(char, replacement)
        normalized = unicodedata.normalize("NFKD", str(text))
        return normalized.encode("latin-1", errors="ignore").decode("latin-1")

    os.makedirs("data", exist_ok=True)
    path = os.path.join("data", f"card_{book_id}.pdf")

    try:
        pdf = FPDF()
        pdf.add_page()
        pdf.set_auto_page_break(auto=True, margin=15)
        W = pdf.w - pdf.l_margin - pdf.r_margin

        # Titre
        pdf.set_font("Helvetica", "B", 20)
        book_title = BOOK_COLLECTION.get(int(book_id), f"Book {book_id}")
        pdf.cell(W, 12, clean(book_title), new_x=XPos.LMARGIN, new_y=YPos.NEXT, align="C")
        pdf.ln(4)
        pdf.line(10, pdf.get_y(), 200, pdf.get_y())
        pdf.ln(6)

        # Informations
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(W, 8, "Informations", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(W, 6, clean(f"Auteur(s) : {card_data['info'].get('authors', 'N/A')}"),
                 new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.multi_cell(W, 6, clean(f"Categories : {card_data['info'].get('bookshelves', 'N/A')}"))
        pdf.ln(4)

        # Diversité lexicale
        if card_data.get("lexdiv"):
            pdf.set_font("Helvetica", "B", 12)
            pdf.cell(W, 8, "Diversite lexicale", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            pdf.set_font("Helvetica", "", 10)
            ld = card_data["lexdiv"]
            pdf.cell(W, 6, f"Tokens : {ld['tok']}   |   Uniques : {ld['typ']}   |   Hapax : {ld['hap']}",
                     new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            pdf.cell(W, 6, f"TTR : {ld['ttr']}   |   Longueur moy. : {ld['mwl']}   |   Freq. moy. : {ld['mwf']}",
                     new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            pdf.ln(4)

        # Résumé
        if card_data.get("summary"):
            pdf.set_font("Helvetica", "B", 12)
            pdf.cell(W, 8, "Resume", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            pdf.set_font("Helvetica", "", 10)
            sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', card_data["summary"]) if s.strip()]
            for sentence in sentences:
                pdf.multi_cell(W, 6, clean(sentence))
                pdf.ln(2)
            pdf.ln(2)

        # Entités
        if card_data.get("entities"):
            pdf.set_font("Helvetica", "B", 12)
            pdf.cell(W, 8, "Personnages & Lieux", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            pdf.set_font("Helvetica", "", 10)
            characters = ", ".join(card_data["entities"].get("characters", [])[:10])
            locations  = ", ".join(card_data["entities"].get("locations",  [])[:10])
            pdf.multi_cell(W, 6, clean(f"Personnages : {characters or 'N/A'}"))
            pdf.ln(2)
            pdf.multi_cell(W, 6, clean(f"Lieux : {locations or 'N/A'}"))
            pdf.ln(4)

        # Topics
        if card_data.get("topics"):
            pdf.set_font("Helvetica", "B", 12)
            pdf.cell(W, 8, "Themes principaux", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            pdf.set_font("Helvetica", "", 10)
            for section_id, words in card_data["topics"].items():
                pdf.cell(W, 6, clean(f"Section {section_id} : {', '.join(words)}"),
                         new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            pdf.ln(4)

        # Livres similaires
        if card_data.get("similar"):
            pdf.set_font("Helvetica", "B", 12)
            pdf.cell(W, 8, "Livres similaires", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            pdf.set_font("Helvetica", "", 10)
            for i, title in enumerate(card_data["similar"], 1):
                pdf.cell(W, 6, clean(f"{i}. {title}"), new_x=XPos.LMARGIN, new_y=YPos.NEXT)

        pdf.output(path)
        print(f"Book card exported to '{path}'.")

    except Exception as e:
        print(f"Error: PDF generation failed: {e}")
        sys.exit(1)

    return path

def create_parser():
    parser = argparse.ArgumentParser(
        description="Moteur NLP pour analyser des livres de Project Gutenberg."
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--lexdiv",   type=int, metavar="ID")
    group.add_argument("--entities", type=int, metavar="ID")
    group.add_argument("--topics",   type=int, metavar="ID")
    group.add_argument("--summarize",type=int, metavar="ID")
    group.add_argument("--similar",  type=int, metavar="ID")
    group.add_argument("--card",     type=int, metavar="ID")
    parser.add_argument("--export", choices=["json", "pdf"], metavar="FORMAT")
    return parser


def main():
    parser = create_parser()
    args = parser.parse_args()

    if args.lexdiv:
        print(lexdiv(args.lexdiv))
    elif args.entities:
        print(entities(args.entities))
    elif args.topics:
        print(topics(args.topics))
    elif args.summarize:
        print(summarize(args.summarize))
    elif args.similar:
        print(similar(args.similar))
    elif args.card:
        result = card(args.card)
        if args.export == "json":
            export_json(args.card, result)
        elif args.export == "pdf":
            export_pdf(args.card, result)
        else:
            print(result)


if __name__ == "__main__":
    main()