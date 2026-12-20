# pergona-deps-mirror

Backup copies of the Midnight build dependencies that Pergona's repositories
(`pergona-node`, `pergona-indexer`, `pergona-client-cli`) download from public registries.
If Midnight deletes or unpublishes one of them, a Pergona build can still be made from here.
Copied on 20 Dec 2026 from the versions locked on each repository's `main`.

Nothing here is used by a normal build: crates.io and npm stay the primary source. Read
`docs/pergona/build-dependencies.md` in `pergona-node` for the full list of Midnight build
dependencies and which mirror covers each.

| Folder | What | Source | Count |
|---|---|---|---|
| `crates/` | every `midnight-*` crate version in the three `Cargo.lock` files | crates.io | 42 `.crate` files, 19 MB |
| `npm/` | every `@midnight-ntwrk/*`, `@midnightntwrk/*` and `@shieldedtech/*` package in `pergona-node/util/toolkit-js/package-lock.json` and `pergona-indexer/qa/tests/bun.lock` | registry.npmjs.org | 80 tarballs |

Each folder has `MANIFEST.txt` (name, version, source URL, lockfile hash) and `SHA256SUMS`. Every
file was checked against the hash in the lockfile that pins it.

The git dependencies are mirrored as repositories of their own, pinned by commit in `Cargo.toml`:
`pergonalabs/midnight-ledger`, `pergonalabs/rust-yamux` and `pergonalabs/parity-db`.

## Building without crates.io's copy

```bash
python3 scripts/cargo-patch-config.py /tmp/pergona-crates > /tmp/pergona-crates.toml
cd ../pergona-node
cargo --config /tmp/pergona-crates.toml build --release -p pergona-node
```

The script unpacks every crate and prints a `[patch.crates-io]` table with one entry per version
(renamed with `package =`). Cargo warns that the versions another repository locks are unused;
that is expected. `Cargo.lock` changes source for the patched crates, so drop `--locked`.

## Installing npm packages without the registry

```bash
scripts/npm-cache-add.sh            # adds every tarball to the npm cache by integrity hash
cd ../pergona-node/util/toolkit-js && npm ci --prefer-offline
```

## Installing with bun (pergona-indexer `qa/tests`)

bun has no npm cache to fill, so serve `npm/` as a local registry for the three scopes:

```bash
python3 scripts/serve-npm.py &      # http://127.0.0.1:4873/
cd ../pergona-indexer/qa/tests
cat >> bunfig.toml <<'TOML'
[install.scopes]
"@midnight-ntwrk" = "http://127.0.0.1:4873/"
"@midnightntwrk" = "http://127.0.0.1:4873/"
"@shieldedtech" = "http://127.0.0.1:4873/"
TOML
NO_PROXY=127.0.0.1 bun install --frozen-lockfile
```

bun checks each tarball against the integrity hash in `bun.lock`, so a wrong file fails the
install. Every other package still comes from npm.

## Updating

When a repository bumps a `midnight-*` crate or a Midnight npm package, download the new version
into the matching folder, regenerate `SHA256SUMS` and the manifest, and commit.
