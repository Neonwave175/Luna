import os
import shutil

from . import __version__
from .package import package, root_path, source_path, validate_name


def version():
    return __version__


def set_root(path=""):
    if path:
        os.environ["LUNA_ROOT"] = os.fspath(path)
    else:
        os.environ.pop("LUNA_ROOT", None)


def add(name, url, compile_cmd="", config_cmd="", install_cmd=""):
    pkg = package(name)
    pkg.origin, pkg.compile, pkg.cfg, pkg.install = url, compile_cmd, config_cmd, install_cmd
    pkg.jsonupdate()


def get(name):
    pkg = package(name)
    pkg.jsonparse()
    return {"name": pkg.name, "url": pkg.origin, "commit": pkg.curcom, "config": pkg.cfg,
            "compile": pkg.compile, "install": pkg.install, "installed": bool(pkg.curcom)}


def list_packages():
    directory = root_path() / "lunaorigin"
    if not directory.is_dir():
        return []
    return [get(path.stem) for path in sorted(directory.glob("*.json"))]


def get_remote_commit(url):
    pkg = package("remote")
    pkg.origin = url
    return pkg.get_commit()


def needs_update(name):
    pkg = package(name)
    pkg.jsonparse()
    return bool(pkg.curcom) and (pkg.get_commit() != pkg.curcom or not source_path(name).is_dir())


def install(name, log_cb=None):
    pkg = package(name)
    if log_cb:
        log_cb(f"Building {name}")
    pkg.cmpl()
    pkg.ins()
    if log_cb:
        log_cb(f"Installed {name}")


def remove(name):
    validate_name(name)
    pkg = package(name)
    pkg.jsonparse()
    source = source_path(name)
    binary = root_path() / "luna" / name
    if source.is_symlink() or source.is_file():
        source.unlink()
    elif source.is_dir():
        shutil.rmtree(source)
    if binary.is_file() or binary.is_symlink():
        binary.unlink()
    pkg.curcom = ""
    pkg.jsonupdate()


def update_all(log_cb=None):
    updated = 0
    updated_list = []
    for item in list_packages():
        if item["installed"] and needs_update(item["name"]):
            install(item["name"], log_cb)
            updated += 1
            updated_list.append(item["name"])
    return updated, updated_list
