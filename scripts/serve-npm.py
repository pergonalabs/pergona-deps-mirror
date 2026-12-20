#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Serve npm/ as a read-only npm registry, for package managers without an npm cache (bun).

    python3 scripts/serve-npm.py [--port 4873]

Then point the Midnight scopes at it. For pergona-indexer/qa/tests (bun), add to bunfig.toml

    [install.scopes]
    "@midnight-ntwrk" = "http://127.0.0.1:4873/"
    "@midnightntwrk" = "http://127.0.0.1:4873/"
    "@shieldedtech" = "http://127.0.0.1:4873/"

and run `bun install --frozen-lockfile`.

Every other package still comes from the default registry. Only the versions in npm/ exist
here, so the lockfile must pin mirrored versions; integrity hashes come from MANIFEST.txt and
match the lockfiles'.
"""

import argparse
import json
import pathlib
import tarfile
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

NPM = pathlib.Path(__file__).resolve().parent.parent / "npm"


def load():
    """name -> version -> (file, integrity, package.json)."""
    integrity = {}
    for line in (NPM / "MANIFEST.txt").read_text().splitlines():
        fields = line.split()
        if len(fields) >= 4:
            integrity[(fields[1], fields[2])] = fields[3]
    packages = {}
    for tgz in sorted(NPM.glob("*.tgz")):
        with tarfile.open(tgz) as tar:
            meta = json.load(tar.extractfile("package/package.json"))
        key = (meta["name"], meta["version"])
        if key not in integrity:
            raise SystemExit(f"{tgz.name}: {key} is not in MANIFEST.txt")
        packages.setdefault(meta["name"], {})[meta["version"]] = (tgz.name, integrity[key], meta)
    return packages


def packument(name, versions, base):
    docs = {}
    for version, (_file, integrity, meta) in versions.items():
        doc = {k: meta[k] for k in ("name", "version", "dependencies", "optionalDependencies",
                                    "peerDependencies", "peerDependenciesMeta", "bin", "engines",
                                    "os", "cpu", "license") if k in meta}
        tail = name.split("/")[-1]
        doc["dist"] = {"tarball": f"{base}/{name}/-/{tail}-{version}.tgz", "integrity": integrity}
        docs[version] = doc
    # A frozen install resolves from the lockfile, so any version can carry the tag.
    latest = sorted(versions)[-1]
    return {"name": name, "versions": docs, "dist-tags": {"latest": latest}}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=4873)
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()
    packages = load()
    base = f"http://{args.host}:{args.port}"

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            path = urllib.parse.unquote(self.path.split("?", 1)[0]).lstrip("/")
            if "/-/" in path:
                # npm follows dist.tarball; bun builds <name>/-/<basename>-<version>.tgz itself.
                name, file = path.split("/-/", 1)
                version = file.removeprefix(name.split("/")[-1] + "-").removesuffix(".tgz")
                entry = packages.get(name, {}).get(version)
                if entry:
                    return self.send(200, (NPM / entry[0]).read_bytes(), "application/octet-stream")
            elif path in packages:
                body = json.dumps(packument(path, packages[path], base)).encode()
                return self.send(200, body, "application/json")
            self.send(404, b'{"error":"not found"}', "application/json")

        def send(self, code, body, kind):
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    count = sum(len(v) for v in packages.values())
    print(f"serving {count} versions of {len(packages)} packages from {NPM} at {base}/", flush=True)
    ThreadingHTTPServer((args.host, args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
