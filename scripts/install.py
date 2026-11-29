#!/usr/bin/env python3
"""Install owned Warp-style modules and native Herdr composition, without downloads."""

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile

try:
    import tomllib
except ImportError:
    sys.exit("Erro: o instalador requer Python 3.11 ou posterior para validar TOML.")


ROOT = Path(__file__).resolve().parent.parent


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def node(tree, identifier):
    if tree.get("id") == identifier:
        return tree
    for child in tree.get("children", []):
        result = node(child, identifier)
        if result is not None:
            return result
    return None


def make_layout():
    return load_json(ROOT / "layouts/warp-gruvbox.json")


def build(output):
    shutil.copytree(ROOT / "mods", output / "mods")
    for target in (output / "mods").iterdir():
        for helper in (ROOT / "lib").glob("*.js"):
            shutil.copy2(helper, target / helper.name)
        shutil.copy2(ROOT / "licenses/Herdr-Apache-2.0.txt", target / "LICENSE-Herdr-Apache-2.0.txt")
    chrome = output / "mods/warp-chrome"
    for asset in (ROOT / "assets/lucide").iterdir():
        shutil.copy2(asset, chrome / ("LICENSE-Lucide" if asset.name == "LICENSE" else asset.name))
    for asset in (ROOT / "assets/own").iterdir():
        shutil.copy2(asset, chrome / asset.name)
    for name in ["terminal", "folder"]:
        shutil.copy2(ROOT / f"assets/warp/{name}.svg", chrome / f"warp-{name}.svg")
    shutil.copy2(ROOT / "licenses/Warp-AGPL-3.0.txt", chrome / "LICENSE-Warp-AGPL-3.0.txt")
    for name in ["fonts", "themes", "layouts"]:
        shutil.copytree(ROOT / name, output / name)
    shutil.copytree(ROOT / "licenses", output / "licenses/herdr-warp")
    (output / "integrations").mkdir()
    shutil.copy2(ROOT / "runtime/resume.py", output / "integrations/resume.py")


def require_supported_app(metadata):
    if not shutil.which("herdr-app"):
        raise ValueError("Instale o Herdr App antes de aplicar esta personalização.")
    result = subprocess.run(["herdr-app", "--version"], capture_output=True, text=True, check=True)
    import re
    match = re.search(r"\b(\d+)\.(\d+)\.(\d+)\b", result.stdout)
    minimum = tuple(map(int, metadata["minimum_app_version"].split(".")))
    if not match or tuple(map(int, match.groups())) < minimum:
        raise ValueError(f"Esta versão requer Herdr App {metadata['minimum_app_version']} ou posterior.")


def prepare_keys(home, output):
    path = home / "keys.json"
    keys = load_json(path) if path.exists() else {}
    if not isinstance(keys, dict) or not isinstance(keys.get("terminal", {}), dict):
        raise ValueError("keys.json precisa conter um objeto e uma seção terminal válida.")
    keys.setdefault("terminal", {})["ctrl-v"] = "terminal.paste"
    write_json(output / "keys.json", keys)


def disable_notes(text):
    """Change only the root notes boolean, preserving the rest of the TOML text."""
    import re

    original = tomllib.loads(text)
    if "notes" in original and type(original["notes"]) is not bool:
        raise ValueError("herdr-core/config.toml: notes precisa ser true ou false.")
    if original.get("notes") is False:
        return text
    expected = dict(original, notes=False)
    if "notes" not in original:
        result = "notes = false\n" + text
        if tomllib.loads(result) == expected:
            return result
    else:
        # Validate each candidate against the whole document: assignments inside
        # tables or multiline strings must never be mistaken for the root key.
        pattern = r"(?m)^([^\r\n]*?=[ \t]*)true(?=[ \t]*(?:#[^\r\n]*)?\r?$)"
        for match in re.finditer(pattern, text):
            try:
                if tomllib.loads(match.group(1) + "true") != {"notes": True}:
                    continue
                start = match.end() - len("true")
                result = text[:start] + "false" + text[match.end():]
                if tomllib.loads(result) == expected:
                    return result
            except tomllib.TOMLDecodeError:
                continue
    raise ValueError("Não foi possível alterar somente notes em herdr-core/config.toml.")


def check_target(target, home):
    if target.is_symlink() or any(parent.is_symlink() for parent in target.parents
                                  if parent != home.parent and home in parent.parents):
        raise ValueError(f"Destino contém link simbólico: {target}")
    if target.exists() and not target.is_file():
        raise ValueError(f"Destino não é um arquivo: {target}")


