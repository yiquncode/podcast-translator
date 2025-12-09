import os
import sys
import json
import time
import traceback
import wave
import io
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

API_KEY = os.environ.get("GEMINI_API_KEY")
if not API_KEY:
    print("Error: GEMINI_API_KEY environment variable not set.")
    sys.exit(1)

def wave_file(filename, pcm, channels=1, rate=24000, sample_width=2):
    """Writes PCM data to a WAV file."""
    with wave.open(filename, "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(sample_width)
        wf.setframerate(rate)
        wf.writeframes(pcm)

def merge_wavs(output_filename, pcm_chunks, channels=1, rate=24000, sample_width=2):
    """Merges multiple PCM chunks into a single WAV file."""
    with wave.open(output_filename, "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(sample_width)
        wf.setframerate(rate)
        for pcm in pcm_chunks:
            wf.writeframes(pcm)

def generate_audio(input_file, output_file="output.wav"):
    # Load transcript
    try:
        with open(input_file, 'r') as f:
            transcript = json.load(f)
    except FileNotFoundError:
        print(f"Error: Input file '{input_file}' not found.")
        sys.exit(1)
    except json.JSONDecodeError:
        print(f"Error: Invalid JSON in '{input_file}'.")
        sys.exit(1)

    # Extract speakers and map to voices
    speakers = sorted(list(set(entry['speaker'] for entry in transcript)))
    print(f"Found speakers: {speakers}")
    
    # Define available voices
    available_voices = ["Charon", "Iapetus"]
    
    speaker_voice_map = {}
    for i, speaker in enumerate(speakers):
        voice_name = available_voices[i % len(available_voices)]
        speaker_voice_map[speaker] = voice_name
        print(f"Mapped '{speaker}' to voice '{voice_name}'")

    client = genai.Client(api_key=API_KEY)
    all_pcm_data = []

    # Define style
    style = "Please read aloud the following in a podcast interview style:"

    # Create output directory for segments
    segment_dir = "output_segments"
    os.makedirs(segment_dir, exist_ok=True)
    print(f"Saving segments to '{segment_dir}'")

    print("Generating audio segments...")
    for i, entry in enumerate(transcript):
        speaker = entry['speaker']
        text = entry['text']
        voice_name = speaker_voice_map[speaker]
        
        print(f"Processing segment {i+1}/{len(transcript)}: {speaker} ({voice_name})")
        
        max_retries = 3
        for attempt in range(max_retries):
            try:
                response = client.models.generate_content(
                    model="gemini-2.5-flash-preview-tts",
                    contents=f"{style}\n\n{text}",
                    config=types.GenerateContentConfig(
                        response_modalities=["AUDIO"],
                        speech_config=types.SpeechConfig(
                            voice_config=types.VoiceConfig(
                                prebuilt_voice_config=types.PrebuiltVoiceConfig(
                                    voice_name=voice_name,
                                )
                            )
                        ),
                        temperature=0
                    )
                )

                if response.candidates:
                    candidate = response.candidates[0]
                    if candidate.content and candidate.content.parts:
                        data = candidate.content.parts[0].inline_data.data
                        all_pcm_data.append(data)
                        
                        # Save individual segment
                        segment_filename = os.path.join(segment_dir, f"segment_{i:04d}.wav")
                        wave_file(segment_filename, data)
                        print(f"Saved segment to {segment_filename}")
                        break # Success

                    else:
                        print(f"Warning: No audio content for segment {i+1}. Finish reason: {candidate.finish_reason}")
                        print(f"Safety ratings: {candidate.safety_ratings}")
                else:
                    print(f"Warning: No candidates returned for segment {i+1}")
                    print(response)

            except Exception as e:
                print(f"Error generating audio for segment {i+1} (Attempt {attempt+1}/{max_retries}): {e}")
                if attempt < max_retries - 1:
                    wait_time = 2 * (attempt + 1)
                    print(f"Retrying in {wait_time} seconds...")
                    time.sleep(wait_time)
                else:
                    print(f"Failed to generate audio for segment {i+1} after {max_retries} attempts.")
                    traceback.print_exc()

    if all_pcm_data:
        merge_wavs(output_file, all_pcm_data)
        print(f"Audio saved to {output_file}")
    else:
        print("No audio content generated.")

if __name__ == "__main__":
    input_file = "transcript_small-chinese.json"
    if len(sys.argv) > 1:
        input_file = sys.argv[1]
    
    generate_audio(input_file)
