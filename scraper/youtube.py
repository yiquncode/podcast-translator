import argparse
import sys
from urllib.parse import parse_qs, urlparse

from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api.formatters import TextFormatter


def get_video_id(url_or_id):
    """
    Extracts the video ID from a YouTube URL or returns the ID if provided directly.
    """
    # Simply check if it looks like a URL
    if "youtube.com" in url_or_id or "youtu.be" in url_or_id:
        parsed = urlparse(url_or_id)
        if parsed.hostname == "youtu.be":
            return parsed.path[1:]
        if parsed.hostname in ("www.youtube.com", "youtube.com"):
            if parsed.path == "/watch":
                p = parse_qs(parsed.query)
                return p["v"][0]
            if parsed.path[:7] == "/embed/":
                return parsed.path.split("/")[2]
            if parsed.path[:3] == "/v/":
                return parsed.path.split("/")[2]
    # Assume it's an ID if it's not a URL
    return url_or_id


def download_subs(video_id, output_file=None):
    try:
        transcript = YouTubeTranscriptApi().fetch(video_id)
        formatter = TextFormatter()
        text_formatted = formatter.format_transcript(transcript)

        if output_file is None:
            output_file = f"{video_id}.txt"

        with open(output_file, "w", encoding="utf-8") as f:
            f.write(text_formatted)
        
        print(f"Successfully saved transcript to {output_file}")

    except Exception as e:
        print(f"Error fetching transcript: {e}")
        sys.exit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Download YouTube subtitles as text.")
    parser.add_argument("url_or_id", help="YouTube Video URL or ID")
    parser.add_argument("-o", "--output", help="Output file name")

    args = parser.parse_args()
    
    video_id = get_video_id(args.url_or_id)
    download_subs(video_id, args.output)