def install(output, home, dry_run=False, core_home=None):
    files = sorted(path for path in output.rglob("*") if path.is_file())
    for path in files:
        target = home / path.relative_to(output)
        check_target(target, home)
    core = None
    if core_home is not None:
        core_path = core_home / "config.toml"
        if any(parent.is_symlink() for parent in (core_path, *core_path.parents)):
            raise ValueError(f"Destino contém link simbólico: {core_path}")
        check_target(core_path, core_home)
        previous = core_path.read_bytes() if core_path.exists() else b""
        updated = disable_notes(previous.decode("utf-8")).encode("utf-8")
        if updated != previous:
            mode = stat.S_IMODE(core_path.stat().st_mode) if core_path.exists() else 0o600
            core = (core_path, updated, mode)
    if dry_run:
        print(f"Dry run: {len(files)} arquivos seriam instalados em {home}:")
        for path in files:
            print(f"  {path.relative_to(output)}")
        if core_home is not None:
            action = "definir notes = false" if core else "notes já está false; preservar"
            print(f"Core: {core_home / 'config.toml'} — {action}")
        return None
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    backup = home / "backups" / f"herdr-warp-{stamp}"
    backup.mkdir(parents=True, mode=0o700)
    manifest = {"home": str(home), "previous": [], "new": []}
    # Complete the backup before changing any destination file.
    for path in files:
        relative = path.relative_to(output)
        target = home / relative
        if target.exists():
            saved = backup / relative
            saved.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(target, saved)
            manifest["previous"].append(str(relative))
        else:
            manifest["new"].append(str(relative))
    if core:
        core_path, payload, mode = core
        saved = None
        if core_path.exists():
            saved = "core/config.toml"
            (backup / "core").mkdir()
            shutil.copy2(core_path, backup / saved)
        manifest["core"] = {"path": str(core_path), "previous": saved}
    write_json(backup / "manifest.json", manifest)
    writes = [(home / path.relative_to(output), path.read_bytes(), 0o644) for path in files]
    if core:
        writes.append(core)
    for target, payload, mode in writes:
        target.parent.mkdir(parents=True, exist_ok=True)
        # Atomic replacement of each file avoids partial reads by Herdr's watcher.
        with tempfile.NamedTemporaryFile(dir=target.parent, prefix=".herdr-warp-",
                                         delete=False) as temporary:
            temporary.write(payload)
            temporary_path = Path(temporary.name)
        temporary_path.chmod(mode)
        temporary_path.replace(target)
    print(f"Instalados {len(files)} arquivos em {home}")
    print(f"Backup: {backup}")
    if core_home is not None:
        print(f"Mensagens automáticas desativadas: {core_home / 'config.toml'} (notes = false)")
    return backup


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home", type=Path,
                        default=Path(os.environ.get("HERDR_APP_HOME", "~/.config/herdr-app")).expanduser())
    parser.add_argument("--core-home", type=Path,
                        default=Path(os.environ.get("XDG_CONFIG_HOME") or "~/.config").expanduser() / "herdr-core",
                        help="Diretório do core para definir notes = false (padrão: XDG_CONFIG_HOME/herdr-core ou ~/.config/herdr-core)")
    parser.add_argument("--resume", action="store_true", help="Ativar recuperação local de conversas em Bash/Linux e hooks silenciosos")
    parser.add_argument("--user-home", type=Path, default=Path.home(), help="Home para .bashrc e configurações dos CLIs (com --resume)")
    parser.add_argument("--dry-run", action="store_true", help="Validar e listar sem alterar o destino")
    parser.add_argument("--ctrl-v", action="store_true", help="Mesclar somente Ctrl+V → colar em keys.json")
    parser.add_argument("--activate", action="store_true", help="Ativar o layout após instalar")
    args = parser.parse_args()
    args.home = args.home.expanduser().resolve()
    args.core_home = args.core_home.expanduser().absolute()
    if args.activate and not args.dry_run and not shutil.which("herdr-app"):
        parser.error("--activate requer herdr-app no PATH e uma janela aberta.")
    metadata = load_json(ROOT / "compatibility.json")
    require_supported_app(metadata)
    if args.resume:
        from configure_resume import require_supported_core
        require_supported_core(metadata)
    with tempfile.TemporaryDirectory(prefix="herdr-warp-") as directory:
        work = Path(directory)
        output = work / "output"
        build(output)
        if args.ctrl_v:
            prepare_keys(args.home, output)
        if args.resume:
            from configure_resume import prepare, apply_resume
            changes = prepare(args.home, args.user_home.expanduser().resolve())
        backup = install(output, args.home, args.dry_run, core_home=args.core_home)
        if args.resume:
            if args.dry_run:
                print("Resume: hooks silenciosos Claude/Codex/AGY e bloco Bash seriam configurados.")
            else:
                apply_resume(changes, args.home, args.user_home.expanduser().resolve(), backup)
    if args.activate and not args.dry_run:
        environment = dict(os.environ, HERDR_APP_HOME=str(args.home))
        subprocess.run(["herdr-app", "do", "layout.switch", "--name", "warp-gruvbox"],
                       env=environment, check=True)
    elif not args.dry_run:
        print("Para ativar: herdr-app do layout.switch --name warp-gruvbox")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        sys.exit(f"Erro: {error}")
