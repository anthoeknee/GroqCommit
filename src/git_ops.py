import subprocess
from typing import Optional

def is_git_repo() -> bool:
    """Check if the current directory is a git repository."""
    try:
        subprocess.run(
            ["git", "rev-parse", "--is-inside-work-tree"],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False

def get_staged_diff() -> Optional[str]:
    """
    Get the diff of staged changes.
    Returns None if no changes are staged.
    """
    try:
        # Run git diff --cached to get staged changes
        result = subprocess.run(
            ["git", "diff", "--cached"],
            capture_output=True,
            check=True
        )
        
        diff = result.stdout.decode('utf-8', errors='replace').strip()
        
        # If output is empty string, return None
        if not diff:
            return None
            
        return diff
        
    except (subprocess.CalledProcessError, FileNotFoundError):
        # Return None if git command fails
        return None
