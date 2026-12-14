"""ide-sync 명령어."""
from pathlib import Path


def cmd_ide_sync():
    from stoke.ide.vscode import (
        find_stoke_projects,
        make_project_settings,
        write_project_settings,
        make_workspace_file,
        write_workspace_file,
    )

    root = Path.cwd()
    print(f"Scanning for stoke projects under {root}...")
    projects = find_stoke_projects(root)

    if not projects:
        print("No stoke projects found.")
        workspace_path = root / f"{root.name}.code-workspace"
        if workspace_path.exists():
            workspace_path.unlink()
            print(f"Removed: {workspace_path}")
        return

    print(f"Found {len(projects)} project(s):")
    for project_path in projects:
        try:
            print(f"  {project_path.relative_to(root)}")
        except ValueError:
            print(f"  {project_path}")

    settings_path, _ = write_project_settings(root, make_project_settings())
    print(f"\nGenerated: {settings_path}")

    workspace_path = write_workspace_file(root, make_workspace_file(projects, root))
    print(f"Generated: {workspace_path}")
    print(f"\nOpen in VSCode: {workspace_path}")
