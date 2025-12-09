import argparse
import json
import os
from bs4 import BeautifulSoup

def parse_colossus_local_html(file_path):
    """
    Parses a local HTML file from Join Colossus to extract the transcript.
    """
    if not os.path.exists(file_path):
        print(f"Error: File not found at {file_path}")
        return []

    with open(file_path, 'r', encoding='utf-8') as f:
        html_content = f.read()

    soup = BeautifulSoup(html_content, 'html.parser')
    
    # Find the transcript content container
    transcript_div = soup.find('div', class_='transcript__content')
    
    if not transcript_div:
        print("Error: Could not find div with class 'transcript__content'")
        return []

    transcript = []
    current_speaker = "Unknown Speaker"
    
    # Iterate through all paragraph tags in the transcript div
    # We also check for 'h2' or other tags if they denote sections, 
    # but the user wants speaker/text pairs.
    
    for p in transcript_div.find_all('p'):
        # Check for speaker change
        speaker_span = p.find('span', class_='transcript__speaker')
        
        if speaker_span:
            # Update current speaker (remove trailing colons or whitespace if any)
            current_speaker = speaker_span.get_text(strip=True)
            
            # The text content is everything in the p tag *except* the speaker span
            # We can extract text node by node or just remove the span from a copy
            # But modifying the soup object in place during iteration can be tricky if not careful
            # unique text extraction:
            text_parts = []
            for content in p.contents:
                if content == speaker_span:
                    continue
                if content.name == 'br':
                    continue
                # For strings
                text_content = str(content)
                # Strip tags if there are other tags (like em, strong) but keep text
                # BeautifulSoup's get_text() on the element might be easier if we exclude the speaker span first.
            
            # Alternative: get full text and remove speaker text? 
            # Speaker text might appear elsewhere, so safer to exclude the specific element.
            
            start_index = 0
            # If the p starts with the speaker span, we can use p.get_text() and slice?
            # No, text might be complex.
            
            # Let's collect text from siblings of speaker_span
            text = ""
            for sibling in speaker_span.next_siblings:
                if sibling.name == 'br':
                    continue
                text += sibling.get_text() if hasattr(sibling, 'get_text') else str(sibling)
            
            cleaned_text = text.strip()
            
        else:
            # No speaker change, append to existing speaker or start new block?
            # Usually strict JSON structure `[{"speaker": "A", "text": "..."}]` implies blocks.
            # If we just continue the previous block, we should append text.
            # If we create a new block with the same speaker, it's also valid.
            # Looking at `transcript_small.json`, it has distinct blocks.
            # Let's create a new block for each paragraph to preserve structure/timing (implicitly).
            
            cleaned_text = p.get_text(strip=True)

        if cleaned_text:
            transcript.append({
                "speaker": current_speaker,
                "text": cleaned_text
            })

    return transcript

def save_transcript(transcript, output_file):
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(transcript, f, indent=2, ensure_ascii=False)
    print(f"Transcript saved to {output_file}")

def main():
    parser = argparse.ArgumentParser(description="Scrape podcast transcript from local HTML.")
    parser.add_argument("source", help="Path to local HTML file")
    parser.add_argument("--output", "-o", default="transcript.json", help="Output JSON file path")
    
    args = parser.parse_args()
    
    source = args.source
    
    if os.path.exists(source):
        # Assume local file
        print(f"Parsing local file: {source}")
        transcript_data = parse_colossus_local_html(source)
    else:
        print(f"Error: File not found at {source}")
        transcript_data = []

    if transcript_data:
        save_transcript(transcript_data, args.output)
    else:
        print("No transcript data found.")

if __name__ == "__main__":
    main()
