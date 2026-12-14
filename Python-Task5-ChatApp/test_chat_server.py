import json
import random
import socket
import threading
import time

HOST, PORT = "127.0.0.1", 5001


def connect(label):
    sock = socket.create_connection((HOST, PORT))
    reader = sock.makefile("r", encoding="utf-8")

    def listen():
        for line in reader:
            print(f"[{label}] {line.strip()}")

    threading.Thread(target=listen, daemon=True).start()
    return sock


def send(sock, obj):
    sock.sendall((json.dumps(obj) + "\n").encode("utf-8"))
    time.sleep(0.4)


n = random.randint(100, 999)
a, b, c = connect("A"), connect("B"), connect("C")

send(a, {"type": "register", "username": f"alice{n}", "password": "secret1"})
send(b, {"type": "register", "username": f"bobby{n}", "password": "secret2"})
send(a, {"type": "join", "room": "general"})
send(a, {"type": "message", "text": "hello from alice"})
send(b, {"type": "join", "room": "general"})       # B should get A's message as history
send(b, {"type": "message", "text": "hi alice"})
send(c, {"type": "message", "text": "sneaky"})     # not logged in -> error
send(c, {"type": "login", "username": "nobody", "password": "x"})   # -> wrong username or password
time.sleep(0.5)