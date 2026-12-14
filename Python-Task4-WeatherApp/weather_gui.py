import io
import os
import queue
import threading
import tkinter as tk
from datetime import datetime, timezone
from pathlib import Path
from tkinter import ttk

import requests
from dotenv import load_dotenv
from PIL import Image, ImageTk

load_dotenv(Path(__file__).with_name(".env"))
API_KEY = os.getenv("OPENWEATHER_API_KEY")

BASE = "https://api.openweathermap.org/data/2.5"
ICON_URL = "https://openweathermap.org/img/wn/{code}@2x.png"
IP_URL = "https://ipinfo.io/json"


# ---------- data layer (no tkinter in here) ----------

class WeatherError(Exception):
    """An error whose message is safe to show to the user."""


def api_get(endpoint, params):
    query = dict(params)
    query.update({"appid": API_KEY, "units": "metric"})
    try:
        response = requests.get(f"{BASE}/{endpoint}", params=query, timeout=10)
    except requests.exceptions.Timeout:
        raise WeatherError("The request timed out. Try again.")
    except requests.exceptions.ConnectionError:
        raise WeatherError("No internet connection.")

    if response.status_code == 200:
        return response.json()
    if response.status_code == 404:
        raise WeatherError("Place not found. Check the spelling.")
    if response.status_code == 401:
        raise WeatherError("Invalid API key. Check your .env file.")
    if response.status_code == 429:
        raise WeatherError("Too many requests. Wait a minute and try again.")
    raise WeatherError(f"Something went wrong (error {response.status_code}).")


def build_params(place):
    """A ZIP lookup if the text has a digit (e.g. 94040,US), otherwise a city name."""
    if any(ch.isdigit() for ch in place):
        return {"zip": place}
    return {"q": place}


def locate_by_ip():
    """Bonus: guess the user's location from their IP address via ipinfo.io."""
    try:
        info = requests.get(IP_URL, timeout=10).json()
        lat, lon = info["loc"].split(",")
    except (requests.exceptions.RequestException, KeyError, ValueError):
        raise WeatherError("Could not detect your location.")
    return {"lat": lat, "lon": lon}


def city_time(timestamp, tz_offset):
    """Convert a UTC timestamp to the searched city's local time."""
    return datetime.fromtimestamp(timestamp + tz_offset, tz=timezone.utc)


def fetch_all(params):
    """Runs in a worker thread. Returns everything the window needs."""
    current = api_get("weather", params)
    forecast = api_get("forecast", params)       # free plan: one entry every 3 hours
    tz = forecast["city"]["timezone"]
    now = current["dt"]

    cur = {
        "city": current.get("name", ""),
        "country": current.get("sys", {}).get("country", ""),
        "temp": current["main"]["temp"],
        "feels": current["main"]["feels_like"],
        "humidity": current["main"]["humidity"],
        "wind": current["wind"]["speed"],
        "weather": current["weather"][0],
    }

    # Next 6 hours
    entries = [e for e in forecast["list"] if now <= e["dt"] <= now + 6 * 3600]
    entries = entries or forecast["list"][:2]
    hourly = [{"time": city_time(e["dt"], tz).strftime("%H:%M"),
               "temp": e["main"]["temp"],
               "weather": e["weather"][0]} for e in entries]

    # Next 5 days: group the 3-hour entries by the city's local date
    today = city_time(now, tz).date()
    days = {}
    for e in forecast["list"]:
        moment = city_time(e["dt"], tz)
        if moment.date() != today:
            days.setdefault(moment.date(), []).append((moment, e))

    daily = []
    for date in sorted(days)[:5]:
        group = days[date]
        midday = min(group, key=lambda pair: abs(pair[0].hour - 12))[1]
        daily.append({"date": date,
                      "min": min(e["main"]["temp"] for _, e in group),
                      "max": max(e["main"]["temp"] for _, e in group),
                      "weather": midday["weather"][0]})

    # Icons: download each distinct one once
    codes = {cur["weather"]["icon"]}
    codes |= {h["weather"]["icon"] for h in hourly}
    codes |= {d["weather"]["icon"] for d in daily}
    icons = {}
    for code in codes:
        try:
            reply = requests.get(ICON_URL.format(code=code), timeout=10)
            if reply.status_code == 200:
                icons[code] = reply.content
        except requests.exceptions.RequestException:
            pass                                 # a missing icon is not fatal

    return {"current": cur, "hourly": hourly, "daily": daily, "icons": icons}


