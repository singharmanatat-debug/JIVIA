import os
import time
import io
import wave
import numpy as np
import sounddevice as sd
import speech_recognition as sr

BRIDGE_FILE = os.path.join(os.path.expanduser("~"), ".jivia_speech_bridge.txt")
SAMPLE_RATE = 16000  # 16kHz audio standard for Google Speech API
DURATION = 5          # Record in 5-second chunks

def record_audio_to_wav_bytes(duration=5, samplerate=16000):
    """Records microphone audio using sounddevice and returns WAV byte data."""
    audio_data = sd.rec(int(duration * samplerate), samplerate=samplerate, channels=1, dtype='int16')
    sd.wait()  # Wait until recording finishes
    
    # Save raw audio arrays into an in-memory WAV file
    wav_buffer = io.BytesIO()
    with wave.open(wav_buffer, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(samplerate)
        wf.writeframes(audio_data.tobytes())
    
    wav_buffer.seek(0)
    return wav_buffer

def listen_loop():
    recognizer = sr.Recognizer()
    print("Voice Bridge Listener Active (using SoundDevice)...")
    
    while True:
        try:
            # 1. Record audio via sounddevice (No PyAudio required)
            wav_bytes = record_audio_to_wav_bytes(duration=DURATION, samplerate=SAMPLE_RATE)
            
            # 2. Convert recorded bytes into SpeechRecognition AudioData
            with sr.AudioFile(wav_bytes) as source:
                audio = recognizer.record(source)
            
            # 3. Transcribe audio using Google Web API
            text = recognizer.recognize_google(audio)
            if text:
                print(f"Heard: {text}")
                with open(BRIDGE_FILE, "w", encoding="utf-8") as f:
                    f.write(text.strip())
                    
        except sr.UnknownValueError:
            # Silent fallback when no speech is detected in the 5s window
            continue
        except Exception as e:
            time.sleep(1)

if __name__ == "__main__":
    listen_loop()