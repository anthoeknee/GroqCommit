#!/usr/bin/env python3

import subprocess

import typer
from rich.console import Console
from rich.panel import Panel

from src.ai_engine import generate_commit_message
from src.git_ops import get_staged_diff, is_git_repo
from src.ui import get_manual_message, get_user_action

app = typer.Typer()
console = Console()

def commit_changes(message: str, sign: bool = True):
    """Execute git commit with the provided message."""
    try:
        cmd = ["git", "commit", "-m", message]
        if sign:
            cmd.insert(2, "-S")
        subprocess.run(cmd, check=True)
        console.print("[bold green]Commit successful![/bold green]")
    except subprocess.CalledProcessError:
        console.print("[bold red]Commit failed.[/bold red]")
        raise typer.Exit(code=1)

@app.command()
def generate(
    model: str = typer.Option("meta-llama/llama-4-scout-17b-16e-instruct", help="Groq model to use (e.g., llama-3.3-70b-versatile, mixtral-8x7b-32768)"),
    sign: bool = typer.Option(True, "--sign/--no-sign", help="Sign commits with GPG key")
):
    if not is_git_repo():
        console.print("[bold red]Error: Current directory is not a git repository.[/bold red]")
        raise typer.Exit(code=1)

    diff = get_staged_diff()
    if diff is None:
        console.print("[bold red]Error: No staged changes found. Please stage changes before generating a commit message.[/bold red]")
        raise typer.Exit(code=1)

    while True:
        with console.status(f"[bold green]Analyzing diff with Groq ({model})...[/bold green]", spinner="dots"):
            commit_message = generate_commit_message(diff, model=model)

        if not commit_message:
            console.print("[bold red]Failed to generate commit message.[/bold red]")
            raise typer.Exit(code=1)

        console.print(Panel(commit_message, title="[bold blue]Generated Commit Message[/bold blue]", expand=False))

        while True:
            action = get_user_action()

            if action == "y":
                commit_changes(commit_message, sign=sign)
                return
            elif action == "n":
                console.print("[yellow]Aborted.[/yellow]")
                return
            elif action == "e":
                commit_message = get_manual_message(commit_message)
                commit_changes(commit_message, sign=sign)
                return
            elif action == "r":
                break # Break inner loop to regenerate

if __name__ == "__main__":
    app()

