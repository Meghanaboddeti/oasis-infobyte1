# task1.py - Advanced Voice Assistant (Corrected Version)

import asyncio
import sys
import json
from datetime import datetime, timedelta

# -------------------------------
# Dependency Check
# -------------------------------
try:
    import apscheduler
    from apscheduler.schedulers.background import BackgroundScheduler
    from apscheduler.jobstores.sqlalchemy import SQLAlchemyJobStore
    import fastapi
    import uvicorn
    import requests
    import wikipedia
    import pydantic
    import pyttsx3
    import speech_recognition as sr
except ModuleNotFoundError as e:
    print(f"Missing dependency: {e.name}. Please install it via pip.")
    sys.exit(1)

# -------------------------------
# Configuration
# -------------------------------
try:
    with open("config.json") as f:
        CONFIG = json.load(f)
except FileNotFoundError:
    print("config.json not found. Please create it with your API keys and email credentials.")
    sys.exit(1)

# -------------------------------
# Scheduler Setup (Persistent)
# -------------------------------
jobstores = {
    'default': SQLAlchemyJobStore(url='sqlite:///jobs.sqlite')
}
scheduler = BackgroundScheduler(jobstores=jobstores)
scheduler.start()

# -------------------------------
# Helper Functions
# -------------------------------
def speak(text):
    engine = pyttsx3.init()
    engine.say(text)
    engine.runAndWait()
    print(f"Assistant: {text}")

# -------------------------------
# Reminder Functions
# -------------------------------
def reminder_action(name):
    speak(f"Reminder: {name}")

def set_reminder(reminder_text, minutes=1):
    run_time = datetime.now() + timedelta(minutes=minutes)
    job = scheduler.add_job(reminder_action, 'date', run_date=run_time, args=[reminder_text], name=reminder_text)
    speak(f"Reminder set: {reminder_text} in {minutes} minute(s)")

def list_reminders():
    jobs = scheduler.get_jobs()
    if not jobs:
        speak("No active reminders")
    else:
        for i, job in enumerate(jobs, 1):
            speak(f"{i}. {job.name} – next run at {job.next_run_time}")

def cancel_reminder(index):
    jobs = scheduler.get_jobs()
    if 0 <= index-1 < len(jobs):
        job = jobs[index-1]
        job.remove()
        speak(f"Reminder canceled: {job.name}")
    else:
        speak("Invalid reminder index")

# -------------------------------
# Weather Function
# -------------------------------
def get_weather(city):
    api_key = CONFIG.get("OPENWEATHERMAP", {}).get("OWM_API_KEY")
    if not api_key:
        speak("Weather API key is not configured. Please set OWM_API_KEY in config.json.")
        return
    url = f"https://api.openweathermap.org/data/2.5/weather?q={city}&appid={api_key}&units=metric"
    try:
        r = requests.get(url)
        r.raise_for_status()
        data = r.json()
        desc = data['weather'][0]['description']
        temp = data['main']['temp']
        humidity = data['main']['humidity']
        wind = data['wind']['speed']
        speak(f"The current weather in {city} is {temp}°C, {desc}, humidity {humidity}%, wind speed {wind} km/h.")
    except requests.exceptions.HTTPError as e:
        speak(f"Could not fetch weather right now. ({e})")

# -------------------------------
# General Knowledge
# -------------------------------
def general_qa(query):
    try:
        summary = wikipedia.summary(query, sentences=2)
        speak(summary)
    except Exception as e:
        speak("Sorry, I couldn't find information on that topic.")

# -------------------------------
# Voice / Text Modes
# -------------------------------
async def run_voice_assistant():
    r = sr.Recognizer()
    with sr.Microphone() as source:
        speak("Listening...")
        audio = r.listen(source)
    try:
        query = r.recognize_google(audio)
        await run_text_assistant(query)
    except Exception as e:
        speak("Sorry, I could not understand your voice.")

async def run_text_assistant(query):
    query = query.lower()
    if "reminder" in query:
        if "set" in query:
            # Example: "set a reminder to drink water in 1 minute"
            words = query.split()
            if "in" in words:
                mins = int(words[words.index("in")+1])
            else:
                mins = 1
            text = query.split("to")[-1].replace("in", "").strip()
            set_reminder(text, mins)
        elif "list" in query:
            list_reminders()
        elif "cancel" in query:
            # Example: "cancel reminder 1"
            try:
                idx = int(query.split()[-1])
                cancel_reminder(idx)
            except:
                speak("Invalid reminder index")
    elif "weather" in query:
        # Example: "what's the weather in Hyderabad?"
        city = query.split("in")[-1].strip()
        get_weather(city)
    elif "who" in query or "what" in query:
        general_qa(query)
    else:
        speak("Sorry, I did not understand that command.")

# -------------------------------
# Main
# -------------------------------
if __name__ == "__main__":
    if "--voice" in sys.argv:
        asyncio.run(run_voice_assistant())
    elif "--text" in sys.argv:
        idx = sys.argv.index("--text")
        query = sys.argv[idx+1]
        asyncio.run(run_text_assistant(query))
    else:
        speak("Run with --voice for microphone mode, or --text 'your command'.")
        speak("To serve the API: uvicorn task1:app --reload")
