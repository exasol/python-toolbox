import subprocess  # nosec: B404 - risk of subprocess is accepted
from functools import wraps
from pathlib import Path


def run_command(func):
    @wraps(func)
    def wrapper(*args, **kwargs) -> str:
        command_list = func(*args, **kwargs)
        output = subprocess.run(
            command_list, capture_output=True, text=True, check=True
        )  # nosec
        return output.stdout.strip()

    return wrapper


class Git:
    @staticmethod
    @run_command
    def get_latest_tag():
        """
        Get the latest release tag (e.g. `14.0.0`) from the git repository.

        Moving major version tags (e.g. `v14`) are ignored, as they are not a
        specific release version.
        """
        return [
            "git",
            "describe",
            "--tags",
            "--abbrev=0",
            "--match",
            "[0-9]*.[0-9]*.[0-9]*",
        ]

    @staticmethod
    @run_command
    def read_file_from_tag(tag: str, path: Path | str):
        """
        Read the contents of the specified file `path` at the point in
        time specified by git tag `tag`.
        """
        return ["git", "cat-file", "blob", f"{tag}:{path}"]

    @staticmethod
    def checkout(tag: str, source: Path, dest: Path) -> None:
        """
        Copy the specified file `source` at the point in time specified by
        git tag `tag` to file `dest` within the local filesystem.
        """
        contents = Git.read_file_from_tag(tag=tag, path=source)
        dest.write_text(contents)

    @staticmethod
    @run_command
    def create_and_switch_to_branch(branch_name: str):
        return ["git", "switch", "-c", branch_name]

    @staticmethod
    @run_command
    def toplevel():
        return ["git", "rev-parse", "--show-toplevel"]

    @staticmethod
    def has_uncommitted_path_changes(paths: tuple[Path, ...]) -> bool:
        """
        Return whether the given path or paths have uncommitted changes.
        """
        command = ["git", "diff", "--quiet", "--", *map(str, paths)]
        result = subprocess.run(
            command,
            capture_output=True,
            cwd=Git.toplevel(),
        )  # nosec: B603, B607 - fixed git command; repository root is trusted here
        return result.returncode != 0

    @staticmethod
    @run_command
    def add(paths: tuple[Path, ...]):
        """
        Stage the given path or paths.
        """
        return ["git", "add", *map(str, paths)]

    @staticmethod
    @run_command
    def commit(message: str):
        """
        Create a commit with the given message.
        """
        return ["git", "commit", "--message", message]
