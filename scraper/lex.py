import requests
from bs4 import BeautifulSoup
import json
import argparse
import sys

def scrape_lex_transcript(url):
    """
    Scrapes the transcript from a Lex Fridman podcast page.
    Returns a list of dictionaries: [{"speaker": "Name", "text": "Content"}]
    """
    try:
        response = requests.get(url)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"Error fetching URL {url}: {e}")
        return []

    soup = BeautifulSoup(response.content, 'html.parser')
    
    transcript = []
    
    # Find all transcript segments
    # Based on inspection, they are in div with class 'ts-segment'
    segments = soup.find_all('div', class_='ts-segment')
    
    if not segments:
        print("No transcript segments found with class 'ts-segment'.")
        return []

    print(f"Found {len(segments)} segments.")

    current_speaker = "Unknown"
    
    for segment in segments:
        speaker_elem = segment.find(class_='ts-name')
        text_elem = segment.find(class_='ts-text')
        
        if speaker_elem and text_elem:
            speaker_text = speaker_elem.get_text(strip=True)
            
            # If speaker_text is present, update current_speaker
            if speaker_text:
                current_speaker = speaker_text
            
            # Use current_speaker for the transcript entry
            # Note: If the very first segment has no speaker, it will be "Unknown"
            
            text = text_elem.get_text(strip=True)
            
            transcript.append({
                "speaker": current_speaker,
                "text": text
            })
            
    return transcript

def save_transcript(transcript, output_file):
    try:
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(transcript, f, indent=2, ensure_ascii=False)
        print(f"Transcript saved to {output_file}")
    except IOError as e:
        print(f"Error saving file {output_file}: {e}")

def main():
    parser = argparse.ArgumentParser(description="Scrape Lex Fridman transcript to JSON.")
    parser.add_argument("url", help="URL of the Lex Fridman transcript page")
    parser.add_argument("--output", "-o", default="transcript.json", help="Output JSON file path")
    
    args = parser.parse_args()
    
    print(f"Scraping {args.url}...")
    transcript_data = scrape_lex_transcript(args.url)
    
    if transcript_data:
        save_transcript(transcript_data, args.output)
    else:
        print("Failed to extract transcript.")
        sys.exit(1)

if __name__ == "__main__":
    main()
