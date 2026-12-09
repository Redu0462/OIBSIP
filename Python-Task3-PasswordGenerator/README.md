## Advanced tier (GUI)
Run: python password_generator_gui.py

- Length spinbox and character-type checkboxes
- Uses the secrets module (cryptographically secure)
- Strength indicator (Weak / Medium / Strong)
- Password copied to the clipboard automatically
- Option to exclude ambiguous characters (0 O 1 l I)
- Shows the last 5 passwords of the current session

## Privacy and security
Passwords are generated locally and shown only in the window. They are
copied to the clipboard but never saved to a file or sent anywhere.
History exists in memory only and disappears when the app closes.