import typer
import subprocess
from rich.console import Console
from rich.panel import Panel
from src.git_ops import get_staged_diff, is_git_repo
from src.ai_engine import generate_commit_message
from src.ui import get_user_action, get_manual_message

app = typer.Typer()
console = Console()

def commit_changes(message: str):
    """Execute git commit with the provided message."""
    try:
        subprocess.run(["git", "commit", "-m", message], check=True)
        console.print("[bold green]Commit successful![/bold green]")
    except subprocess.CalledProcessError:
        console.print("[bold red]Commit failed.[/bold red]")
        raise typer.Exit(code=1)

@app.command()
def generate(
    model: str = typer.Option("llama3-70b-8192", help="Groq model to use (e.g., llama3-70b-8192, mixtral-8x7b-32768)")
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
                commit_changes(commit_message)
                return
            elif action == "n":
                console.print("[yellow]Aborted.[/yellow]")
                return
            elif action == "e":
                commit_message = get_manual_message(commit_message)
                commit_changes(commit_message)
                return
            elif action == "r":
                break # Break inner loop to regenerate

if __name__ == "__main__":
    app()

