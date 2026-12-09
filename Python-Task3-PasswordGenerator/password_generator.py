import random
import string

MAX_ATTEMPTS = 5
MIN_LENGTH = 8
MIN_TYPES = 2

CHAR_SETS = {
    "uppercase letters": string.ascii_uppercase,
    "lowercase letters": string.ascii_lowercase,
    "numbers": string.digits,
    "symbols": string.punctuation,
}


def get_length():
    """Ask for the length. Return an int, or None if all attempts fail."""
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            length = int(input(f"Password length (min {MIN_LENGTH}) [try {attempt}/{MAX_ATTEMPTS}]: "))
        except ValueError:
            print("Please enter a whole number.")
            continue
        if length < MIN_LENGTH:
            print(f"Length must be at least {MIN_LENGTH}.")
            continue
        return length
    return None


def get_char_types():
    """Ask y/n for each type. Return a list of chosen character sets, or None."""
    for attempt in range(1, MAX_ATTEMPTS + 1):
        chosen = []
        print(f"\nChoose character types [try {attempt}/{MAX_ATTEMPTS}]:")
        for name, chars in CHAR_SETS.items():
            answer = input(f"Include {name}? (y/n): ").strip().lower()
            if answer == "y":
                chosen.append(chars)
        if len(chosen) >= MIN_TYPES:
            return chosen
        print(f"Please select at least {MIN_TYPES} types.")
    return None


def generate_password(length, chosen_sets):
    """Guarantee one character from each chosen type, fill the rest, shuffle."""
    password = [random.choice(chars) for chars in chosen_sets]
    pool = "".join(chosen_sets)
    password += random.choices(pool, k=length - len(password))
    random.shuffle(password)
    return "".join(password)


def main():
    while True:
        length = get_length()
        if length is None:
            print("Too many invalid attempts. Exiting.")
            return

        chosen_sets = get_char_types()
        if chosen_sets is None:
            print("Too many invalid attempts. Exiting.")
            return

        print("\nYour password:", generate_password(length, chosen_sets))

        if input("\nGenerate another? (y/n): ").strip().lower() != "y":
            print("Goodbye!")
            break


if __name__ == "__main__":
    main()