import os
import sys
import json
from google import genai
from dotenv import load_dotenv

load_dotenv()

def convert_txt_to_json(input_file, prompt_file, model_name="gemini-3-pro-preview"):
    """
    Converts a text transcript to JSON using the Gemini API.
    """
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("Error: GEMINI_API_KEY environment variable not set.")
        sys.exit(1)

    client = genai.Client(api_key=api_key)

    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            input_text = f.read()
    except FileNotFoundError:
        print(f"Error: Input file '{input_file}' not found.")
        sys.exit(1)

    try:
        with open(prompt_file, 'r', encoding='utf-8') as f:
            prompt_instructions = f.read()
    except FileNotFoundError:
        print(f"Error: Prompt file '{prompt_file}' not found.")
        sys.exit(1)

    full_prompt = f"""
{prompt_instructions}

# Input Text
{input_text}
"""

    print(f"Sending request to Gemini ({model_name})...")
    try:
        response = client.models.generate_content(
            model=model_name,
            contents=full_prompt
        )
    except Exception as e:
        print(f"Error calling Gemini API: {e}")
        sys.exit(1)

    content = response.text.strip()
    
    # Simple cleanup for markdown code blocks
    if content.startswith("```json"):
        content = content[7:]
    elif content.startswith("```"):
         content = content[3:]
    
    if content.endswith("```"):
        content = content[:-3]

    content = content.strip()

    try:
        data = json.loads(content)
    except json.JSONDecodeError as e:
        print(f"Error parsing JSON output: {e}")
        print("Raw output received:")
        print(content)
        sys.exit(1)

    base_name = os.path.splitext(input_file)[0]
    output_file = f"{base_name}.json"

    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    print(f"Successfully converted '{input_file}' to '{output_file}'.")

def main():
    if len(sys.argv) < 2:
        print("Usage: python txt_to_json.py <input_txt_file> [prompt_file]")
        sys.exit(1)

    input_file = sys.argv[1]
    prompt_file = sys.argv[2] if len(sys.argv) > 2 else "y.md"
    
    # Check if prompt file exists, if not trying to use relative path, warn user
    if not os.path.exists(prompt_file):
        print(f"Warning: Prompt file '{prompt_file}' not found.")
        # Proceeding will fail inside the function, helping debugging there.

    convert_txt_to_json(input_file, prompt_file)

if __name__ == "__main__":
    main()
