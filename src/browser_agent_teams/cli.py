"""
Command-line interface for BrowserAgentTeams.

Usage::

    bat run "Write a Python fibonacci function"
    bat run --agent WebNavigator "Find the current Bitcoin price"
    bat run --config ./bat.toml "Analyse this repository"
    bat sessions list
    bat sessions show <session-id>
"""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path
from typing import TYPE_CHECKING

import click
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table

if TYPE_CHECKING:
    from browser_agent_teams.config.settings import Settings

console = Console()
err_console = Console(stderr=True)


@click.group()
@click.version_option(package_name="browser-agent-teams")
def main() -> None:
    """BrowserAgentTeams (bat) — multi-agent AI framework."""


@main.command()
@click.argument("task")
@click.option(
    "--agent",
    "-a",
    default=None,
    help=("Agent type: CodeExecutor, WebNavigator, Coordinator"),
    show_default=True,
)
@click.option(
    "--model",
    "-m",
    default=None,
    help="LLM model override (litellm format)",
)
@click.option(
    "--config",
    "-c",
    default=None,
    type=click.Path(exists=True, dir_okay=False),
    help="Path to bat.toml config file",
)
@click.option(
    "--workspace",
    "-w",
    default=None,
    type=click.Path(file_okay=False),
    help="Workspace directory override",
)
@click.option(
    "--max-iterations",
    default=None,
    type=int,
    help="Maximum agent steps",
)
@click.option(
    "--debug",
    is_flag=True,
    help="Enable debug logging",
)
@click.option(
    "--output-json",
    is_flag=True,
    help="Print result as JSON",
)
def run(
    task: str,
    agent: str | None,
    model: str | None,
    config: str | None,
    workspace: str | None,
    max_iterations: int | None,
    debug: bool,
    output_json: bool,
) -> None:
    """Run TASK using the specified agent."""
    from browser_agent_teams.config.settings import (
        LLMSettings,
        load_settings,
    )
    from browser_agent_teams.logging_setup import (
        configure_logging,
    )

    configure_logging(debug=debug)
    settings = load_settings(config_path=config)

    if model:
        settings = settings.model_copy(
            update={"llm": LLMSettings(model=model)}
        )
    if workspace:
        settings = settings.model_copy(
            update={"workspace_path": Path(workspace)}
        )
    if max_iterations:
        settings.agent.max_iterations = max_iterations

    asyncio.run(
        _run_task(
            task=task,
            agent_name=agent,
            settings=settings,
            output_json=output_json,
        )
    )


async def _run_task(
    task: str,
    agent_name: str | None,
    settings: Settings,
    output_json: bool,
) -> None:
    from browser_agent_teams.loop import AgentSession

    console.print(
        Panel(
            f"[bold]{task}[/bold]",
            title="[cyan]BrowserAgentTeams[/cyan]",
            expand=False,
        )
    )

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        transient=True,
    ) as progress:
        progress.add_task("Running agent...", total=None)
        try:
            async with AgentSession(settings=settings) as session:
                result = await session.run(task, agent_name=agent_name)
        except Exception as exc:
            err_console.print(f"[red]Error:[/red] {exc}")
            sys.exit(1)

    if output_json:
        print(
            json.dumps(
                {
                    "session_id": result.session_id,
                    "success": result.success,
                    "response": result.final_response,
                    "iterations": result.iterations,
                    "cost_usd": result.cost_usd,
                }
            )
        )
    else:
        status = "[green]✓[/green]" if result.success else "[red]✗[/red]"
        console.print(
            Panel(
                result.final_response or "(no response)",
                title=f"{status} Result",
                expand=False,
            )
        )
        console.print(
            f"[dim]Iterations: {result.iterations} · "
            f"Cost: ${result.cost_usd:.4f}[/dim]"
        )


@main.group()
def sessions() -> None:
    """Manage saved agent sessions."""


@sessions.command("list")
@click.option(
    "--config",
    "-c",
    default=None,
    type=click.Path(exists=True, dir_okay=False),
    help="Config file",
)
def sessions_list(config: str | None) -> None:
    """List all saved sessions."""
    from browser_agent_teams.config.settings import (
        load_settings,
    )
    from browser_agent_teams.storage.filesystem import (
        FilesystemStore,
    )

    settings = load_settings(config_path=config)
    store = FilesystemStore(settings.storage.root_path)
    ids = asyncio.run(store.list_sessions())
    if not ids:
        console.print("[dim]No sessions found.[/dim]")
        return
    table = Table(title="Saved Sessions")
    table.add_column("Session ID", style="cyan")
    for sid in ids:
        table.add_row(sid)
    console.print(table)


@sessions.command("show")
@click.argument("session_id")
@click.option(
    "--config",
    "-c",
    default=None,
    type=click.Path(exists=True, dir_okay=False),
)
def sessions_show(session_id: str, config: str | None) -> None:
    """Show details for SESSION_ID."""
    from browser_agent_teams.config.settings import (
        load_settings,
    )
    from browser_agent_teams.storage.filesystem import (
        FilesystemStore,
    )

    settings = load_settings(config_path=config)
    store = FilesystemStore(settings.storage.root_path)
    try:
        state = asyncio.run(store.load(session_id))
    except Exception as exc:
        err_console.print(f"[red]Error:[/red] {exc}")
        sys.exit(1)

    console.print(
        Panel(
            f"Task: {state.task}\n"
            f"Agent: {state.agent_name}\n"
            f"Status: {state.status}\n"
            f"Iterations: {state.iteration}\n"
            f"Cost: ${state.metrics.cost_usd:.4f}\n\n"
            f"Response:\n{state.final_response}",
            title=f"Session {session_id[:8]}…",
        )
    )
