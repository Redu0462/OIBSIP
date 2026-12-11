import socket
import threading

HOST = "127.0.0.1"
PORT = 5000

server_closed = threading.Event()    # set when the server goes away


def receive_loop(sock):
    """Print everything the server sends. Stop when the connection closes."""
    try:
        while True:
            data = sock.recv(1024)
            if not data:             # empty bytes = server closed the connection
                print("\nServer closed the connection. Press Enter to exit.")
                break
            print(data.decode("utf-8"), end="")
    except OSError:
        pass                         # socket was closed because we quit
    finally:
        server_closed.set()


def main():
    name = input("Your name: ").strip() or "Anonymous"

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.connect((HOST, PORT))
    except ConnectionRefusedError:
        print("Could not connect. Is the server running?")
        return

    sock.sendall(name.encode("utf-8"))
    threading.Thread(target=receive_loop, args=(sock,), daemon=True).start()

    print("Connected. Type a message and press Enter. Type /quit to leave.")
    try:
        while True:
            text = input()
            if text.lower() == "/quit" or server_closed.is_set():
                break
            if text:
                sock.sendall(text.encode("utf-8"))
    except (KeyboardInterrupt, EOFError, OSError):
        pass
    finally:
        sock.close()


if __name__ == "__main__":
    main()