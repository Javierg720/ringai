#!/usr/bin/env python3
"""
Simple Voice to Text Tool - Speak and get text output
Uses arecord for recording and Groq API for transcription
"""

import os
import subprocess
import tempfile
import time
from pathlib import Path


class VoiceToText:
    def __init__(self):
        self.temp_dir = Path(tempfile.gettempdir())
        self.audio_file = self.temp_dir / "voice_input.wav"
        
    def check_dependencies(self):
        """Check if required tools are available"""
        # Check for arecord
        try:
            subprocess.run(["which", "arecord"], capture_output=True, check=True)
            print("✓ arecord found")
        except subprocess.CalledProcessError:
            print("✗ arecord not found. Install with: sudo apt-get install alsa-utils")
            return False
        
        # Check for ffmpeg
        try:
            subprocess.run(["which", "ffmpeg"], capture_output=True, check=True)
            print("✓ ffmpeg found")
        except subprocess.CalledProcessError:
            print("✗ ffmpeg not found. Install with: sudo apt-get install ffmpeg")
            return False
            
        return True
    
    def record_audio(self, duration=10):
        """Record audio from microphone"""
        print(f"\n🎤 Recording... (speak now, max {duration} seconds)")
        print("Press Ctrl+C to stop early\n")
        
        try:
            # Record audio
            cmd = [
                "arecord",
                "-f", "cd",  # CD quality (16 bit, 44100Hz)
                "-t", "wav",
                "-d", str(duration),
                "-c", "1",  # Mono
                str(self.audio_file)
            ]
            
            subprocess.run(cmd, check=True)
            print(f"✓ Recording saved to {self.audio_file}")
            return True
            
        except KeyboardInterrupt:
            print("\n✓ Recording stopped by user")
            return True
        except subprocess.CalledProcessError as e:
            print(f"✗ Recording failed: {e}")
            return False
    
    def transcribe_with_groq(self, api_key=None):
        """Transcribe audio using Groq's Whisper API"""
        if not api_key:
            # Try to get from environment
            api_key = os.environ.get("GROQ_API_KEY")
        
        if not api_key:
            print("✗ GROQ_API_KEY not found in environment")
            print("  Set it with: export GROQ_API_KEY='your-key-here'")
            return None
        
        try:
            import requests
            
            print("📝 Transcribing with Groq Whisper...")
            
            url = "https://api.groq.com/openai/v1/audio/transcriptions"
            
            with open(self.audio_file, "rb") as audio:
                files = {"file": audio}
                data = {
                    "model": "whisper-large-v3",
                    "response_format": "text"
                }
                headers = {"Authorization": f"Bearer {api_key}"}
                
                response = requests.post(url, files=files, data=data, headers=headers)
                
            if response.status_code == 200:
                text = response.text.strip()
                return text
            else:
                print(f"✗ API error: {response.status_code}")
                print(f"  {response.text}")
                return None
                
        except ImportError:
            print("✗ requests library not found. Install with: pip install requests")
            return None
        except Exception as e:
            print(f"✗ Transcription failed: {e}")
            return None
    
    def cleanup(self):
        """Remove temporary audio file"""
        if self.audio_file.exists():
            self.audio_file.unlink()
            print(f"✓ Clean up: removed {self.audio_file}")


def interactive_mode():
    """Run in interactive mode"""
    print("=" * 50)
    print("🎤 Voice to Text Tool")
    print("=" * 50)
    
    vtt = VoiceToText()
    
    # Check dependencies
    if not vtt.check_dependencies():
        print("\n❌ Missing dependencies. Please install them first.")
        return
    
    # Check for API key
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        print("\n⚠️  GROQ_API_KEY not found")
        print("   Get one at: https://console.groq.com/keys")
        print("   Then set: export GROQ_API_KEY='your-key-here'")
        print("\n   Continuing anyway - you can still record audio...")
    
    print("\n" + "=" * 50)
    print("Commands:")
    print("  r  - Record audio (10 seconds)")
    print("  t  - Transcribe recording")
    print("  q  - Quit")
    print("=" * 50)
    
    recorded = False
    
    while True:
        try:
            cmd = input("\n> ").strip().lower()
            
            if cmd == "q" or cmd == "quit" or cmd == "exit":
                print("👋 Goodbye!")
                vtt.cleanup()
                break
                
            elif cmd == "r" or cmd == "record":
                recorded = vtt.record_audio()
                
            elif cmd == "t" or cmd == "transcribe":
                if not recorded or not vtt.audio_file.exists():
                    print("✗ No recording found. Record first with 'r'")
                else:
                    text = vtt.transcribe_with_groq()
                    if text:
                        print("\n" + "=" * 50)
                        print("📝 Transcribed Text:")
                        print("=" * 50)
                        print(text)
                        print("=" * 50)
                        
            elif cmd == "h" or cmd == "help":
                print("\nCommands:")
                print("  r  - Record audio")
                print("  t  - Transcribe")
                print("  q  - Quit")
                
            elif cmd == "":
                continue
                
            else:
                print(f"Unknown command: {cmd}")
                print("Type 'h' for help")
                
        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
            vtt.cleanup()
            break
        except EOFError:
            print("\n👋 Goodbye!")
            vtt.cleanup()
            break


def quick_record():
    """Quick record and transcribe in one command"""
    vtt = VoiceToText()
    
    if not vtt.check_dependencies():
        return
    
    if vtt.record_audio():
        text = vtt.transcribe_with_groq()
        if text:
            print("\n" + text)
        else:
            print("\n⚠️  Transcription failed. Audio saved at:", vtt.audio_file)
    
    vtt.cleanup()


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--quick":
        quick_record()
    else:
        interactive_mode()
