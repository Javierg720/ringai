"""
Voicemail Detector for NeuralSync

Provides Answering Machine Detection (AMD) using audio analysis:
- Real-time detection of human vs machine
- Beep detection for voicemail systems
- Custom voicemail drop via Piper TTS
- Fast detection targeting <2 seconds

Author: NeuralSync Team
"""

import numpy as np
import subprocess
import tempfile
import os
from typing import Literal, Optional
from dataclasses import dataclass, field
from collections import deque
import time


@dataclass
class AudioMetrics:
    """Metrics for audio analysis"""
    total_duration: float = 0.0
    speech_duration: float = 0.0
    silence_duration: float = 0.0
    pause_count: int = 0
    longest_speech_segment: float = 0.0
    beep_detected: bool = False
    energy_variance: float = 0.0


@dataclass
class DetectionConfig:
    """Configuration for voicemail detection"""
    # Timing thresholds
    long_greeting_threshold: float = 4.0  # seconds
    min_pause_duration: float = 0.3  # seconds
    max_human_greeting: float = 2.5  # seconds

    # Audio analysis
    sample_rate: int = 8000  # typical phone quality
    silence_threshold: float = 0.02  # energy threshold for silence
    beep_freq_min: int = 400  # Hz
    beep_freq_max: int = 1000  # Hz
    beep_duration_min: float = 0.2  # seconds
    beep_duration_max: float = 1.0  # seconds

    # Detection parameters
    analysis_window: float = 0.1  # seconds per chunk analysis
    max_analysis_time: float = 5.0  # max time before giving up
    confidence_threshold: float = 0.7  # confidence for detection

    # Piper TTS settings
    piper_path: str = "/usr/local/bin/piper"
    default_voice: str = "en_US-lessac-medium"


