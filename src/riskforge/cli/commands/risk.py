"""riskforge risk: risk item management subcommands."""

from __future__ import annotations

import asyncio
import os
from pathlib import Path
from typing import TYPE_CHECKING, Optional  # noqa: UP007 (Typer 0.12.3 compat)

import typer
from rich.console import Console
from rich.table import Table

from riskforge.cli.project import ACTOR_ENV

if TYPE_CHECKING:
    from riskforge.models.risk import RiskItem
    from riskforge.storage.filesystem import FileStore

app = typer.Typer(help="Manage risk items: list, accept, mitigate.")
console = Console()

_BY_HELP = (
    'Who is doing this, as "Name, Role". Required. Falls back to the '
    f"{ACTOR_ENV} environment variable. Self-declared: RiskForge records the name "
    "as given and does not verify it."
)


def _resolve_actor(by: Optional[str]) -> str:
    """Return the name from --by, else from RISKFORGE_ACTOR; exit 3 when neither gives one."""
    from riskforge.cli.errors import fail
    from riskforge.engine.actor import ActorNameError, normalise_actor_name

    source = "--by" if by is not None else ACTOR_ENV
    try:
        name = normalise_actor_name(by if by is not None else os.environ.get(ACTOR_ENV))
    except ActorNameError as exc:
        fail(f"{source}: {exc}")
    if name is None:
        fail(f'Say who is doing this: pass --by "Name, Role" or set {ACTOR_ENV}.')
    return name


@app.command("list")
def list_risks(
    system_id: str = typer.Argument(..., help="System ID"),
    project_dir: Path = typer.Option(Path("."), "--project-dir"),
    dimension: Optional[str] = typer.Option(None, "--dimension", "-d"),
) -> None:
    """List all risk items for a system."""
    from riskforge.cli.project import open_project, parse_dimension, read_register_or_fail

    dim_filter = parse_dimension(dimension, "'--dimension' / '-d'")
    store = open_project(project_dir)
    register = asyncio.run(read_register_or_fail(store, system_id))

    items = [i for i in register.items if dim_filter is None or i.dimension == dim_filter]

    table = Table(title=f"Risk items for {system_id}")
    table.add_column("ID", style="dim", max_width=8)
    table.add_column("Dimension")
    table.add_column("Title", max_width=40)
    table.add_column("Score")
    table.add_column("Band")
    table.add_column("Residual")
    table.add_column("Accepted")

    for item in items:
        band_colour = {"low": "green", "medium": "yellow", "high": "orange1", "critical": "red"}
        table.add_row(
            str(item.id)[:8],
            item.dimension.value,
            item.title[:40],
            str(item.risk_score),
            f"[{band_colour.get(item.risk_band, 'white')}]{item.risk_band}[/]",
            str(item.residual_risk_score),
            "Yes" if item.accepted else "No",
        )

    console.print(table)


@app.command("accept")
def accept_risk(
    system_id: str = typer.Argument(..., help="System ID"),
    risk_id: str = typer.Argument(..., help="Risk item ID (or first 8 chars)"),
    rationale: str = typer.Option(..., "--rationale", "-r", help="Acceptance rationale"),
    by: Optional[str] = typer.Option(None, "--by", help=_BY_HELP),
    project_dir: Path = typer.Option(Path("."), "--project-dir"),
) -> None:
    """Accept a risk item with a documented rationale and the name of who accepts it."""
    from riskforge.cli.errors import fail
    from riskforge.cli.project import read_register_or_fail, run_checked
    from riskforge.engine.audit import AuditEngine
    from riskforge.engine.risk import (
        AmbiguousRiskIdError,
        RationaleRequiredError,
        RiskEngine,
        RiskNotFoundError,
    )
    from riskforge.models.audit import AuditActor

    actor = _resolve_actor(by)

    async def _accept(store: FileStore) -> RiskItem:
        await read_register_or_fail(store, system_id)
        engine = RiskEngine(store, AuditEngine(store, AuditActor(type="human", identity=actor)))
        return await engine.accept_risk(system_id, risk_id, rationale, actor)

    try:
        item = run_checked(project_dir, _accept)
    except RiskNotFoundError:
        fail(_no_such_risk(system_id, risk_id))
    except AmbiguousRiskIdError as exc:
        fail(exc.args[0])
    except RationaleRequiredError as exc:
        fail(str(exc))

    console.print(f"[green]✓[/green] Risk [bold]{str(item.id)[:8]}[/bold] accepted and audited.")


