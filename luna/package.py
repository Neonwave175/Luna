import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from rich.console import Console


def validate_name(name):
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+-]*", name):
        raise ValueError(f"Invalid package name: {name!r}")
    return name


def root_path():
    return Path(os.environ.get("LUNA_ROOT", Path.home() / ".local"))


def recipe_path(name):
    return root_path() / "lunaorigin" / f"{validate_name(name)}.json"


def source_path(name):
    return root_path() / "lunasource" / validate_name(name)


class package:
    def __init__(self, nme, console=None):
        self.name = validate_name(nme)
        self.compile = self.cfg = self.install = self.origin = self.curcom = ""
        self.console = console or Console()

    def jsonparse(self):
        path = recipe_path(self.name)
        if not path.is_file():
            raise FileNotFoundError(f"Package '{self.name}' not found")
        with path.open() as stream:
            data = json.load(stream)
        self.compile = data.get("Compile", "")
        self.cfg = data.get("Config", "")
        self.curcom = data.get("Commit", "")
        self.install = data.get("Install", "")
        self.origin = data.get("URL", "")
        return True

    def get_commit(self):
        if not self.origin:
            raise ValueError(f"Package '{self.name}' has no repository URL")
        result = subprocess.run(["git", "ls-remote", self.origin, "HEAD"], capture_output=True, text=True, check=True)
        parts = result.stdout.split()
        if not parts:
            raise RuntimeError(f"Could not fetch remote commit for {self.name}")
        return parts[0]

    def jsonupdate(self):
        path = recipe_path(self.name)
        path.parent.mkdir(parents=True, exist_ok=True)
        data = {"URL": self.origin, "Commit": self.curcom, "Config": self.cfg, "Compile": self.compile, "Install": self.install}
        with path.open("w") as stream:
            json.dump(data, stream, indent=4)

    def cmpl(self):
        self.jsonparse()
        latest = self.get_commit()
        dest = source_path(self.name)
        if latest == self.curcom and dest.is_dir():
            return
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists():
            shutil.rmtree(dest)
        try:
            subprocess.run(["git", "clone", "--depth", "1", self.origin, str(dest)], check=True)
            actual = subprocess.run(["git", "rev-parse", "HEAD"], cwd=dest, capture_output=True, text=True, check=True).stdout.strip()
            for command in (self.cfg, self.compile):
                if command:
                    subprocess.run(command, cwd=dest, shell=True, check=True)
        except (OSError, subprocess.CalledProcessError):
            shutil.rmtree(dest, ignore_errors=True)
            raise
        self.curcom = actual

    def ins(self):
        dest = source_path(self.name)
        if not dest.is_dir():
            raise FileNotFoundError(f"Source for '{self.name}' not found")
        if self.install:
            subprocess.run(self.install, cwd=dest, shell=True, check=True)
        self.jsonupdate()
