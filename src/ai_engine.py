import os
from typing import Optional, List
import re

from dotenv import load_dotenv
from groq import APIError, Groq
from rich import print

load_dotenv()

def filter_lock_files(diff_text: str) -> str:
    """
    Filters out the content of lock files and other large auto-generated files 
    to save tokens.
    """
    # Split the diff into per-file chunks
    # git diff output starts with "diff --git a/..."
    # We use a lookahead to split but keep the delimiter, or manually parse.
    # A simpler regex split might be easier.
    
    chunks = diff_text.split("diff --git ")
    filtered_chunks = []
    
    # The first chunk is usually empty if the file starts with diff --git
    if chunks[0].strip() == "":
        chunks.pop(0)
        
    ignore_patterns = [
        r"uv\.lock$",
        r"package-lock\.json$",
        r"yarn\.lock$",
        r"pnpm-lock\.yaml$",
        r"poetry\.lock$",
        r"Cargo\.lock$",
        r".*\.min\.js$",
        r".*\.svg$",
        r".*\.map$"
    ]
    
    for chunk in chunks:
        # Restore the "diff --git " prefix for regex matching context
        full_chunk = "diff --git " + chunk
        
        # Extract filename from the first line
        # "diff --git a/path/to/file b/path/to/file"
        first_line = full_chunk.split("\n")[0]
        
        should_ignore = False
        for pattern in ignore_patterns:
            if re.search(pattern, first_line):
                should_ignore = True
                break
        
        if should_ignore:
            # Keep the header but truncate the body
            header_lines = []
            for line in full_chunk.split("\n"):
                header_lines.append(line)
                if line.startswith("+++"):
                    break
            
            filtered_chunk = "\n".join(header_lines) + "\n[Auto-generated file content suppressed for brevity]\n"
            filtered_chunks.append(filtered_chunk)
        else:
            # Check chunk size - if single file diff is massive (> 10k chars), truncate it
            if len(full_chunk) > 10000:
                header_lines = []
                lines = full_chunk.split("\n")
                kept_lines = lines[:50] # Keep first 50 lines (header + some context)
                filtered_chunk = "\n".join(kept_lines) + "\n...[Large file diff truncated]...\n"
                filtered_chunks.append(filtered_chunk)
            else:
                filtered_chunks.append(full_chunk)
                
    return "\n".join(filtered_chunks)

def generate_commit_message(diff_text: str, model: str = "meta-llama/llama-4-scout-17b-16e-instruct") -> Optional[str]:
    """
    Generates a commit message using Groq API based on the provided diff.
    Returns the commit message or None if generation fails.
    """
    
    # 1. Filter lock files and large generated files
    diff_text = filter_lock_files(diff_text)
    
    # 2. Global Token Safety Limit (approx 1 token = 4 chars)
    # Target: ~5000 tokens input to leave room for output and overhead
    # 5000 * 4 = 20,000 characters
    MAX_CHARS = 20000
    
    if len(diff_text) > MAX_CHARS:
        print(f"[bold yellow]Warning: Diff is still too large ({len(diff_text)} chars). Truncating to {MAX_CHARS} chars.[/bold yellow]")
        diff_text = diff_text[:MAX_CHARS] + "\n...[TRUNCATED due to rate limits]..."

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
                    "content": (
                        "You are an expert software engineer. Your task is to review the provided git diff and generate a high-quality commit message following the Conventional Commits specification.\n\n"
                        "Rules:\n"
                        "1. Format: <type>(<scope>): <subject>\n"
                        "2. Types: feat, fix, docs, style, refactor, perf, test, build, ci, chore, revert.\n"
                        "3. Subject: Imperative mood (e.g., 'add feature' not 'added feature'). Max 50 chars. No period at the end.\n"
                        "4. Body: If the change is non-trivial, add a blank line after the subject and provide a bulleted list of changes. Wrap lines at 72 chars.\n"
                        "5. Breaking Changes: If applicable, include 'BREAKING CHANGE:' in the body footer.\n"
                        "6. Output ONLY the commit message. No explanations, no markdown code blocks."
                    )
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