class VoicemailDetector:
    """
    Answering Machine Detection (AMD) using audio analysis

    Detects whether a call was answered by a human or voicemail system
    through real-time audio analysis and pattern recognition.
    """

    def __init__(self, config: Optional[DetectionConfig] = None):
        """
        Initialize the voicemail detector

        Args:
            config: Optional detection configuration
        """
        self.config = config or DetectionConfig()
        self.metrics = AudioMetrics()
        self.audio_buffer = deque(maxlen=100)  # Keep recent chunks
        self.start_time = None
        self.current_segment_duration = 0.0
        self.is_speech = False
        self.beep_candidates = []

    def reset(self):
        """Reset detector state for new call"""
        self.metrics = AudioMetrics()
        self.audio_buffer.clear()
        self.start_time = None
        self.current_segment_duration = 0.0
        self.is_speech = False
        self.beep_candidates = []

    def analyze_audio(self, audio_chunk: bytes) -> Literal["human", "machine", "unknown"]:
        """
        Analyze audio chunk to determine if speaker is human or machine

        Args:
            audio_chunk: Raw audio bytes (PCM format expected)

        Returns:
            "human" if likely a person, "machine" if voicemail, "unknown" if unclear
        """
        if self.start_time is None:
            self.start_time = time.time()

        # Check if we've exceeded max analysis time
        elapsed = time.time() - self.start_time
        if elapsed > self.config.max_analysis_time:
            # Timeout - make best guess based on current metrics
            return self._make_final_decision()

        # Convert bytes to numpy array
        audio_data = self._bytes_to_array(audio_chunk)
        self.audio_buffer.append(audio_data)

        # Update metrics
        chunk_duration = len(audio_data) / self.config.sample_rate
        self.metrics.total_duration += chunk_duration

        # Analyze energy and silence
        energy = self._calculate_energy(audio_data)
        is_silence = energy < self.config.silence_threshold

        if is_silence:
            self.metrics.silence_duration += chunk_duration
            if self.is_speech:
                # End of speech segment
                self.metrics.pause_count += 1
                self.metrics.longest_speech_segment = max(
                    self.metrics.longest_speech_segment,
                    self.current_segment_duration
                )
                self.current_segment_duration = 0.0
                self.is_speech = False
        else:
            self.metrics.speech_duration += chunk_duration
            self.is_speech = True
            self.current_segment_duration += chunk_duration

        # Check for beep patterns
        if self.detect_beep(audio_chunk):
            self.metrics.beep_detected = True
            return "machine"

        # Apply detection heuristics
        return self._apply_detection_heuristics()

    def detect_beep(self, audio_chunk: bytes) -> bool:
        """
        Detect voicemail beep in audio chunk

        Looks for sustained tones in the typical beep frequency range.

        Args:
            audio_chunk: Raw audio bytes

        Returns:
            True if beep detected, False otherwise
        """
        audio_data = self._bytes_to_array(audio_chunk)

        # Too short to be a beep
        duration = len(audio_data) / self.config.sample_rate
        if duration < self.config.beep_duration_min:
            return False

        # Perform FFT to analyze frequencies
        fft = np.fft.rfft(audio_data)
        freqs = np.fft.rfftfreq(len(audio_data), 1.0 / self.config.sample_rate)
        magnitudes = np.abs(fft)

        # Find dominant frequency
        if len(magnitudes) == 0:
            return False

        dominant_idx = np.argmax(magnitudes)
        dominant_freq = freqs[dominant_idx]
        dominant_magnitude = magnitudes[dominant_idx]

        # Check if dominant frequency is in beep range
        in_beep_range = (
            self.config.beep_freq_min <= dominant_freq <= self.config.beep_freq_max
        )

        if not in_beep_range:
            return False

        # Check if the tone is sustained (narrow frequency distribution)
        # A beep should have most energy concentrated in a narrow band
        total_energy = np.sum(magnitudes ** 2)
        if total_energy == 0:
            return False

        # Energy concentration in beep range
        beep_mask = (freqs >= self.config.beep_freq_min) & (freqs <= self.config.beep_freq_max)
        beep_energy = np.sum(magnitudes[beep_mask] ** 2)
        energy_ratio = beep_energy / total_energy

        # High energy concentration in beep range suggests a beep
        is_beep = energy_ratio > 0.6 and dominant_magnitude > 0.1

        if is_beep:
            self.beep_candidates.append({
                'freq': dominant_freq,
                'duration': duration,
                'energy': dominant_magnitude
            })

            # Confirm beep if we have sustained tone
            if len(self.beep_candidates) >= 2:
                return True

        return False

    def get_vm_drop_audio(self, message: str, voice_model: Optional[str] = None) -> bytes:
        """
        Generate voicemail drop audio using Piper TTS

        Args:
            message: Text message to convert to speech
            voice_model: Optional Piper voice model (default: config.default_voice)

        Returns:
            Audio bytes in WAV format
        """
        voice = voice_model or self.config.default_voice

        # Create temporary files for input text and output audio
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as txt_file:
            txt_file.write(message)
            txt_path = txt_file.name

        try:
            # Output file
            wav_path = tempfile.mktemp(suffix='.wav')

            # Run Piper TTS
            cmd = [
                self.config.piper_path,
                '--model', voice,
                '--output_file', wav_path
            ]

            with open(txt_path, 'r') as input_file:
                result = subprocess.run(
                    cmd,
                    stdin=input_file,
                    capture_output=True,
                    timeout=10
                )

            if result.returncode != 0:
                raise RuntimeError(f"Piper TTS failed: {result.stderr.decode()}")

            # Read generated audio
            with open(wav_path, 'rb') as wav_file:
                audio_data = wav_file.read()

            return audio_data

        finally:
            # Cleanup temp files
            if os.path.exists(txt_path):
                os.unlink(txt_path)
            if os.path.exists(wav_path):
                os.unlink(wav_path)

    def is_voicemail(self, audio_history: list[bytes]) -> bool:
        """
        Analyze complete audio history to determine if voicemail

        Args:
            audio_history: List of audio chunks from call start

        Returns:
            True if voicemail detected, False otherwise
        """
        self.reset()

        for chunk in audio_history:
            result = self.analyze_audio(chunk)
            if result == "machine":
                return True
            elif result == "human":
                return False

        # If still unknown, make final decision
        final = self._make_final_decision()
        return final == "machine"

    def _bytes_to_array(self, audio_bytes: bytes) -> np.ndarray:
        """Convert audio bytes to numpy array"""
        # Assume 16-bit PCM
        audio_array = np.frombuffer(audio_bytes, dtype=np.int16)
        # Normalize to [-1.0, 1.0]
        return audio_array.astype(np.float32) / 32768.0

    def _calculate_energy(self, audio_data: np.ndarray) -> float:
        """Calculate RMS energy of audio"""
        if len(audio_data) == 0:
            return 0.0
        return np.sqrt(np.mean(audio_data ** 2))

    def _apply_detection_heuristics(self) -> Literal["human", "machine", "unknown"]:
        """
        Apply heuristics to determine human vs machine

        Detection signals:
        1. Long continuous speech (>4s) without pauses -> machine
        2. Beep detected -> machine
        3. Short greeting with pauses -> human
        4. High pause frequency early in call -> human
        """
        # Signal 1: Beep detected
        if self.metrics.beep_detected:
            return "machine"

        # Signal 2: Very long continuous speech segment
        if self.current_segment_duration > self.config.long_greeting_threshold:
            return "machine"

        if self.metrics.longest_speech_segment > self.config.long_greeting_threshold:
            return "machine"

        # Signal 3: Short greeting pattern (human-like)
        if self.metrics.total_duration > 1.5:
            if self.metrics.pause_count >= 2:
                # Multiple pauses early suggests human conversation
                if self.metrics.longest_speech_segment < self.config.max_human_greeting:
                    return "human"

        # Signal 4: Very quick response (< 1 second) suggests human
        if self.metrics.total_duration < 1.0 and self.metrics.speech_duration > 0.3:
            return "human"

        # Need more data
        return "unknown"

    def _make_final_decision(self) -> Literal["human", "machine", "unknown"]:
        """
        Make final decision when timeout reached or analysis complete
        """
        # If beep detected, definitely machine
        if self.metrics.beep_detected:
            return "machine"

        # Long continuous speech -> machine
        if self.metrics.longest_speech_segment > self.config.long_greeting_threshold:
            return "machine"

        # High speech to total duration ratio with few pauses -> machine
        if self.metrics.total_duration > 2.0:
            speech_ratio = self.metrics.speech_duration / self.metrics.total_duration
            if speech_ratio > 0.8 and self.metrics.pause_count < 2:
                return "machine"

        # Multiple pauses and moderate greeting -> human
        if self.metrics.pause_count >= 2:
            return "human"

        # Default to unknown if not confident
        return "unknown"

    def get_detection_metrics(self) -> dict:
        """
        Get current detection metrics for debugging

        Returns:
            Dictionary of current metrics
        """
        return {
            'total_duration': self.metrics.total_duration,
            'speech_duration': self.metrics.speech_duration,
            'silence_duration': self.metrics.silence_duration,
            'pause_count': self.metrics.pause_count,
            'longest_speech_segment': self.metrics.longest_speech_segment,
            'beep_detected': self.metrics.beep_detected,
            'current_segment_duration': self.current_segment_duration,
            'buffer_size': len(self.audio_buffer)
        }


# Convenience function for quick detection
def quick_detect(audio_chunks: list[bytes], config: Optional[DetectionConfig] = None) -> str:
    """
    Quick voicemail detection from audio chunks

    Args:
        audio_chunks: List of audio chunks to analyze
        config: Optional detection configuration

    Returns:
        "human", "machine", or "unknown"
    """
    detector = VoicemailDetector(config)

    for chunk in audio_chunks:
        result = detector.analyze_audio(chunk)
        if result != "unknown":
            return result

    return detector._make_final_decision()
