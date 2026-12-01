import typer

from exasol.toolbox.tools import issue

CLI = typer.Typer()
CLI.add_typer(issue.CLI, name="issue", help="Manage issue templates")

if __name__ == "__main__":
    CLI()
