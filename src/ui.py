from rich.console import Console
from rich.prompt import Prompt

console = Console()

def get_user_action() -> str:
    """
    Prompt the user for an action after generating the commit message.
    Returns the selected action: 'y', 'n', 'e', or 'r'.
    """
    choices = ["y", "n", "e", "r"]
    action = Prompt.ask(
        "Do you want to use this message? [y]es / [n]o / [e]dit / [r]egenerate",
        choices=choices,
        default="y",
        show_choices=False
    )
    return action.lower()

def get_manual_message(default_message: str = "") -> str:
    """
    Prompt the user to input a commit message manually.
    """
    return Prompt.ask("Enter your commit message", default=default_message)
