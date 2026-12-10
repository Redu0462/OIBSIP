# BMI Calculator (Python)

## Beginner tier (command line)
Run: python bmi_calculator.py

Asks for weight (kg) and height (m), calculates BMI, and shows the category
(Underweight, Normal, Overweight, Obese). Rejects non-numeric and negative input.

## Advanced tier (GUI)
Run: python bmi_gui.py

- tkinter window with labeled inputs and a Calculate button
- Colour-coded result and a BMI scale bar with a marker
- Multiple named users, records saved in a local SQLite database
- Line chart of a user's BMI trend over time (matplotlib)
- Error messages for invalid input and database failures

## Data
Records are stored locally in bmi_records.db and are not uploaded anywhere.
The database file is excluded from Git.

## Setup
pip install -r requirements.txt