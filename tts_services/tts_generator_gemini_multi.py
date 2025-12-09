import os
import sys
import json
import wave
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

API_KEY = os.environ.get("GEMINI_API_KEY")
if not API_KEY:
    print("Error: GEMINI_API_KEY environment variable not set.")
    sys.exit(1)

def wave_file(filename, pcm, channels=1, rate=24000, sample_width=2):
    with wave.open(filename, "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(sample_width)
        wf.setframerate(rate)
        wf.writeframes(pcm)

def generate_audio(input_file, output_file="output.wav"):
    # Load transcript
    with open(input_file, 'r') as f:
        transcript = json.load(f)

    # Extract speakers and map to voices
    speakers = sorted(list(set(entry['speaker'] for entry in transcript)))
    print(f"Found speakers: {speakers}")
    
    # Define available voices (using some defaults from documentation)
    available_voices = ["Charon", "Iapetus"] 
    
    speaker_voice_map = {}
    for i, speaker in enumerate(speakers):
        voice_name = available_voices[i % len(available_voices)]
        speaker_voice_map[speaker] = voice_name
        print(f"Mapped '{speaker}' to voice '{voice_name}'")

    # Construct the prompt
    prompt_lines = []
    for entry in transcript:
        prompt_lines.append(f"{entry['speaker']}: {entry['text']}")
    
    style = "Please read aloud the following in a podcast interview style:"
    prompt = style + "\n\n" + "\n".join(prompt_lines)
    
    # Construct speaker configs
    speaker_configs = []
    for speaker, voice_name in speaker_voice_map.items():
        speaker_configs.append(
            types.SpeakerVoiceConfig(
                speaker=speaker,
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(
                        voice_name=voice_name,
                    )
                )
            )
        )

    print("Generating audio...")
    client = genai.Client(api_key=API_KEY)
    response = client.models.generate_content(
        model="gemini-2.5-pro-preview-tts",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(
                multi_speaker_voice_config=types.MultiSpeakerVoiceConfig(
                    speaker_voice_configs=speaker_configs
                )
            ),
            temperature=0
        )
    )

    if response.candidates and response.candidates[0].content.parts:
        data = response.candidates[0].content.parts[0].inline_data.data
        wave_file(output_file, data)
        print(f"Audio saved to {output_file}")
    else:
        print("No audio content generated.")

if __name__ == "__main__":
    import sys
    input_file = "transcript.json"
    if len(sys.argv) > 1:
        input_file = sys.argv[1]
    
    generate_audio(input_file)
