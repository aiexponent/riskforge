"""riskforge init: initialise a new risk management project."""

from __future__ import annotations

from pathlib import Path
from typing import Optional  # noqa: UP007 (Typer 0.12.3 compat)

import typer
from rich.console import Console

console = Console()


def cmd(
    name: str = typer.Option(..., "--name", "-n", help="AI system name"),
    version: str = typer.Option(..., "--sys-version", "-s", help="AI system version (e.g. '1.0')"),
    purpose: str = typer.Option(..., "--purpose", "-p", help="One-sentence purpose statement"),
    provider: str = typer.Option(..., "--provider", help="Provider organisation name"),
    category: Optional[str] = typer.Option(
        None,
        "--category",
        "-c",
        help="Annex III category: biometric, critical_infrastructure, education, employment, "
        "essential_services, law_enforcement, migration or justice",
    ),
    intended_user: Optional[list[str]] = typer.Option(
        None, "--intended-user", help="Who uses the system's output. Repeatable."
    ),
    input_: Optional[list[str]] = typer.Option(
        None, "--input", help="What the system takes in. Repeatable."
    ),
    output: Optional[list[str]] = typer.Option(
        None, "--output", help="What the system produces. Repeatable."
    ),
    deployment_context: str = typer.Option(
        "", "--deployment-context", help="Where and how the system is deployed"
    ),
    provider_contact: str = typer.Option(
        "", "--provider-contact", help="Contact for the provider, such as an email address"
    ),
    project_dir: Path = typer.Option(Path("."), "--project-dir", help="Project directory"),
    non_interactive: bool = typer.Option(
        False, "--non-interactive", help="Skip interactive prompts"
    ),
) -> None:
    """Initialise a new RiskForge risk management project.

    Creates .riskforge/ directory, riskforge.yaml manifest, and an initial
    system record with its first audit entry. Run this once per AI system you
    are documenting. The description options can also be set later with
    `riskforge system describe`; gate G5 warns while any of them is empty.
    """
    import asyncio
    import uuid

    from riskforge.cli.errors import fail
    from riskforge.cli.project import MANIFEST_MISSING_HINT, cli_actor, parse_category
    from riskforge.engine.audit import AuditEngine
    from riskforge.engine.system import SystemEngine
    from riskforge.models.system import AISystem
    from riskforge.storage.errors import ManifestMissingError, ProjectExistsError
    from riskforge.storage.filesystem import FileStore

    store = FileStore(project_dir)
    project_id = str(uuid.uuid4())

    system = AISystem(
        name=name,
        version=version,
        purpose=purpose,
        provider_name=provider,
        annex_iii_category=parse_category(category),
        intended_users=list(intended_user or []),
        inputs=list(input_ or []),
        outputs=list(output or []),
        deployment_context=deployment_context,
        provider_contact=provider_contact,
    )

    async def _init() -> None:
        await store.init_project(
            project_id,
            {"system_name": name, "created_by": "riskforge init"},
        )
        audit = AuditEngine(store, cli_actor())
        await SystemEngine(store, audit).create(system)

    try:
        asyncio.run(_init())
    except ManifestMissingError as exc:
        fail(f"{exc} {MANIFEST_MISSING_HINT}")
    except ProjectExistsError as exc:
        # Never suggest deleting the project: its audit log is the history of the register.
        systems_dir = project_dir / ".riskforge" / "systems"
        ids = (
            sorted(p.name for p in systems_dir.iterdir() if p.is_dir() and _is_uuid(p.name))
            if systems_dir.is_dir()
            else []
        )
        existing = f" Its system id is {', '.join(ids)}." if 0 < len(ids) <= 3 else ""
        fail(
            f"{exc}{existing} Go on with that project (riskforge assess, validate, export), "
            "or start a separate one with another --project-dir."
        )

    console.print(f"[green]✓[/green] Initialised RiskForge project: [bold]{name} v{version}[/bold]")
    sid = str(system.id)
    console.print(f"  System ID: [dim]{sid}[/dim]")
    console.print(f"  Project dir: [dim]{project_dir.resolve()}[/dim]")
    console.print("")
    console.print(
        f"Next: [bold]riskforge system classify {sid} --confirm[/bold], "
        f"then [bold]riskforge assess {sid} -a NAME -r ROLE[/bold]"
    )


def _is_uuid(name: str) -> bool:
    import uuid

    try:
        uuid.UUID(name)
    except ValueError:
        return False
    return True
