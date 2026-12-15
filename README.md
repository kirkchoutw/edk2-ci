# edk2-ci

Every day at 08:00 Asia/Taipei, fast-forward the fork (kirkchoutw/edk2) master to the latest upstream master, then build every package with every edk2 toolchain.

## How it works

`.github/workflows/ci.yml` runs daily at 00:00 UTC and on manual dispatch:

1. Re-enables itself through the API, so GitHub does not disable the schedule after 60 days without repository activity.
2. Fast-forwards the fork's master to tianocore/edk2 master with the GitHub merge-upstream API. This fails if the fork's master has commits of its own.
3. Builds every package with every toolchain below, using the package groups of the upstream PR gate (`.azurepipelines/templates/pr-gate-build-job.yml`).
   - The container image and the Python, Node and cspell versions are read from the `.azurepipelines` files of the commit under test.

| Key | Runner | TOOL_CHAIN_TAG | Arch |
|---|---|---|---|
| GCC | ubuntu + fedora container | GCC | IA32, X64, AARCH64, RISCV64, LOONGARCH64 |
| CLANGDWARF | ubuntu + fedora container | CLANGDWARF | IA32, X64, AARCH64, RISCV64 |
| CLANGPDB | ubuntu + fedora container | CLANGPDB | IA32, X64, AARCH64 |
| VS | windows | `VS_TAG` (default VS2026) | IA32, X64 |
| CLANGPDB_WIN | windows | CLANGPDB | X64, AARCH64 |
| XCODE5 | macos | XCODE5 | X64 |

## Required setup

Secret `FORK_TOKEN`: a fine-grained personal access token.
- Repository access: kirkchoutw/edk2 only.
- Permissions: Contents: Read and write, and Workflows: Read and write. Without Workflows, the sync fails whenever upstream changes files under `.github/workflows`.

## Manual run

```sh
gh workflow run ci.yml -R kirkchoutw/edk2-ci
```

## Repository variables (all optional)

| Name | Default |
|---|---|
| FORK / UPSTREAM / BRANCH | kirkchoutw/edk2 / tianocore/edk2 / master |
| VS_TAG | VS2026 (set to VS2022 if the runner has no VS2026) |
| WINDOWS_RUNNER / MACOS_RUNNER | windows-2025 / macos-15 |
