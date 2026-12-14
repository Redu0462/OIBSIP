# Weather App (Python)

## Beginner tier (command line)
Run: python weather_app.py

- Enter a city name or a ZIP code (for example 94040,US)
- Fetches live data from the OpenWeatherMap API and parses the JSON response
- Shows temperature in °C and °F, humidity, weather description and wind speed
- Handles errors: place not found, network timeout, no internet, invalid API key
- Rejects empty input

## Advanced tier (GUI)
Run: python weather_gui.py

- tkinter window with a city input, a Get Weather button and a results panel
- Weather icons loaded from OpenWeatherMap (Pillow)
- Forecast for the next 6 hours and the next 5 days
- Celsius / Fahrenheit toggle (wind in m/s or mph)
- Error messages are shown inside the window
- Bonus: My location button detects the city from your IP address using ipinfo.io
- Network requests run in a background thread so the window never freezes

Note: the free OpenWeatherMap plan provides forecasts in 3-hour steps, so "next 6 hours" shows the 3-hour entries inside that window.

## Setup
1. Get a free API key at openweathermap.org
2. Create a file named .env next to the scripts with one line:
       OPENWEATHER_API_KEY=your_key_here
3. Install the libraries:
       pip install -r requirements.txt

## Privacy
The .env file holds the secret key and is excluded from Git.
The My location button sends your IP address to ipinfo.io.
Searches are sent to OpenWeatherMap. Nothing is stored on disk.