import json
import socket
import sqlite3
import threading
from datetime import datetime

import chat_db

HOST = "127.0.0.1"
PORT = 5001
MAX_TEXT = 500
MAX_LOGIN_FAILURES = 5

clients = set()
clients_lock = threading.Lock()


class Client:
    """Everything the server knows about one connection."""

    def __init__(self, conn):
        self.conn = conn
        self.username = None       # None until logged in
        self.room = None
        self.failures = 0
        self.send_lock = threading.Lock()

    def send(self, obj):
        data = (json.dumps(obj) + "\n").encode("utf-8")
        try:
            with self.send_lock:
                self.conn.sendall(data)
        except OSError:
            pass

    def disconnect(self):
        try:
            self.conn.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass


def broadcast_room(room, obj):
    with clients_lock:
        targets = [c for c in clients if c.room == room]
    for c in targets:
        c.send(obj)


def broadcast_all(obj):
    with clients_lock:
        targets = [c for c in clients if c.username]
    for c in targets:
        c.send(obj)


def find_room(name):
    """Return the room's stored name (case-insensitive match), or None."""
    for room in chat_db.get_rooms():
        if room.lower() == name.lower():
            return room
    return None


def leave_room(client):
    room, client.room = client.room, None
    if room and client.username:
        broadcast_room(room, {"type": "notice", "room": room,
                              "text": f"{client.username} left {room}"})


def handle_auth(client, kind, req):
    if client.username is not None:
        client.send({"type": "error", "text": "You are already logged in."})
        return

    username = str(req.get("username", "")).strip()
    password = str(req.get("password", ""))

    if kind == "register":
        ok, reason = chat_db.register_user(username, password)
        if not ok:
            client.send({"type": "error", "text": reason})
            return
    elif not chat_db.verify_user(username, password):
        client.failures += 1
        if client.failures >= MAX_LOGIN_FAILURES:
            client.send({"type": "error", "text": "Too many failed attempts. Disconnecting."})
            client.disconnect()
        else:
            client.send({"type": "error", "text": "Wrong username or password."})
        return

    name = chat_db.canonical_username(username)
    with clients_lock:
        taken = any(c.username and c.username.lower() == name.lower() for c in clients)
        if not taken:
            client.username = name
    if taken:
        client.send({"type": "error", "text": "That user is already logged in."})
        return
    client.send({"type": "auth_ok", "username": name, "rooms": chat_db.get_rooms()})


def handle_join(client, req):
    name = str(req.get("room", "")).strip()
    room = find_room(name)
    created = False
    if room is None:
        ok, result = chat_db.create_room(name)
        if not ok:
            client.send({"type": "error", "text": result})
            return
        room, created = result, True

    if room == client.room:
        return
    leave_room(client)
    client.room = room

    history = [{"username": u, "text": t, "time": s[-5:]}
               for u, t, s in chat_db.get_history(room)]
    client.send({"type": "joined", "room": room})
    client.send({"type": "history", "room": room, "messages": history})
    broadcast_room(room, {"type": "notice", "room": room,
                          "text": f"{client.username} joined {room}"})
    if created:
        broadcast_all({"type": "rooms", "rooms": chat_db.get_rooms()})


def handle_message(client, req):
    if client.room is None:
        client.send({"type": "error", "text": "Join a room first."})
        return
    text = str(req.get("text", "")).strip()[:MAX_TEXT]
    if not text:
        return
    chat_db.save_message(client.room, client.username, text)
    broadcast_room(client.room, {
        "type": "message",
        "room": client.room,
        "username": client.username,     # from the login, never from the client's request
        "text": text,
        "time": datetime.now().strftime("%H:%M"),
    })


def handle_request(client, req):
    if not isinstance(req, dict):
        return
    kind = req.get("type")

    if kind in ("register", "login"):
        handle_auth(client, kind, req)
        return
    if client.username is None:
        client.send({"type": "error", "text": "Please log in first."})
        return

    if kind == "join":
        handle_join(client, req)
    elif kind == "message":
        handle_message(client, req)
    elif kind == "rooms":
        client.send({"type": "rooms", "rooms": chat_db.get_rooms()})


def handle_client(conn):
    """Runs in its own thread, one per connection."""
    client = Client(conn)
    with clients_lock:
        clients.add(client)
    try:
        reader = conn.makefile("r", encoding="utf-8", newline="\n")
        for line in reader:
            try:
                request = json.loads(line)
            except json.JSONDecodeError:
                client.send({"type": "error", "text": "Bad message format."})
                continue
            try:
                handle_request(client, request)
            except sqlite3.Error:
                client.send({"type": "error", "text": "Server database error."})
    except (OSError, ValueError):
        pass
    finally:
        leave_room(client)
        with clients_lock:
            clients.discard(client)
        conn.close()


def main():
    chat_db.init_db()
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen()
    server.settimeout(1.0)
    print(f"Chat server listening on {HOST}:{PORT} (Ctrl+C to stop)")

    try:
        while True:
            try:
                conn, addr = server.accept()
            except TimeoutError:
                continue
            conn.settimeout(None)
            threading.Thread(target=handle_client, args=(conn,), daemon=True).start()
    except KeyboardInterrupt:
        print("\nServer stopped.")
    finally:
        server.close()


if __name__ == "__main__":
    main()