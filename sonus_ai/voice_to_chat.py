#!/usr/bin/env python3
"""
Voice to Chat - Speak and convert to text for typing
"""

import speech_recognition as sr
import pyperclip
import threading
import tkinter as tk
from tkinter import ttk, scrolledtext
import pyttsx3
import time


class VoiceToChat:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Voice to Chat")
        self.root.geometry("600x400")

        # Initialize speech recognition
        self.recognizer = sr.Recognizer()
        self.microphone = sr.Microphone()

        # Initialize text to speech
        self.engine = pyttsx3.init()
        self.engine.setProperty("rate", 150)

        self.is_listening = False

        # Setup UI
        self.setup_ui()

    def setup_ui(self):
        """Create the user interface"""
        # Title
        title = tk.Label(self.root, text="🎤 Voice to Chat", font=("Arial", 20, "bold"))
        title.pack(pady=10)

        # Instructions
        instructions = tk.Label(
            self.root,
            text="Press 'Start Listening' and speak. Text will be copied to clipboard!",
            font=("Arial", 10),
        )
        instructions.pack()

        # Control buttons frame
        button_frame = tk.Frame(self.root)
        button_frame.pack(pady=10)

        # Start/Stop button
        self.listen_button = tk.Button(
            button_frame,
            text="🎤 Start Listening",
            command=self.toggle_listening,
            bg="green",
            fg="white",
            font=("Arial", 12, "bold"),
            width=20,
            height=2,
        )
        self.listen_button.pack(side=tk.LEFT, padx=5)

        # Clear button
        clear_button = tk.Button(
            button_frame, text="🗑️ Clear", command=self.clear_text, font=("Arial", 10)
        )
        clear_button.pack(side=tk.LEFT, padx=5)

        # Copy button
        copy_button = tk.Button(
            button_frame, text="📋 Copy All", command=self.copy_all, font=("Arial", 10)
        )
        copy_button.pack(side=tk.LEFT, padx=5)

        # Status label
        self.status_label = tk.Label(
            self.root, text="Ready", fg="gray", font=("Arial", 10)
        )
        self.status_label.pack()

        # Text display
        text_frame = tk.Frame(self.root)
        text_frame.pack(pady=10, padx=10, fill=tk.BOTH, expand=True)

        tk.Label(text_frame, text="Transcribed Text:", font=("Arial", 10, "bold")).pack(
            anchor=tk.W
        )

        self.text_display = scrolledtext.ScrolledText(
            text_frame, wrap=tk.WORD, font=("Arial", 12), height=10
        )
        self.text_display.pack(fill=tk.BOTH, expand=True)

        # Keyboard shortcuts
        self.root.bind("<space>", lambda e: self.toggle_listening())
        self.root.bind("<Control-c>", lambda e: self.copy_all())
        self.root.bind("<Control-x>", lambda e: self.clear_text())
        self.root.bind("<Escape>", lambda e: self.stop_listening())

        # Shortcuts info
        shortcuts = tk.Label(
            self.root,
            text="Shortcuts: Space=Listen | Ctrl+C=Copy | Ctrl+X=Clear | Esc=Stop",
            font=("Arial", 8),
            fg="gray",
        )
        shortcuts.pack(pady=5)

    def toggle_listening(self):
        """Start or stop listening"""
        if self.is_listening:
            self.stop_listening()
        else:
            self.start_listening()

    def start_listening(self):
        """Start listening to microphone"""
        if not self.is_listening:
            self.is_listening = True
            self.listen_button.config(text="⏹️ Stop Listening", bg="red")
            self.status_label.config(text="🔴 Listening...", fg="red")

            # Start listening in a separate thread
            thread = threading.Thread(target=self.listen_continuous, daemon=True)
            thread.start()

    def stop_listening(self):
        """Stop listening"""
        self.is_listening = False
        self.listen_button.config(text="🎤 Start Listening", bg="green")
        self.status_label.config(text="Stopped", fg="gray")

    def listen_continuous(self):
        """Continuously listen for speech"""
        with self.microphone as source:
            # Adjust for ambient noise
            self.status_label.config(text="Adjusting for noise...")
            self.recognizer.adjust_for_ambient_noise(source, duration=1)
            self.status_label.config(text="🔴 Listening...", fg="red")

            while self.is_listening:
                try:
                    # Listen for speech with timeout
                    audio = self.recognizer.listen(
                        source, timeout=1, phrase_time_limit=10
                    )

                    # Start recognition in separate thread
                    thread = threading.Thread(
                        target=self.process_audio, args=(audio,), daemon=True
                    )
                    thread.start()

                except sr.WaitTimeoutError:
                    continue
                except Exception as e:
                    print(f"Error: {e}")
                    self.status_label.config(text=f"Error: {str(e)}", fg="red")

    def process_audio(self, audio):
        """Process captured audio"""
        try:
            self.status_label.config(text="Processing...", fg="blue")

            # Try Google Speech Recognition (free, no API key needed)
            text = self.recognizer.recognize_google(audio)

            # Add to text display
            self.text_display.insert(tk.END, text + " ")
            self.text_display.see(tk.END)

            # Auto copy to clipboard
            current_text = self.text_display.get(1.0, tk.END).strip()
            pyperclip.copy(current_text)

            self.status_label.config(text="✅ Copied to clipboard!", fg="green")

            # Reset status after 2 seconds
            self.root.after(
                2000,
                lambda: self.status_label.config(text="🔴 Listening...", fg="red")
                if self.is_listening
                else None,
            )

        except sr.UnknownValueError:
            self.status_label.config(text="Could not understand audio", fg="orange")
        except sr.RequestError as e:
            self.status_label.config(text=f"Error: {e}", fg="red")

    def clear_text(self):
        """Clear the text display"""
        self.text_display.delete(1.0, tk.END)
        self.status_label.config(text="Cleared", fg="gray")

    def copy_all(self):
        """Copy all text to clipboard"""
        text = self.text_display.get(1.0, tk.END).strip()
        if text:
            pyperclip.copy(text)
            self.status_label.config(text="✅ All text copied!", fg="green")
        else:
            self.status_label.config(text="No text to copy", fg="orange")

    def run(self):
        """Start the application"""
        self.root.mainloop()


def main():
    # Install required packages if needed
    import subprocess
    import sys

    required = ["speechrecognition", "pyaudio", "pyperclip", "pyttsx3"]

    for package in required:
        try:
            __import__(package.replace("-", "_"))
        except ImportError:
            print(f"Installing {package}...")
            subprocess.check_call([sys.executable, "-m", "pip", "install", package])

    # Run the app
    app = VoiceToChat()
    app.run()


if __name__ == "__main__":
    main()
