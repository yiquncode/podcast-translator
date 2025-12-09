import json
import asyncio
import os
from modal import Function, App, Cls
from pydub import AudioSegment

# Configuration
TRANSCRIPT_FILE = "transcript_small-chinese.json"
OUTPUT_DIR = "output_segments"
FINAL_OUTPUT = "podcast_final.wav"

# Map speaker names in JSON to local reference audio files
SPEAKER_VOICES = {
    "Patrick": "voices/patrick.wav",
    "Charlie": "voices/charlie.wav"
}

def ensure_voice_files_exist():
    for speaker, path in SPEAKER_VOICES.items():
        if not os.path.exists(path):
            raise FileNotFoundError(f"Missing reference audio for {speaker}: {path}")

async def generate_segment(tts_service, index, item):
    speaker = item.get("speaker")
    text = item.get("text")
    
    if not text:
        return None

    voice_path = SPEAKER_VOICES.get(speaker)
    if not voice_path:
        print(f"Warning: No voice mapping for {speaker}, skipping.")
        return None

    print(f"Generating segment {index} for {speaker}...")
    
    # Read reference audio
    with open(voice_path, "rb") as f:
        ref_audio_bytes = f.read()

    # Call Modal function
    # Note: We use the class instance method
    audio_bytes = await tts_service.generate_audio.remote.aio(text, ref_audio_bytes)
    
    # Save segment
    segment_path = os.path.join(OUTPUT_DIR, f"segment_{index:04d}.wav")
    with open(segment_path, "wb") as f:
        f.write(audio_bytes)
        
    return segment_path

async def main():
    import argparse

    parser = argparse.ArgumentParser(description="Generate podcast audio from transcript.")
    parser.add_argument("transcript_file", nargs="?", default=TRANSCRIPT_FILE, help="Path to the transcript JSON file.")
    args = parser.parse_args()

    ensure_voice_files_exist()
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # Load transcript
    print(f"Using transcript file: {args.transcript_file}")
    with open(args.transcript_file, "r", encoding="utf-8") as f:
        transcript = json.load(f)

    # Connect to the Modal app
    # We assume the app is deployed or we can use 'ephemeral' app for testing
    # Lookup the deployed class directly using from_name

    # Assuming we are running this as a client script and the app is deployed:
    IndexTTSModel = Cls.from_name("index-tts-service", "IndexTTSModel")
    tts_service = IndexTTSModel()

    tasks = []
    for i, item in enumerate(transcript):
        tasks.append(generate_segment(tts_service, i, item))

    # Run generations in parallel (limit concurrency if needed)
    # Using a semaphore to limit to e.g., 5 concurrent requests
    sem = asyncio.Semaphore(5)
    
    async def sem_task(task):
        async with sem:
            return await task

    paths = await asyncio.gather(*[sem_task(t) for t in tasks])
    
    # Merge Audio
    print("Merging audio files...")
    combined = AudioSegment.empty()
    for path in paths:
        if path:
            segment = AudioSegment.from_wav(path)
            combined += segment
            # Optional: Add a small pause between speakers
            combined += AudioSegment.silent(duration=300) 

    combined.export(FINAL_OUTPUT, format="wav")
    print(f"Done! Saved to {FINAL_OUTPUT}")

if __name__ == "__main__":
    asyncio.run(main())