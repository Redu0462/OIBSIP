# Chat Application (Python)

## Beginner tier
A command-line chat for two or more users, using sockets and threading, on localhost.

Run (in separate terminals):
    python server.py
    python client.py

Features: timestamped messages, join and leave notices, friendly error if the server is down, /quit to leave.

## Advanced tier
A GUI chat with accounts, rooms and message history.

Run:
    python chat_server.py        (one terminal)
    python chat_gui.py           (one terminal per user)

Features:
- tkinter GUI with a login and registration screen
- Accounts stored in SQLite with salted PBKDF2 password hashes
- Multiple named rooms: create or join from the room list
- Message history: the last 50 messages of a room load when you join
- In-app notification (title counter and beep) for new messages when the window is not focused
- Emoji shortcodes such as :smile: and :heart: are shown as emoji
- Login attempts are limited to 5 failures per connection

## Security and data transparency
- Passwords are never stored in plain text. Each is stored as a salted PBKDF2-SHA256 hash.
- Messages are stored in plain text in the server's local chat.db file, together with the username, room and time. Anyone with access to the server or that file can read them.
- Network traffic is NOT encrypted. The server uses plain TCP without TLS, so the password and messages travel unencrypted. This is acceptable on localhost only. On a real network it would need TLS.
- There is no end-to-end encryption. The server can read every message.
- The chat.db file is excluded from Git.
- Limits: failed logins are counted per connection only, so an attacker could reconnect and keep guessing.