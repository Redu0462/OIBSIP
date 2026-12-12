import json
import queue
import socket
import threading
import tkinter as tk
from tkinter import ttk

HOST = "127.0.0.1"
PORT = 5001

EMOJI = {
    ":smile:": "😄", ":grin:": "😁", ":laugh:": "😂", ":wink:": "😉",
    ":heart:": "❤️", ":thumbsup:": "👍", ":clap:": "👏", ":fire:": "🔥",
    ":party:": "🎉", ":cry:": "😢", ":thinking:": "🤔", ":cool:": "😎",
    ":wave:": "👋", ":ok:": "👌", ":100:": "💯",
}


def replace_emoji(text):
    for code, char in EMOJI.items():
        text = text.replace(code, char)
    return text


class ChatApp:
    def __init__(self, root):
        self.root = root
        root.title("Chat")
        root.geometry("680x440")
        root.minsize(560, 360)

        self.sock = None
        self.incoming = queue.Queue()     # the network thread drops messages here
        self.username = None
        self.current_room = None
        self.unread = 0

        self.build_login()
        self.build_chat()
        self.show_login()

        root.protocol("WM_DELETE_WINDOW", self.on_close)
        root.bind("<FocusIn>", self.on_focus)
        self.poll()

    # ---------- screens ----------

    def build_login(self):
        self.login_frame = ttk.Frame(self.root, padding=30)
        self.username_var = tk.StringVar()
        self.password_var = tk.StringVar()
        self.login_status = tk.StringVar()

        ttk.Label(self.login_frame, text="Chat", font=("Segoe UI", 20, "bold")).grid(
            row=0, column=0, columnspan=2, pady=(0, 15))
        ttk.Label(self.login_frame, text="Username:").grid(row=1, column=0, sticky="w", pady=3)
        ttk.Entry(self.login_frame, textvariable=self.username_var, width=24).grid(row=1, column=1, pady=3)
        ttk.Label(self.login_frame, text="Password:").grid(row=2, column=0, sticky="w", pady=3)
        password_entry = ttk.Entry(self.login_frame, textvariable=self.password_var, show="*", width=24)
        password_entry.grid(row=2, column=1, pady=3)
        password_entry.bind("<Return>", lambda e: self.authenticate("login"))

        buttons = ttk.Frame(self.login_frame)
        buttons.grid(row=3, column=0, columnspan=2, pady=12)
        ttk.Button(buttons, text="Log in", command=lambda: self.authenticate("login")).pack(side="left", padx=5)
        ttk.Button(buttons, text="Register", command=lambda: self.authenticate("register")).pack(side="left", padx=5)

        ttk.Label(self.login_frame, textvariable=self.login_status,
                  foreground="#c62828", wraplength=280).grid(row=4, column=0, columnspan=2)

    def build_chat(self):
        self.chat_frame = ttk.Frame(self.root, padding=8)
        self.chat_frame.columnconfigure(1, weight=1)
        self.chat_frame.rowconfigure(0, weight=1)

        # left: rooms
        side = ttk.Frame(self.chat_frame)
        side.grid(row=0, column=0, sticky="ns", padx=(0, 8))
        ttk.Label(side, text="Rooms").pack(anchor="w")
        self.room_list = tk.Listbox(side, width=18, exportselection=False)
        self.room_list.pack(fill="y", expand=True)
        self.room_list.bind("<<ListboxSelect>>", self.on_room_pick)
        self.new_room_var = tk.StringVar()
        new_room_entry = ttk.Entry(side, textvariable=self.new_room_var, width=18)
        new_room_entry.pack(pady=(6, 2))
        new_room_entry.bind("<Return>", lambda e: self.join_typed_room())
        ttk.Button(side, text="Create / join", command=self.join_typed_room).pack()
        self.me_label = ttk.Label(side, text="")
        self.me_label.pack(pady=(10, 0))

        # right: messages
        main = ttk.Frame(self.chat_frame)
        main.grid(row=0, column=1, sticky="nsew")
        main.columnconfigure(0, weight=1)
        main.rowconfigure(1, weight=1)

        self.room_title = ttk.Label(main, text="Pick a room", font=("Segoe UI", 12, "bold"))
        self.room_title.grid(row=0, column=0, columnspan=2, sticky="w")

        self.chat_text = tk.Text(main, state="disabled", wrap="word", height=10)
        scroll = ttk.Scrollbar(main, command=self.chat_text.yview)
        self.chat_text.config(yscrollcommand=scroll.set)
        self.chat_text.grid(row=1, column=0, sticky="nsew")
        scroll.grid(row=1, column=1, sticky="ns")
        self.chat_text.tag_config("notice", foreground="gray", font=("Segoe UI", 9, "italic"))
        self.chat_text.tag_config("mine", foreground="#1565c0")
        self.chat_text.tag_config("time", foreground="gray")

        entry_row = ttk.Frame(main)
        entry_row.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(6, 0))
        entry_row.columnconfigure(0, weight=1)
        self.message_var = tk.StringVar()
        self.message_entry = ttk.Entry(entry_row, textvariable=self.message_var)
        self.message_entry.grid(row=0, column=0, sticky="ew")
        self.message_entry.bind("<Return>", lambda e: self.send_message())
        ttk.Button(entry_row, text="Send", command=self.send_message).grid(row=0, column=1, padx=(6, 0))

    def show_login(self):
        self.chat_frame.pack_forget()
        self.login_frame.pack(expand=True)

    def show_chat(self):
        self.login_frame.pack_forget()
        self.chat_frame.pack(fill="both", expand=True)

    # ---------- networking ----------

    def connect(self):
        if self.sock:
            return True
        try:
            sock = socket.create_connection((HOST, PORT), timeout=5)
        except OSError:
            self.login_status.set("Could not connect. Is chat_server.py running?")
            return False
        sock.settimeout(None)
        self.sock = sock
        threading.Thread(target=self.reader_loop, args=(sock,), daemon=True).start()
        return True

    def reader_loop(self, sock):
        """Runs in its own thread. It never touches the window, it only fills the queue."""
        try:
            reader = sock.makefile("r", encoding="utf-8", newline="\n")
            for line in reader:
                try:
                    self.incoming.put(json.loads(line))
                except json.JSONDecodeError:
                    pass
        except (OSError, ValueError):
            pass
        self.incoming.put({"type": "_disconnected"})

    def send(self, obj):
        if not self.sock:
            return
        try:
            self.sock.sendall((json.dumps(obj) + "\n").encode("utf-8"))
        except OSError:
            pass

    def poll(self):
        """Runs on the main thread every 100 ms and handles whatever arrived."""
        self.root.after(100, self.poll)
        try:
            while True:
                self.handle(self.incoming.get_nowait())
        except queue.Empty:
            pass

    # ---------- reacting to the server ----------

    def handle(self, msg):
        kind = msg.get("type")
        if kind == "auth_ok":
            self.username = msg["username"]
            self.me_label.config(text=f"Logged in as\n{self.username}")
            self.password_var.set("")
            self.set_rooms(msg["rooms"])
            self.show_chat()
            self.send({"type": "join", "room": "general"})
        elif kind == "rooms":
            self.set_rooms(msg["rooms"])
        elif kind == "joined":
            self.current_room = msg["room"]
            self.room_title.config(text=f"# {msg['room']}")
            self.clear_chat()
            self.select_room_in_list(msg["room"])
            self.message_entry.focus_set()
        elif kind == "history":
            if msg["room"] == self.current_room:
                for m in msg["messages"]:
                    self.add_message(m["username"], m["text"], m["time"])
        elif kind == "message":
            if msg["room"] == self.current_room:
                self.add_message(msg["username"], msg["text"], msg["time"])
                if msg["username"] != self.username:
                    self.notify()
        elif kind == "notice":
            if msg["room"] == self.current_room:
                self.add_line(msg["text"], "notice")
        elif kind == "error":
            if self.username is None:
                self.login_status.set(msg["text"])
            else:
                self.add_line(msg["text"], "notice")
        elif kind == "_disconnected":
            self.on_disconnected()

    def on_disconnected(self):
        if self.sock is None:
            return
        try:
            self.sock.close()
        except OSError:
            pass
        self.sock = None
        self.username = None
        self.current_room = None
        if not self.login_status.get():
            self.login_status.set("Disconnected from the server.")
        self.show_login()

    # ---------- notifications ----------

    def notify(self):
        """Alert the user if none of this app's windows has focus."""
        if self.root.focus_displayof() is None:
            self.unread += 1
            self.root.title(f"Chat ({self.unread} new)")
            self.root.bell()

    def on_focus(self, event):
        if self.unread:
            self.unread = 0
            self.root.title("Chat")

    # ---------- actions ----------

    def authenticate(self, kind):
        username = self.username_var.get().strip()
        password = self.password_var.get()
        if not username or not password:
            self.login_status.set("Enter a username and a password.")
            return
        self.login_status.set("")
        if self.connect():
            self.send({"type": kind, "username": username, "password": password})

    def on_room_pick(self, event):
        selection = self.room_list.curselection()
        if not selection:
            return
        room = self.room_list.get(selection[0])
        if room != self.current_room:
            self.send({"type": "join", "room": room})

    def join_typed_room(self):
        name = self.new_room_var.get().strip()
        if name:
            self.send({"type": "join", "room": name})
            self.new_room_var.set("")

    def send_message(self):
        text = self.message_var.get().strip()
        if not text or self.current_room is None:
            return
        self.send({"type": "message", "text": text})
        self.message_var.set("")

    # ---------- drawing helpers ----------

    def set_rooms(self, rooms):
        self.room_list.delete(0, tk.END)
        for room in rooms:
            self.room_list.insert(tk.END, room)
        if self.current_room:
            self.select_room_in_list(self.current_room)

    def select_room_in_list(self, room):
        names = self.room_list.get(0, tk.END)
        if room in names:
            self.room_list.selection_clear(0, tk.END)
            self.room_list.selection_set(names.index(room))

    def clear_chat(self):
        self.chat_text.config(state="normal")
        self.chat_text.delete("1.0", tk.END)
        self.chat_text.config(state="disabled")

    def add_line(self, text, tag=None):
        self.chat_text.config(state="normal")
        self.chat_text.insert(tk.END, text + "\n", tag)
        self.chat_text.config(state="disabled")
        self.chat_text.see(tk.END)

    def add_message(self, user, text, time):
        text = replace_emoji(text)
        mine = user == self.username
        self.chat_text.config(state="normal")
        self.chat_text.insert(tk.END, f"[{time}] ", "time")
        self.chat_text.insert(tk.END, f"{user}: ", "mine" if mine else None)
        self.chat_text.insert(tk.END, text + "\n")
        self.chat_text.config(state="disabled")
        self.chat_text.see(tk.END)

    def on_close(self):
        if self.sock:
            try:
                self.sock.close()
            except OSError:
                pass
        self.root.destroy()


def main():
    root = tk.Tk()
    ttk.Style().theme_use("clam")
    ChatApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()