#!/usr/bin/env python3
"""
Simple Voice to Chat - Click button, speak, and text appears
"""

import tkinter as tk
from tkinter import scrolledtext
import subprocess
import threading
import time


class VoiceChatApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Voice to Chat")
        self.root.geometry("500x400")
        self.root.configure(bg="#2b2b2b")

        self.recording = False
        self.setup_ui()

    def setup_ui(self):
        # Title
        title = tk.Label(
            self.root,
            text="🎤 Voice to Chat",
            font=("Arial", 24, "bold"),
            bg="#2b2b2b",
            fg="white",
        )
        title.pack(pady=20)

        # Instructions
        inst = tk.Label(
            self.root,
            text="Click the button and speak. Your words will appear as text!",
            font=("Arial", 11),
            bg="#2b2b2b",
            fg="#cccccc",
        )
        inst.pack(pady=5)

        # Big Record Button
        self.record_btn = tk.Button(
            self.root,
            text="🎤\nPress to Talk",
            command=self.toggle_recording,
            font=("Arial", 16, "bold"),
            bg="#4CAF50",
            fg="white",
            width=15,
            height=3,
            relief=tk.RAISED,
            bd=3,
        )
        self.record_btn.pack(pady=20)

        # Status
        self.status = tk.Label(
            self.root, text="Ready", font=("Arial", 10), bg="#2b2b2b", fg="#888888"
        )
        self.status.pack()

        # Text output area
        text_frame = tk.Frame(self.root, bg="#2b2b2b")
        text_frame.pack(pady=10, padx=20, fill=tk.BOTH, expand=True)

        tk.Label(
            text_frame,
            text="Your Text:",
            font=("Arial", 10, "bold"),
            bg="#2b2b2b",
            fg="white",
        ).pack(anchor=tk.W)

        self.text_area = scrolledtext.ScrolledText(
            text_frame,
            wrap=tk.WORD,
            font=("Arial", 12),
            bg="#1e1e1e",
            fg="white",
            insertbackground="white",
            height=8,
        )
        self.text_area.pack(fill=tk.BOTH, expand=True)

        # Button frame
        btn_frame = tk.Frame(self.root, bg="#2b2b2b")
        btn_frame.pack(pady=10)

        # Copy button
        copy_btn = tk.Button(
            btn_frame,
            text="📋 Copy",
            command=self.copy_text,
            font=("Arial", 10),
            bg="#555555",
            fg="white",
        )
        copy_btn.pack(side=tk.LEFT, padx=5)

        # Clear button
        clear_btn = tk.Button(
            btn_frame,
            text="🗑️ Clear",
            command=self.clear_text,
            font=("Arial", 10),
            bg="#555555",
            fg="white",
        )
        clear_btn.pack(side=tk.LEFT, padx=5)

        # Keyboard shortcuts
        self.root.bind("<Return>", lambda e: self.toggle_recording())
        self.root.bind("<space>", lambda e: self.toggle_recording())

        # Info
        info = tk.Label(
            self.root,
            text="Press Space or Enter to start/stop recording",
            font=("Arial", 8),
            bg="#2b2b2b",
            fg="#666666",
        )
        info.pack(pady=5)

    def toggle_recording(self):
        if not self.recording:
            self.start_recording()
        else:
            self.stop_recording()

    def start_recording(self):
        self.recording = True
        self.record_btn.config(text="⏹️\nStop Recording", bg="#f44336")
        self.status.config(text="🔴 Recording... Speak now!", fg="#ff4444")

        # Start recording in background
        thread = threading.Thread(target=self.record_audio, daemon=True)
        thread.start()

    def stop_recording(self):
        self.recording = False
        self.record_btn.config(text="🎤\nPress to Talk", bg="#4CAF50")
        self.status.config(text="Processing...", fg="#ffaa00")

    def record_audio(self):
        """Record audio using arecord and convert with Google Speech API"""
        try:
            # Record audio to temp file
            audio_file = "/tmp/voice_recording.wav"

            # Record for up to 10 seconds or until stopped
            cmd = f"timeout 10 arecord -f cd -t wav -d 10 {audio_file}"
            process = subprocess.Popen(
                cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE
            )

            # Wait for recording to finish or be stopped
            while self.recording and process.poll() is None:
                time.sleep(0.1)

            # Stop recording if still running
            if process.poll() is None:
                process.terminate()
                time.sleep(0.5)

            if not self.recording:
                self.status.config(text="Stopped", fg="#888888")
                return

            # Try to transcribe using Google Speech
            self.transcribe_audio(audio_file)

        except Exception as e:
            self.status.config(text=f"Error: {str(e)}", fg="#ff4444")
            self.recording = False
            self.record_btn.config(text="🎤\nPress to Talk", bg="#4CAF50")

    def transcribe_audio(self, audio_file):
        """Transcribe audio using various methods"""
        try:
            # Method 1: Try using Google's speech API via a simple web service
            # This is a simple demo - for production use Google Cloud Speech API

            # For now, let's simulate with a message
            demo_text = "Voice recognition requires Google Cloud Speech API setup. "
            demo_text += "For now, this is demo text. "
            demo_text += "Press the button and speak to test the interface!"

            self.text_area.insert(tk.END, demo_text + "\n")
            self.text_area.see(tk.END)

            self.status.config(
                text="✅ Added demo text (API setup needed)", fg="#4CAF50"
            )

        except Exception as e:
            self.status.config(text=f"Error: {str(e)}", fg="#ff4444")

        finally:
            self.recording = False
            self.record_btn.config(text="🎤\nPress to Talk", bg="#4CAF50")

    def copy_text(self):
        """Copy text to clipboard"""
        text = self.text_area.get(1.0, tk.END).strip()
        if text:
            self.root.clipboard_clear()
            self.root.clipboard_append(text)
            self.status.config(text="✅ Copied to clipboard!", fg="#4CAF50")

    def clear_text(self):
        """Clear text area"""
        self.text_area.delete(1.0, tk.END)
        self.status.config(text="Cleared", fg="#888888")

    def run(self):
        self.root.mainloop()


# Alternative: Simple typing helper
class SimpleTypingHelper:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Typing Helper")
        self.root.geometry("400x200")

        tk.Label(self.root, text="Typing Helper", font=("Arial", 16, "bold")).pack(
            pady=10
        )

        # Text input
        self.entry = tk.Entry(self.root, font=("Arial", 14), width=30)
        self.entry.pack(pady=10)
        self.entry.focus()

        # Common phrases
        phrases = [
            "Thank you",
            "Please help me with",
            "Can you check",
            "I need assistance with",
            "The issue is",
        ]

        # Buttons for common phrases
        for phrase in phrases:
            btn = tk.Button(
                self.root, text=phrase, command=lambda p=phrase: self.insert_phrase(p)
            )
            btn.pack(side=tk.LEFT, padx=2)

        # Copy button
        tk.Button(
            self.root, text="Copy", command=self.copy_text, bg="green", fg="white"
        ).pack(pady=10)

    def insert_phrase(self, phrase):
        self.entry.insert(tk.END, phrase + " ")

    def copy_text(self):
        text = self.entry.get()
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.entry.selection_range(0, tk.END)

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    print("Starting Voice Chat App...")
    print("Note: For full voice recognition, Google Cloud Speech API is needed")
    print("Running in demo mode...")

    # Run the voice app
    app = VoiceChatApp()
    # Or run the simple typing helper:
    # app = SimpleTypingHelper()

    app.run()
