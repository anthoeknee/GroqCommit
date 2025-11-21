import os
from typing import Optional
from groq import Groq, APIError
from dotenv import load_dotenv
from rich import print

load_dotenv()

def generate_commit_message(diff_text: str, model: str = "llama3-70b-8192") -> Optional[str]:
    """
    Generates a commit message using Groq API based on the provided diff.
    Returns the commit message or None if generation fails.
    """
    if len(diff_text) > 15000:
        print("[bold yellow]Warning: Diff is too large. Truncating to 15,000 characters.[/bold yellow]")
        diff_text = diff_text[:15000] + "\n...[TRUNCATED]..."

    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        print("[bold red]Error: GROQ_API_KEY not found in environment variables.[/bold red]")
        return None

    try:
        client = Groq(api_key=api_key)
        
        completion = client.chat.completions.create(
            messages=[
                {
                    "role": "system",
                    "content": "Instruct the AI to act as a senior developer. It must output a commit message following 'Conventional Commits' standards (e.g., feat: description, fix: description). It should provide a short subject line (under 50 chars) and a bulleted body explanation if necessary. The output must be only the commit message, no conversational filler."
                },
                {
                    "role": "user",
                    "content": diff_text
                }
            ],
            model=model,
        )

        return completion.choices[0].message.content.strip()

    except APIError as e:
        print(f"[bold red]Groq API Error: {e}[/bold red]")
        return None
    except Exception as e:
        print(f"[bold red]Unexpected error during generation: {e}[/bold red]")
        return None
