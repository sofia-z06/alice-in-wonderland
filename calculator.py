#!/usr/bin/env python3
import argparse
import sys

def create_parser():
    # On crée le parser principal avec une description affichée dans le --help
    parser = argparse.ArgumentParser(
        description="Une calculatrice simple en ligne de commande."
    )
    # L'utilisateur DOIT choisir exactement UNE opération parmi les quatre.
    group = parser.add_mutually_exclusive_group(required=True)

    # action="store_true" : si le flag est présent → stocke True, sinon False.
    # Pas besoin de valeur après le flag, c'est juste un interrupteur on/off.
    group.add_argument("--add", action="store_true", help="Addition")
    group.add_argument("--sub", action="store_true", help="Soustraction")
    group.add_argument("--mul", action="store_true", help="Multiplication")
    group.add_argument("--div", action="store_true", help="Division")

    parser.add_argument("--float", action="store_true", help="Division flottante")
    parser.add_argument("--int",   action="store_true", help="Division entière")

    # nargs="+" : accepte un ou plusieurs arguments, stockés dans une liste.
    # On validera nous-mêmes qu'il y en a exactement 2.
    parser.add_argument("numbers", nargs="+", help="Deux nombres sur lesquels opérer")

    return parser


def parse_numbers(raw):
    if len(raw) != 2:
        print("Error: You must provide exactly two numbers.")
        sys.exit(1)

    numbers = []
    for value in raw:
        try:
            # Tente de convertir chaque string en float
            numbers.append(float(value))
        except ValueError:
            print(f"Error: '{value}' is not a valid number.")
            sys.exit(1)

    return numbers[0], numbers[1]


def compute(args, a, b):

    if args.add:
        print(f"{a} + {b} = {a + b}")

    elif args.sub:
        print(f"{a} - {b} = {a - b}")

    elif args.mul:
        # Le symbole de multiplication est × (pas x)
        print(f"{a} \u00d7 {b} = {a * b}")

    elif args.div:
        # Vérifie la division par zéro
        if b == 0:
            print("Error: Division by zero is not allowed.")
            sys.exit(1)

        # Les deux flags --int et --float sont fournis → avertissement, on utilise float
        if args.int and args.float:
            print("Warning: Both --int and --float provided. Using float division by default.")
            print(f"{a} / {b} = {a / b}")

        # Uniquement --int → division entière
        elif args.int:
            print(f"{a} // {b} = {int(a // b)}")

        # Uniquement --float OU aucun des deux → division flottante
        else:
            if not args.float:
                print("Info: No division mode specified. Using float division by default.")
            print(f"{a} / {b} = {a / b}")


def main():
    parser = create_parser()

    # parse_args() lit sys.argv (l'entrée du terminal) et retourne un objet Namespace.
    args = parser.parse_args()

    # Convertit et valide les nombres
    a, b = parse_numbers(args.numbers)

    # Lance l'opération
    compute(args, a, b)

if __name__ == "__main__":
    main()