@app.command("mitigate")
def mitigate_risk(
    system_id: str = typer.Argument(..., help="System ID"),
    risk_id: str = typer.Argument(..., help="Risk item ID (or first 8 chars)"),
    description: str = typer.Option(..., "--description", "-m", help="What the control does"),
    control_type: str = typer.Option(
        ..., "--control-type", "-c", help="preventive | detective | corrective"
    ),
    owner: str = typer.Option(..., "--owner", help="Team or person accountable for the control"),
    status: str = typer.Option(
        "planned",
        "--status",
        help="planned | implemented | verified. A planned control cannot change the residual score",
    ),
    residual_likelihood: Optional[int] = typer.Option(
        None,
        "--residual-likelihood",
        min=1,
        max=5,
        help="Likelihood (1-5) with the control in place; needs --status implemented or verified",
    ),
    residual_severity: Optional[int] = typer.Option(
        None,
        "--residual-severity",
        min=1,
        max=5,
        help="Severity (1-5) with the control in place; needs --status implemented or verified",
    ),
    by: Optional[str] = typer.Option(None, "--by", help=_BY_HELP),
    project_dir: Path = typer.Option(Path("."), "--project-dir"),
) -> None:
    """Add a mitigation to a risk item.

    With --status implemented or verified it can also re-score the residual risk.
    A planned control is recorded without changing the residual score.
    """
    from riskforge.cli.errors import fail
    from riskforge.cli.project import read_register_or_fail, run_checked
    from riskforge.engine.audit import AuditEngine
    from riskforge.engine.risk import (
        AmbiguousRiskIdError,
        PlannedControlError,
        RiskEngine,
        RiskNotFoundError,
    )
    from riskforge.models.audit import AuditActor
    from riskforge.models.risk import Mitigation

    if control_type not in ("preventive", "detective", "corrective"):
        raise typer.BadParameter(
            "must be preventive, detective or corrective.", param_hint="'--control-type' / '-c'"
        )
    if status not in ("planned", "implemented", "verified"):
        raise typer.BadParameter(
            "must be planned, implemented or verified.", param_hint="'--status'"
        )

    if status == "planned" and (residual_likelihood is not None or residual_severity is not None):
        fail(_PLANNED_RESIDUAL)

    actor = _resolve_actor(by)
    mitigation = Mitigation(
        description=description, control_type=control_type, owner=owner, status=status
    )

    async def _mitigate(store: FileStore) -> tuple[RiskItem, bool]:
        await read_register_or_fail(store, system_id)
        engine = RiskEngine(store, AuditEngine(store, AuditActor(type="human", identity=actor)))
        item = await engine.add_mitigation(
            system_id,
            risk_id,
            mitigation,
            residual_likelihood,
            residual_severity,
            recorded_by=actor,
        )
        entry = await store.read_last_audit_entry()
        return item, bool(entry and entry.payload.get("acceptance_withdrawn"))

    try:
        item, withdrawn = run_checked(project_dir, _mitigate)
    except RiskNotFoundError:
        fail(_no_such_risk(system_id, risk_id))
    except AmbiguousRiskIdError as exc:
        fail(exc.args[0])
    except PlannedControlError:
        fail(_PLANNED_RESIDUAL)

    vague = " [yellow](flagged vague: replace with a specific control)[/yellow]"
    note = vague if item.mitigations[-1].is_vague else ""
    console.print(
        f"[green]✓[/green] Mitigation added to risk [bold]{str(item.id)[:8]}[/bold].{note} "
        f"Residual: {item.residual_risk_score} ({item.residual_risk_band})."
    )
    if withdrawn:
        console.print(
            "[yellow]![/yellow] The residual score rose, so the acceptance of this risk is "
            "withdrawn. Accept it again with riskforge risk accept if the rationale still holds.",
            soft_wrap=True,
        )


_PLANNED_RESIDUAL = (
    "A planned control cannot change the residual score: it is not in place yet. Record it "
    "without --residual-likelihood and --residual-severity, or pass --status implemented "
    "(or verified) when the control is in place. Nothing was written."
)


def _no_such_risk(system_id: str, risk_id: str) -> str:
    return (
        f"No risk item matches id {risk_id} in this register. "
        f"Run `riskforge risk list {system_id}` to see the ids."
    )
