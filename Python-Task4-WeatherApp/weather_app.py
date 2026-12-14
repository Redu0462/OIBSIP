import os
import requests
from dotenv import load_dotenv

load_dotenv()                              # reads the .env file
API_KEY = os.getenv("OPENWEATHER_API_KEY")
URL = "https://api.openweathermap.org/data/2.5/weather"


def get_weather(city):
    """Return the weather data as a dict, or None if something went wrong."""
    params = {"q": city, "appid": API_KEY, "units": "metric"}
    try:
        response = requests.get(URL, params=params, timeout=10)
    except requests.exceptions.Timeout:
        print("The request timed out. Try again.")
        return None
    
    except requests.exceptions.ConnectionError:
        print("No internet connection.")
        return None

    if response.status_code == 200:
        return response.json()
    elif response.status_code == 404:
        print(f"City '{city}' not found.")
    elif response.status_code == 401:
        print("Invalid API key. Check your .env file.")
    else:
        print(f"Something went wrong (error {response.status_code}).")
    return None


def show_weather(data):
    print(f"Current weather in {data['name']}:")
    print(f"Temperature: {data['main']['temp']}°C")
    print(f"Description: {data['weather'][0]['description'].title()}")


def main():
    city = input("Enter a city name: ").strip()
    if not city:
        print("City name can't be empty.")
        return
    data = get_weather(city)
    if data:
        show_weather(data)


if __name__ == "__main__":
    main()
    