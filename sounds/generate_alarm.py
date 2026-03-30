"""Generate placeholder alarm WAV files for the drowsiness detection system.

Run this script once to create alarm1.wav and alarm2.wav in the sounds/ folder.
These are simple sine-wave beep patterns — replace them with your own sound files!
"""

import os
import struct
import wave
import math


def generate_tone(filename, frequency=880, duration_ms=200, sample_rate=44100,
                  amplitude=0.8, repeats=5, pause_ms=100):
    """
    Generate a repeating beep tone and save as a WAV file.

    Args:
        filename: output WAV file path
        frequency: tone frequency in Hz
        duration_ms: duration of each beep in milliseconds
        sample_rate: audio sample rate
        amplitude: volume (0.0 to 1.0)
        repeats: number of beep repetitions
        pause_ms: silence between beeps in milliseconds
    """
    samples = []
    beep_samples = int(sample_rate * duration_ms / 1000)
    pause_samples = int(sample_rate * pause_ms / 1000)

    for r in range(repeats):
        # Beep
        for i in range(beep_samples):
            t = i / sample_rate
            value = amplitude * math.sin(2 * math.pi * frequency * t)
            # Apply fade in/out to avoid clicks
            if i < 100:
                value *= i / 100
            elif i > beep_samples - 100:
                value *= (beep_samples - i) / 100
            samples.append(value)

        # Pause (silence)
        if r < repeats - 1:
            samples.extend([0.0] * pause_samples)

    # Convert to 16-bit PCM
    max_val = 32767
    pcm_data = b""
    for s in samples:
        clamped = max(-1.0, min(1.0, s))
        pcm_data += struct.pack("<h", int(clamped * max_val))

    # Write WAV
    with wave.open(filename, "w") as wav:
        wav.setnchannels(1)          # Mono
        wav.setsampwidth(2)          # 16-bit
        wav.setframerate(sample_rate)
        wav.writeframes(pcm_data)


def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))

    # Alarm 1: High-pitched rapid beeping (880 Hz)
    path1 = os.path.join(script_dir, "alarm1.wav")
    generate_tone(
        path1,
        frequency=880, duration_ms=150, repeats=8,
        pause_ms=80, amplitude=0.9
    )
    print(f"  Created: {path1}")

    # Alarm 2: Lower alternating tone (440-660 Hz siren-like)
    path2 = os.path.join(script_dir, "alarm2.wav")
    samples = []
    sample_rate = 44100
    for cycle in range(4):
        for freq in [440, 660]:
            beep_samples = int(sample_rate * 0.25)  # 250ms each
            for i in range(beep_samples):
                t = i / sample_rate
                value = 0.85 * math.sin(2 * math.pi * freq * t)
                if i < 100:
                    value *= i / 100
                elif i > beep_samples - 100:
                    value *= (beep_samples - i) / 100
                samples.append(value)

    max_val = 32767
    pcm_data = b""
    for s in samples:
        clamped = max(-1.0, min(1.0, s))
        pcm_data += struct.pack("<h", int(clamped * max_val))

    with wave.open(path2, "w") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(pcm_data)

    print(f"  Created: {path2}")
    print("\nDone! You can replace these with your own sound files.")


if __name__ == "__main__":
    print("Generating placeholder alarm sounds...\n")
    main()
