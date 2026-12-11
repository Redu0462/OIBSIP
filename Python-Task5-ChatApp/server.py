import socket
import threading
from datetime import datetime

HOST = "127.0.0.1"   # localhost: this computer only
PORT = 5000

clients = {}                 # connection -> username
lock = threading.Lock()      # protects `clients` from being changed by two threads at once


def timestamp():
    return datetime.now().strftime("%H:%M")


def broadcast(message, sender=None):
    """Send `message` to every connected client except `sender` (if given)."""
    with lock:
        targets = [conn for conn in clients if conn is not sender]
    for conn in targets:
        try:
            conn.sendall((message + "\n").encode("utf-8"))
        except OSError:
            pass    # that client just disconnected; its own thread will clean up

def handle_client(conn):
    """Runs in its own thread, one per connected client."""
    try:
        name = conn.recv(1024).decode("utf-8").strip() or "Anonymous"
        with lock:
            clients[conn] = name
        broadcast(f"*** {name} joined the chat ***", sender=conn)

        while True:
            data = conn.recv(1024)
            if not data:                 # empty bytes = the client disconnected
                break
            text = data.decode("utf-8").strip()
            print(f"server got: {text}")
            broadcast(f"[{timestamp()}] {name}: {text}")
    except ConnectionError:
        pass
    finally:
        with lock:
            name = clients.pop(conn, "Someone")
        conn.close()
        broadcast(f"*** {name} left the chat ***")


def main():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen()
    server.settimeout(1.0)    # lets Ctrl+C work on Windows
    print(f"Server listening on {HOST}:{PORT} (Ctrl+C to stop)")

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
    