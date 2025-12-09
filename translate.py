import json
import os
import sys
from google import genai
import time
import concurrent.futures
from typing import List, Dict
from dotenv import load_dotenv

load_dotenv()

# Configure API key
API_KEY = os.environ.get("GEMINI_API_KEY")
if not API_KEY:
    print("Error: GEMINI_API_KEY environment variable not set.")
    sys.exit(1)

client = genai.Client(api_key=API_KEY)

# Model configuration
MODEL_NAME = "gemini-2.5-flash"

def translate_batch(client, text_list: List[str], target_language: str) -> List[str]:
    prompt = f"""
    You are a professional translator. Translate the following list of texts into {target_language}.
    Return ONLY a JSON array of strings, where each string is the translation of the corresponding input text.
    Do not include any markdown formatting or explanations.

    === The Way of Translation ===

    A true translation discovers a text’s spiritual twin in another language.
    It should make the reader pause, then smile in delight: “Brilliant!”

    === What We Strive For ===
    - Resonance of meaning over literal correspondence
    - Emotional impact over strict accuracy
    - Cultural re-creation over mechanical conversion
    - A lingering aftertaste over instant clarity

    === The Creative Spirit ===

    Translate like a poet catching moonlight, not an astronomer measuring the moon.
    Seek the wormholes between languages—paths that seem indirect yet lead closest to truth.

    === The Sole Commandment ===

    Better leave a line untranslated than translate it poorly.
    The intention behind the words is not mystique—it is a deeper encounter.
    
    Input texts:
    {json.dumps(text_list, ensure_ascii=False)}
    """
    
    try:
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt
        )
        # Clean up response text if it contains markdown code blocks
        content = response.text.strip()
        if content.startswith("```json"):
            content = content[7:]
        if content.startswith("```"):
            content = content[3:]
        if content.endswith("```"):
            content = content[:-3]
        
        translated_list = json.loads(content.strip())
        
        if len(translated_list) != len(text_list):
            print(f"Warning: Batch size mismatch. Sent {len(text_list)}, got {len(translated_list)}.")
            return translated_list
            
        return translated_list
    except Exception as e:
        print(f"Error translating batch: {e}")
        return []

def process_batch_task(args):
    client, text_batch, target_language, batch_idx, total_batches = args
    print(f"Processing batch {batch_idx}/{total_batches}...")
    translated = translate_batch(client, text_batch, target_language)
    if not translated or len(translated) != len(text_batch):
        print(f"Batch {batch_idx} translation failed or mismatch, keeping original text.")
        return text_batch
    return translated


def main():
    if len(sys.argv) < 3:
        print("Usage: python3 translate.py <input_file> <target_language>")
        sys.exit(1)

    input_file = sys.argv[1]
    target_language = sys.argv[2]
    
    # Use target language as suffix directly
    lang_suffix = target_language
    
    base_name = os.path.splitext(input_file)[0]
    output_file = f"{base_name}-{lang_suffix}.json"

    print(f"Loading {input_file}...")
    with open(input_file, 'r', encoding='utf-8') as f:
        transcript = json.load(f)

    print(f"Initializing Gemini model ({MODEL_NAME})...")
    # Client is already initialized globally, but let's pass it if needed or just use the global one. 
    # However, the previous code initialized 'model' here. 
    # We'll just use the global 'client' initialized at the top level, 
    # OR better, move the client init inside main or keep it global.
    # The previous code had 'genai.configure' global, and 'model' local.
    # Let's keep 'client' global as initialized above, but we need to pass it.
    # Wait, I replaced line 17 with client init. So 'client' is global.
    pass

    batch_size = 20
    translated_transcript = []
    
    total_segments = len(transcript)
    print(f"Translating {total_segments} segments to {target_language}...")

    # Prepare batches
    batches = []
    batch_data = [] # Store original batch items to stitch back later
    
    for i in range(0, total_segments, batch_size):
        batch = transcript[i:i+batch_size]
        text_batch = [item['text'] for item in batch]
        
        batch_idx = i//batch_size + 1
        total_batches_count = (total_segments + batch_size - 1)//batch_size
        
        batches.append((client, text_batch, target_language, batch_idx, total_batches_count))
        batch_data.append(batch)

    # Process concurrently
    # Adjust max_workers as needed. 5 is a reasonable default to avoid rate limits.
    max_workers = 5 
    print(f"Starting parallel translation with {max_workers} workers...")
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        results = list(executor.map(process_batch_task, batches))

    # Reassemble
    for i, batch_result in enumerate(results):
        original_batch = batch_data[i]
        
        # We ensured batch_result matches original_batch length in process_batch_task
        # But let's be safe
        translated_texts = batch_result
        
        for j, item in enumerate(original_batch):
            new_item = item.copy()
            if j < len(translated_texts):
                new_item['text'] = translated_texts[j]
            translated_transcript.append(new_item)

    print(f"Saving to {output_file}...")
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(translated_transcript, f, indent=2, ensure_ascii=False)
    
    print("Done.")

if __name__ == "__main__":
    main()
