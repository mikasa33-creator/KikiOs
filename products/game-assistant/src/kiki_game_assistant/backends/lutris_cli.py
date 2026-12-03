"""Small subprocess-only adapter for the independently installed Lutris client.

No Lutris Python modules are imported. The initial API is read-only.
"""
from __future__ import annotations

from dataclasses import dataclass
import json
import shutil
import subprocess
from typing import Any, Callable, Sequence


@dataclass(frozen=True)
class CommandResult:
    available: bool
    returncode: int | None
    stdout: str = ""
    stderr: str = ""
    error: str | None = None
    data: Any = None

    @property
    def ok(self) -> bool:
        return self.available and self.returncode == 0 and self.error is None


class LutrisCLI:
    """Invoke documented Lutris CLI options without a shell or elevated rights."""

    def __init__(
        self,
        executable: str | None = None,
        runner: Callable[..., Any] = subprocess.run,
        timeout: float = 12.0,
    ) -> None:
        self.executable = executable if executable is not None else shutil.which("lutris")
        self._runner = runner
        self.timeout = max(1.0, min(float(timeout), 60.0))

    def _run(self, arguments: Sequence[str], timeout: float | None = None) -> CommandResult:
        if not self.executable:
            return CommandResult(False, None, error="Lutris is not installed or not on PATH.")
        try:
            completed = self._runner(
                [self.executable, *arguments],
                check=False,
                capture_output=True,
                text=True,
                timeout=min(self.timeout, timeout or self.timeout),
                shell=False,
            )
        except subprocess.TimeoutExpired:
            return CommandResult(True, None, error="Lutris command timed out.")
        except OSError as error:
            return CommandResult(True, None, error=f"Could not run Lutris: {error}")

        stdout = (completed.stdout or "").strip()
        stderr = (completed.stderr or "").strip()
        data = None
        if stdout:
            try:
                data = json.loads(stdout)
            except (json.JSONDecodeError, TypeError):
                pass
        return CommandResult(True, completed.returncode, stdout, stderr, data=data)

    def version(self) -> CommandResult:
        """Return the installed Lutris version, if available."""
        return self._run(["--version"], timeout=5.0)

    def list_games(self, installed_only: bool = True) -> CommandResult:
        """Read the Lutris game database through its documented list command."""
        args = ["--list-games", "--json"]
        if installed_only:
            args.append("--installed")
        return self._run(args)
