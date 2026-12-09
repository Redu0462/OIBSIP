def get_positive_number(prompt):
    """Keep asking until the user enters a number greater than zero."""
    while True:
        try:
            value = float(input(prompt))
        except ValueError:
            print("Please enter a number, for example 70 or 1.75.")
            continue
        if value <= 0:
            print("The value must be greater than zero.")
            continue
        return value


def calculate_bmi(weight_kg, height_m):
    pass  # your turn


def classify_bmi(bmi):70
    pass  # your turn


def main():
    print("=== BMI Calculator ===")
    weight = get_positive_number("Weight in kg: ")
    height = get_positive_number("Height in meters (e.g. 1.75): ")

    bmi = calculate_bmi(weight, height)
    category = classify_bmi(bmi)

    print(f"Your BMI is {bmi:.2f} ({category})")


if __name__ == "__main__":
    main()