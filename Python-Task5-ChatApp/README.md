# Chat Application (Python)

## Beginner tier
A command-line chat for two or more users, using sockets and threading, running on localhost.

Run (in separate terminals):
    python server.py
    python client.py

Features:
- Server listens for client connections; each client is handled in its own thread
- Real-time messages between connected clients with timestamps, e.g. [14:35] Alice: Hello
- Join and leave notices when someone connects or disconnects
- Friendly message if the server is not running
- Type /quit to leave

## Data
Messages are relayed live and are not stored or encrypted.