def fmt_temp(celsius, imperial, digits=0):
    if imperial:
        return f"{celsius * 9 / 5 + 32:.{digits}f}°F"
    return f"{celsius:.{digits}f}°C"


def fmt_wind(meters_per_second, imperial):
    if imperial:
        return f"{meters_per_second * 2.237:.1f} mph"
    return f"{meters_per_second:.1f} m/s"


# ---------- the window ----------

class WeatherApp:
    def __init__(self, root):
        self.root = root
        root.title("Weather App")
        root.minsize(620, 520)

        self.imperial = False
        self.busy = False
        self.data = None
        self.photos = {}                  # (icon code, size) -> PhotoImage
        self.results = queue.Queue()      # the worker thread drops results here

        self.build()
        self.poll()

    def build(self):
        top = ttk.Frame(self.root, padding=(12, 12, 12, 4))
        top.pack(fill="x")
        self.city_var = tk.StringVar()
        entry = ttk.Entry(top, textvariable=self.city_var, width=26)
        entry.pack(side="left")
        entry.bind("<Return>", lambda e: self.search())
        entry.focus_set()
        self.search_btn = ttk.Button(top, text="Get Weather", command=self.search)
        self.search_btn.pack(side="left", padx=6)
        self.locate_btn = ttk.Button(top, text="My location", command=self.search_by_ip)
        self.locate_btn.pack(side="left")
        self.unit_btn = ttk.Button(top, text="Switch to °F", command=self.toggle_units)
        self.unit_btn.pack(side="right")

        self.status_var = tk.StringVar()
        self.status_label = ttk.Label(self.root, textvariable=self.status_var, padding=(14, 0))
        self.status_label.pack(fill="x")

        now = ttk.LabelFrame(self.root, text="Now", padding=10)
        now.pack(fill="x", padx=12, pady=6)
        self.now_icon = ttk.Label(now)
        self.now_icon.grid(row=0, column=0, rowspan=3, padx=(0, 12))
        self.now_place = ttk.Label(now, text="", font=("Segoe UI", 13, "bold"))
        self.now_place.grid(row=0, column=1, sticky="w")
        self.now_temp = ttk.Label(now, text="--", font=("Segoe UI", 26, "bold"))
        self.now_temp.grid(row=1, column=1, sticky="w")
        self.now_desc = ttk.Label(now, text="Search for a city or ZIP code to begin")
        self.now_desc.grid(row=2, column=1, sticky="w")
        self.now_details = ttk.Label(now, text="")
        self.now_details.grid(row=3, column=0, columnspan=2, sticky="w", pady=(6, 0))

        hourly = ttk.LabelFrame(self.root, text="Next 6 hours (3-hour steps)", padding=8)
        hourly.pack(fill="x", padx=12, pady=6)
        self.hourly_frame = ttk.Frame(hourly)
        self.hourly_frame.pack(anchor="w")

        daily = ttk.LabelFrame(self.root, text="Next 5 days", padding=8)
        daily.pack(fill="x", padx=12, pady=(6, 12))
        self.daily_frame = ttk.Frame(daily)
        self.daily_frame.pack(anchor="w")

    # ----- actions -----

    def search(self):
        place = self.city_var.get().strip()
        if not place:
            self.show_status("Enter a city name or ZIP code.", error=True)
            return
        self.begin(place)

    def search_by_ip(self):
        self.begin(None)

    def begin(self, place):
        if self.busy:
            return
        if not API_KEY:
            self.show_status("No API key found. Add OPENWEATHER_API_KEY to your .env file.", error=True)
            return
        self.set_busy(True)
        self.show_status("Loading...")
        threading.Thread(target=self.worker, args=(place,), daemon=True).start()

    def worker(self, place):
        """Runs in its own thread. It never touches the window, it only fills the queue."""
        try:
            params = locate_by_ip() if place is None else build_params(place)
            self.results.put(("ok", fetch_all(params)))
        except WeatherError as error:
            self.results.put(("error", str(error)))
        except Exception:
            self.results.put(("error", "Unexpected error. Please try again."))

    def poll(self):
        """Runs on the main thread every 100 ms and handles whatever arrived."""
        self.root.after(100, self.poll)
        try:
            kind, payload = self.results.get_nowait()
        except queue.Empty:
            return
        self.set_busy(False)
        if kind == "error":
            self.show_status(payload, error=True)
            return
        self.data = payload
        self.show_status("")
        if payload["current"]["city"]:
            self.city_var.set(payload["current"]["city"])
        self.render()

    def toggle_units(self):
        self.imperial = not self.imperial
        self.unit_btn.config(text="Switch to °C" if self.imperial else "Switch to °F")
        if self.data:
            self.render()                 # no new API call needed

    # ----- drawing -----

    def set_busy(self, busy):
        self.busy = busy
        state = "disabled" if busy else "normal"
        self.search_btn.config(state=state)
        self.locate_btn.config(state=state)

    def show_status(self, text, error=False):
        self.status_var.set(text)
        self.status_label.config(foreground="#c62828" if error else "gray")

    def get_photo(self, code, size):
        key = (code, size)
        if key not in self.photos:
            raw = self.data["icons"].get(code)
            if raw is None:
                return None
            image = Image.open(io.BytesIO(raw)).convert("RGBA")
            if size != 100:
                image = image.resize((size, size), Image.Resampling.LANCZOS)
            self.photos[key] = ImageTk.PhotoImage(image)
        return self.photos[key]

    def make_card(self, parent, title, icon_code, text):
        card = ttk.Frame(parent, padding=(8, 2))
        card.pack(side="left")
        ttk.Label(card, text=title).pack()
        photo = self.get_photo(icon_code, 50)
        if photo:
            icon = ttk.Label(card, image=photo)
            icon.image = photo            # keep a reference so it is not garbage collected
            icon.pack()
        ttk.Label(card, text=text, font=("Segoe UI", 10, "bold")).pack()

    def render(self):
        data = self.data
        cur = data["current"]
        imp = self.imperial

        photo = self.get_photo(cur["weather"]["icon"], 100)
        self.now_icon.config(image=photo if photo else "")
        self.now_icon.image = photo

        place = cur["city"] + (f", {cur['country']}" if cur["country"] else "")
        self.now_place.config(text=place)
        self.now_temp.config(text=fmt_temp(cur["temp"], imp, 1))
        self.now_desc.config(text=cur["weather"]["description"].title())
        self.now_details.config(
            text=f"Feels like {fmt_temp(cur['feels'], imp)}   |   "
                 f"Humidity {cur['humidity']}%   |   Wind {fmt_wind(cur['wind'], imp)}")

        for frame in (self.hourly_frame, self.daily_frame):
            for child in frame.winfo_children():
                child.destroy()

        for item in data["hourly"]:
            self.make_card(self.hourly_frame, item["time"],
                           item["weather"]["icon"], fmt_temp(item["temp"], imp))

        for item in data["daily"]:
            self.make_card(self.daily_frame, item["date"].strftime("%a %d"),
                           item["weather"]["icon"],
                           f"{fmt_temp(item['max'], imp)} / {fmt_temp(item['min'], imp)}")


def main():
    root = tk.Tk()
    ttk.Style().theme_use("clam")
    WeatherApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()