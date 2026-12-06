import argparse
import json
import sys
import subprocess
from pathlib import Path

from rich.console import Console
from rich.text import Text

from . import lunaapi

console = Console()


def build_parser():
    parser = argparse.ArgumentParser(prog="luna", description="Luna package manager")
    commands = parser.add_subparsers(dest="command", required=True)
    install = commands.add_parser("install", help="build and install packages or a lunafile")
    install.add_argument("packages", nargs="+")
    add = commands.add_parser("add", help="register a package source")
    add.add_argument("name")
    add.add_argument("url")
    add.add_argument("compile_cmd")
    add.add_argument("config_cmd", nargs="?", default="")
    add.add_argument("install_cmd", nargs="?", default="")
    commands.add_parser("list", help="list registered packages")
    commands.add_parser("update", help="update installed packages")
    remove = commands.add_parser("remove", help="remove a package")
    remove.add_argument("package")
    sync = commands.add_parser("sync", help="install packages from a JSON lunafile")
    sync.add_argument("file")
    return parser


def log_status(message):
    style = "green" if message.startswith("Installed ") else "cyan"
    console.print(message, style=style, markup=False)


def sync(path):
    with open(path) as stream:
        entries = json.load(stream)
    if not isinstance(entries, list):
        raise ValueError("A lunafile must contain a JSON array")
    for entry in entries:
        if not isinstance(entry, dict) or not entry.get("Name") or not entry.get("URL"):
            raise ValueError("Each lunafile entry must contain Name and URL")
    for entry in entries:
        name = entry["Name"]
        lunaapi.add(name, entry["URL"], entry.get("Compile", ""), entry.get("Config", ""), entry.get("Install", ""))
        lunaapi.install(name, log_cb=log_status)


def main():
    if len(sys.argv) == 2 and Path(sys.argv[1]).is_file():
        sys.argv.insert(1, "sync")
    args = build_parser().parse_args()
    try:
        if args.command == "install":
            for name in args.packages:
                if Path(name).is_file():
                    sync(name)
                else:
                    lunaapi.install(name, log_cb=log_status)
        elif args.command == "add":
            lunaapi.add(args.name, args.url, args.compile_cmd, args.config_cmd, args.install_cmd)
            console.print(f"added {args.name}", style="green", markup=False)
        elif args.command == "remove":
            lunaapi.remove(args.package)
            console.print(f"removed {args.package}", style="green", markup=False)
        elif args.command == "list":
            packages = lunaapi.list_packages()
            if not packages:
                console.print("no packages registered", style="yellow")
            for item in packages:
                status = "installed" if item["installed"] else "not built"
                line = Text(f"  {item['name']}  [")
                line.append(status, style="green" if item["installed"] else "yellow")
                line.append("]")
                console.print(line)
        elif args.command == "update":
            update_output = lunaapi.update_all(log_cb=log_status)
            console.print("\n")
            console.print(f"updated {update_output[0]} packages", style="green")
            for pkg in update_output[1]:
                console.print(f"updated {pkg}", style="blue")
        elif args.command == "sync":
            sync(args.file)
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        console.print(f"error: {error}", style="red", markup=False)
        raise SystemExit(1) from error


if __name__ == "__main__":
    main()
