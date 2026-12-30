"""Local hook lifecycle must not delete project-shared slash commands."""

import json

import pytest

from afterword import cli


@pytest.mark.parametrize("explicit", [False, True])
def test_local_hook_lifecycle_leaves_project_commands(tmp_path, monkeypatch, capsys, explicit):
    monkeypatch.chdir(tmp_path)
    # Both arguments address the same local settings file.
    local = tmp_path / ".claude" / "settings.local.json"
    local_args = ["--settings", str(local)] if explicit else ["--scope", "local"]
    project = tmp_path / ".claude" / "settings.json"
    assert cli.main(["install-hooks", "--scope", "project"]) == 0
    commands = project.parent / "commands"
    files = [commands / cli.VOICE_COMMAND_FILE, commands / cli.DESCRIBE_COMMAND_FILE]
    shared = {p: p.read_bytes() for p in files}
    project_content = project.read_bytes()

    assert cli.main(["install-hooks", *local_args]) == 0
    assert "hooks" in json.loads(local.read_text())
    assert all(p.read_bytes() == content for p, content in shared.items())

    capsys.readouterr()
    assert cli.main(["install-hooks", *local_args, "--uninstall", "--dry-run"]) == 0
    output = capsys.readouterr().out
    assert "skip the /afterword-voice command" in output
    assert "skip the /afterword-describe-voices command" in output
    assert "hooks" in json.loads(local.read_text())

    assert cli.main(["install-hooks", *local_args, "--uninstall"]) == 0
    assert "hooks" not in json.loads(local.read_text())
    assert project.read_bytes() == project_content
    assert all(p.read_bytes() == content for p, content in shared.items())

    # The project installation still owns the commands and can remove them.
    assert cli.main(["install-hooks", "--scope", "project", "--uninstall"]) == 0
    assert all(not p.exists() for p in files)
