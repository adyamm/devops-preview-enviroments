"""Manage local Docker preview environments for a single Jenkins job."""
import argparse
import hashlib
import json
import re
import subprocess
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen


def docker(*args):
    return subprocess.check_output(["docker", *args], text=True).strip()


def key(value):
    return hashlib.sha256(value.encode()).hexdigest()[:16]


def containers(scope, branch_key):
    return docker(
        "ps", "-aq", "--filter", f"label=preview.scope={scope}",
        "--filter", f"label=preview.branch={branch_key}",
    ).splitlines()


def check(container, branch, revision):
    address = docker("port", container, "8080/tcp")
    if not re.fullmatch(r"127\.0\.0\.1:[0-9]+", address):
        raise RuntimeError(f"Unexpected published address: {address}")
    url = f"http://{address}"
    for attempt in range(10):
        try:
            with urlopen(f"{url}/health", timeout=2) as reply:
                healthy = reply.status == 200 and json.load(reply) == {"status": "ok"}
            with urlopen(url, timeout=2) as reply:
                identity = json.load(reply)
            if healthy and identity["branch"] == branch and identity["commit"] == revision:
                return {"url": url, **identity}
        except (URLError, ConnectionError, TimeoutError, ValueError, KeyError):
            pass
        if attempt < 9:
            time.sleep(1)
    raise RuntimeError(f"Health or Git identity check failed: {url}")


def deploy(scope, branch_key, branch, source):
    revision = subprocess.check_output(
        ["git", "-C", source, "rev-parse", "HEAD"], text=True
    ).strip()
    image = f"preview-{scope}:{revision}"
    existing = containers(scope, branch_key)
    for container in existing:
        details = json.loads(docker("inspect", container))[0]
        if (details["State"]["Running"] and
                details["Config"]["Labels"].get("preview.commit") == revision):
            try:
                result = check(container, branch, revision)
            except RuntimeError as error:
                print(f"Existing container failed the check: {error}", flush=True)
                continue
            for old in existing:
                if old != container:
                    docker("rm", "-f", old)
            return dict(result, action="reused", container=container, image=image)

    subprocess.run(["docker", "build", "-t", image, source], check=True)
    name = f"preview-{scope}-{branch_key}-{time.time_ns()}"
    container = docker(
        "run", "-d", "--name", name, "-p", "127.0.0.1::8080",
        "--label", f"preview.scope={scope}", "--label", f"preview.branch={branch_key}",
        "--label", f"preview.commit={revision}", "-e", f"PREVIEW_BRANCH={branch}",
        "-e", f"PREVIEW_COMMIT={revision}", image,
    )
    try:
        result = check(container[:12], branch, revision)
    except (RuntimeError, subprocess.CalledProcessError):
        try:
            subprocess.run(["docker", "logs", "--tail", "20", container], check=False)
        finally:
            docker("rm", "-f", container)
        raise
    for old in existing:
        docker("rm", "-f", old)
    return dict(result, action="deployed", container=container[:12], image=image)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["deploy", "remove"])
    parser.add_argument("branch")
    parser.add_argument("--scope", required=True)
    parser.add_argument("--source", default="source")
    args = parser.parse_args()
    scope = key(args.scope)
    branch_key = key(args.branch)
    if args.action == "remove":
        selected = containers(scope, branch_key)
        for container in selected:
            docker("rm", "-f", container)
        result = {"branch": args.branch, "action": "removed", "containers": selected}
    else:
        result = deploy(scope, branch_key, args.branch, args.source)
    output = json.dumps(result, indent=2, ensure_ascii=False)
    Path("preview-result.json").write_text(output + "\n")
    print(output, flush=True)


if __name__ == "__main__":
    main()
