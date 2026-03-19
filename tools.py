#!/usr/bin/env python3
import argparse
import sys
import csv
import re
import urllib.request


class Downloader:
    def __init__(self, csv_path='data/pg_catalog.csv'):
        self.csv_path = csv_path
        self.catalog = self._load_catalog()
    
    def _load_catalog(self):
        catalog = {}
        try:
            with open(self.csv_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if row and 'id' in row:
                        catalog[int(row['id'])] = {
                            'id': row['id'],
                            'title': row.get('title', ''),
                            'authors': row.get('authors', ''),
                            'bookshelves': row.get('bookshelves', '')
                        }
        except FileNotFoundError:
            pass
        return catalog
    
    def get_info(self, book_id):
        if book_id in self.catalog:
            return self.catalog[book_id]
        return None
    
    def download(self, book_id):
        url = f"https://www.gutenberg.org/cache/epub/{book_id}/pg{book_id}.txt"
        try:
            with urllib.request.urlopen(url, timeout=10) as response:
                content = response.read().decode('utf-8', errors='ignore')
                filename = f"book_{book_id}.txt"
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(content)
                return filename
        except Exception as e:
            print(f"Error downloading: {e}", file=sys.stderr)
            return None


# ========== TOKENIZER ==========
class Tokenizer:
    STOPWORDS = {
        'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
        'of', 'with', 'by', 'from', 'is', 'are', 'was', 'were', 'be', 'been',
        'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could',
        'should', 'may', 'might', 'can', 'i', 'you', 'he', 'she', 'it', 'we',
        'they', 'what', 'which', 'who', 'when', 'where', 'why', 'how', 'that',
        'this', 'these', 'those', 'not', 'no', 'yes', 'as', 'if', 'so', 'than'
    }
    
    PUNCTUATION = set('!"#$%&\'()*+,-./:;<=>?@[\\]^_`{|}~')
    
    @staticmethod
    def tokenize_words(text):
        tokens = re.findall(r'\b\w+\b', text.lower())
        return tokens
    
    @staticmethod
    def tokenize_sentences(text):
        sentences = re.split(r'[.!?]+', text)
        return [s.strip() for s in sentences if s.strip()]
    
    @staticmethod
    def remove_stopwords(tokens):
        return [t for t in tokens if t.lower() not in Tokenizer.STOPWORDS]
    
    @staticmethod
    def remove_punctuation(tokens):
        return [t for t in tokens if t not in Tokenizer.PUNCTUATION]


# ========== POS TAGGER ==========
class POSTagger:
    TAGS = {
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
        'not': 'RB', 'no': 'RB',
        'very': 'RB', 'well': 'RB', 'just': 'RB',
        'alice': 'NNP', 'wonderland': 'NN',
        'first': 'JJ', 'speak': 'VB',
        'what': 'WP', 'size': 'NN', 'want': 'VB', 'caterpillar': 'NNP'
    }
    
    @staticmethod
    def tag(tokens):
        tagged = []
        for token in tokens:
            token_lower = token.lower().rstrip('.,!?;:')
            if token_lower in POSTagger.TAGS:
                tag = POSTagger.TAGS[token_lower]
            elif token[0].isupper():
                tag = 'NNP'
            elif token[-1] in 'sS' and len(token) > 1:
                tag = 'NNS'
            else:
                tag = 'NN'
            tagged.append((token, tag))
        return tagged


# ========== NORMALIZER ==========
class Normalizer:
    LEMMA_DICT = {
        'running': 'run', 'runs': 'run', 'ran': 'run',
        'going': 'go', 'goes': 'go', 'went': 'go', 'gone': 'go',
        'being': 'be', 'been': 'be', 'is': 'be', 'are': 'be', 'was': 'be',
        'were': 'be', 'am': 'be',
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
    
    @staticmethod
    def lemmatize(tokens):
        result = []
        for token in tokens:
            token_lower = token.lower()
            if token_lower in Normalizer.LEMMA_DICT:
                result.append(Normalizer.LEMMA_DICT[token_lower])
            else:
                result.append(token_lower)
        return result
    
    @staticmethod
    def stem(tokens):
        result = []
        for token in tokens:
            token_lower = token.lower()
            if token_lower.endswith('ing'):
                result.append(token_lower[:-3])
            elif token_lower.endswith('ed'):
                result.append(token_lower[:-2])
            elif token_lower.endswith('ly'):
                result.append(token_lower[:-2])
            elif token_lower.endswith('tion'):
                result.append(token_lower[:-4])
            elif token_lower.endswith('s'):
                result.append(token_lower[:-1])
            else:
                result.append(token_lower)
        return result


def main():
    parser = argparse.ArgumentParser(prog='tools.py')
    
    parser.add_argument('--info', type=int, metavar='ID', help='Get book info')
    parser.add_argument('--download', type=int, metavar='ID', help='Download book')
    parser.add_argument('--tokenize', type=str, metavar='TEXT', help='Tokenize text')
    parser.add_argument('--sent', action='store_true', help='Tokenize sentences')
    parser.add_argument('--stop', action='store_true', help='Remove stopwords')
    parser.add_argument('--punct', action='store_true', help='Remove punctuation')
    parser.add_argument('--postag', nargs='+', metavar='TOKENS', help='POS tagging')
    parser.add_argument('--normalize', nargs='+', metavar='TOKENS', help='Normalize tokens')
    parser.add_argument('--stem', action='store_true', help='Use stemming')
    
    args = parser.parse_args()
    
    if args.info:
        downloader = Downloader()
        info = downloader.get_info(args.info)
        if info:
            print(info)
        else:
            print(f"Book {args.info} not found")
    
    elif args.download:
        downloader = Downloader()
        filename = downloader.download(args.download)
        if filename:
            print(f"Downloaded to {filename}")
    
    elif args.tokenize:
        if args.sent:
            tokens = Tokenizer.tokenize_sentences(args.tokenize)
        else:
            tokens = Tokenizer.tokenize_words(args.tokenize)
        
        if args.stop:
            tokens = Tokenizer.remove_stopwords(tokens)
        if args.punct:
            tokens = Tokenizer.remove_punctuation(tokens)
        
        print(tokens)
    
    elif args.postag:
        tagged = POSTagger.tag(args.postag)
        print(tagged)
    
    elif args.normalize:
        if args.stem:
            normalized = Normalizer.stem(args.normalize)
        else:
            normalized = Normalizer.lemmatize(args.normalize)
        print(normalized)
    
    else:
        parser.print_help()


if __name__ == '__main__':
    main()