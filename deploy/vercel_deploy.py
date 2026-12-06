#!/usr/bin/env python3
"""Deploy a static export directory to Vercel through the REST API.

Why this exists instead of `vercel deploy`: on this machine every Vercel CLI
command that writes to the API dies with `fetch failed` or a connection timeout
(the CLI cannot reach api.vercel.com), while plain HTTPS from Python works fine.
The CLI also creates an empty deployment when it dies part way, which silently
steals the production alias and leaves the public URL at 404.

So the deploy uses the documented REST endpoints, and afterwards it checks the
public domain. If the domain does not serve the new build, the alias is pointed
at the new deployment explicitly - that is the step the CLI was losing.

Usage:
    python -X utf8 deploy/vercel_deploy.py --dir site
    python -X utf8 deploy/vercel_deploy.py --dir site --dry-run

Credentials, in order of preference:
    1. the VERCEL_TOKEN environment variable
    2. the token the Vercel CLI already stores after `vercel login`

The token is never printed. Exit code is 0 only when the public domain serves
the deployment that was just created.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

API = "https://api.vercel.com"
ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = ROOT / "deploy" / "vercel.project.json"
DEFAULT_DOMAIN = "prism-khaki-three.vercel.app"


# --- credentials and project link -------------------------------------------


def load_token() -> str:
    token = os.environ.get("VERCEL_TOKEN", "").strip()
    if token:
        return token
    candidates: list[Path] = []
    if os.name == "nt":
        for var in ("APPDATA", "LOCALAPPDATA"):
            base = os.environ.get(var)
            if base:
                candidates.append(Path(base) / "com.vercel.cli" / "Data" / "auth.json")
                candidates.append(Path(base) / "com.vercel.cli" / "auth.json")
    candidates.append(Path.home() / ".local" / "share" / "com.vercel.cli" / "auth.json")
    candidates.append(Path.home() / ".vercel" / "auth.json")
    for path in candidates:
        if not path.is_file():
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        found = (data.get("token") or "").strip()
        if found:
            return found
    raise SystemExit(
        "no Vercel token found: set VERCEL_TOKEN, or run `vercel login` first"
    )


def load_project(config: Path) -> tuple[str, str, str]:
    if not config.is_file():
        raise SystemExit(f"missing project link: {config}")
    data = json.loads(config.read_text(encoding="utf-8"))
    try:
        return data["projectId"], data["orgId"], data.get("projectName", "prism")
    except KeyError as exc:
        raise SystemExit(f"{config} is missing {exc.args[0]}") from None


# --- HTTP -------------------------------------------------------------------


def call(
    method: str,
    url: str,
    token: str,
    body: bytes | None = None,
    headers: dict[str, str] | None = None,
    timeout: int = 120,
) -> dict:
    request = urllib.request.Request(url, method=method, data=body)
    request.add_header("Authorization", f"Bearer {token}")
    for key, value in (headers or {}).items():
        request.add_header(key, value)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read()
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:400]
        raise SystemExit(
            f"{method} {url.split('?')[0]} -> HTTP {exc.code}: {detail}"
        ) from None
    except urllib.error.URLError as exc:
        raise SystemExit(f"{method} {url.split('?')[0]} -> {exc.reason}") from None
    if not raw:
        return {}
    try:
        return json.loads(raw)
    except ValueError:
        return {}


def public_get(url: str, timeout: int = 30) -> tuple[int, bytes]:
    request = urllib.request.Request(url, method="GET")
    request.add_header("Cache-Control", "no-cache")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as exc:
        return exc.code, b""
    except urllib.error.URLError:
        return 0, b""


# --- deploy -----------------------------------------------------------------


def collect(root: Path) -> list[tuple[str, Path]]:
    files: list[tuple[str, Path]] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        if rel.startswith(".vercel/") or rel == ".vercel":
            continue
        files.append((rel, path))
    return files


def upload_all(
    files: list[tuple[str, Path]], token: str, team: str
) -> list[dict[str, object]]:
    entries: list[dict[str, object]] = []
    for rel, path in files:
        blob = path.read_bytes()
        digest = hashlib.sha1(blob).hexdigest()
        call(
            "POST",
            f"{API}/v2/files?teamId={team}",
            token,
            body=blob,
            headers={
                "x-vercel-digest": digest,
                "Content-Type": "application/octet-stream",
            },
        )
        entries.append({"file": rel, "sha": digest, "size": len(blob)})
        print(f"  uploaded {rel} ({len(blob)} B)")
    return entries


def wait_ready(
    token: str, team: str, project_id: str, deployment_id: str, timeout: int = 300
) -> tuple[str, str]:
    deadline = time.time() + timeout
    last = "UNKNOWN"
    while time.time() < deadline:
        data = call(
            "GET",
            f"{API}/v6/deployments?projectId={project_id}&teamId={team}&limit=12",
            token,
        )
        for item in data.get("deployments", []):
            if item.get("uid") == deployment_id:
                last = item.get("readyState") or last
                if last in {"READY", "ERROR", "CANCELED"}:
                    return last, item.get("url") or ""
                break
        time.sleep(5)
    return f"TIMEOUT({last})", ""


def point_alias(token: str, team: str, deployment_id: str, domain: str) -> None:
    call(
        "POST",
        f"{API}/v2/deployments/{deployment_id}/aliases?teamId={team}",
        token,
        body=json.dumps({"alias": domain}).encode(),
        headers={"Content-Type": "application/json"},
    )
    print(f"  alias {domain} -> {deployment_id}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir", default="site", help="static export directory")
    parser.add_argument("--config", default=str(DEFAULT_CONFIG))
    parser.add_argument("--domain", default=DEFAULT_DOMAIN)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    root = Path(args.dir)
    if not root.is_absolute():
        root = (Path.cwd() / root).resolve()
    if not (root / "index.html").is_file():
        raise SystemExit(f"{root} has no index.html - is this a static export?")

    files = collect(root)
    total = sum(path.stat().st_size for _, path in files)
    print(f"{root}: {len(files)} files, {total} B")

    if args.dry_run:
        for rel, path in files:
            print(f"  {rel} ({path.stat().st_size} B)")
        return 0

    token = load_token()
    project_id, team, name = load_project(Path(args.config))
    print(f"project {name} ({project_id}) team {team}")

    entries = upload_all(files, token, team)
    created = call(
        "POST",
        f"{API}/v13/deployments?teamId={team}&forceNew=1",
        token,
        body=json.dumps(
            {
                "name": name,
                "project": project_id,
                "target": "production",
                "files": entries,
                "projectSettings": {"framework": None},
            }
        ).encode(),
        headers={"Content-Type": "application/json"},
    )
    deployment_id = created.get("id")
    if not deployment_id:
        raise SystemExit(f"deployment not created: {created}")
    print(f"created {deployment_id}")

    state, url = wait_ready(token, team, project_id, deployment_id)
    print(f"state {state} {url}")
    if state != "READY":
        raise SystemExit(f"deployment did not become READY: {state}")

    domain_url = f"https://{args.domain}"
    config_path = root / "static-config.js"
    if not config_path.is_file():
        raise SystemExit(f"{config_path} is missing - cannot verify the deployed build")
    expected = config_path.read_text(encoding="utf-8").strip()

    def serves_this_build() -> tuple[str, bool]:
        status, body = public_get(domain_url + "/")
        if status != 200 or b"PRISM" not in body:
            return status, False
        _, config_blob = public_get(domain_url + "/static-config.js")
        served = config_blob.decode("utf-8", "replace").strip()
        return served, served == expected

    served, ok = serves_this_build()
    if not ok:
        print(f"  {domain_url} serves {served!r}; repointing the alias")
        point_alias(token, team, deployment_id, args.domain)
        for _ in range(12):
            time.sleep(5)
            served, ok = serves_this_build()
            if ok:
                break
    if not ok:
        # A page that merely contains "PRISM" is not proof: the whole failure
        # mode this script exists for is an alias quietly left on an old build.
        raise SystemExit(
            f"{domain_url} serves {served!r}, expected {expected!r} - alias is stale"
        )

    print(f"live: {domain_url}/ 200 :: {served}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
