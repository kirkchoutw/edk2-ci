# edk2-ci

每天早上 8 點（台灣時間），把 fork（kirkchoutw/edk2）的 master 同步到 upstream 最新，再用所有 edk2 工具鏈編譯全部 package。

## 運作方式

`.github/workflows/ci.yml` 在兩種情況下執行：每天 00:00 UTC（排程），或手動觸發。

1. 透過 API 重新 enable 自己，避免 public repo 連續 60 天沒有活動時排程被 GitHub 停用。
2. 用 GitHub merge-upstream API，把 fork 的 master fast-forward 到 tianocore/edk2 master。fork master 有自己的 commit 時會失敗。
3. 套用官方 `.azurepipelines/templates/pr-gate-build-job.yml` 的分組，每個工具鏈都編全部 package。
   - container image、Python、Node、cspell 版本都從受測 commit 的 `.azurepipelines` 讀取。

| Key | Runner | TOOL_CHAIN_TAG | Arch |
|---|---|---|---|
| GCC | ubuntu + fedora container | GCC | IA32, X64, AARCH64, RISCV64, LOONGARCH64 |
| CLANGDWARF | ubuntu + fedora container | CLANGDWARF | IA32, X64, AARCH64, RISCV64 |
| CLANGPDB | ubuntu + fedora container | CLANGPDB | IA32, X64, AARCH64 |
| VS | windows | `VS_TAG`（預設 VS2026） | IA32, X64 |
| CLANGPDB_WIN | windows | CLANGPDB | X64, AARCH64 |
| XCODE5 | macos | XCODE5 | X64 |

## 必要設定

Secret `FORK_TOKEN`：fine-grained PAT。
- Repository access：只選 kirkchoutw/edk2。
- Permissions：Contents: Read and write，以及 Workflows: Read and write。upstream 改到 `.github/workflows` 時，沒有 Workflows 權限會同步失敗。

## 手動觸發

```sh
gh workflow run ci.yml -R kirkchoutw/edk2-ci
```

## Repository variables（皆可省略）

| 名稱 | 預設 |
|---|---|
| FORK / UPSTREAM / BRANCH | kirkchoutw/edk2 / tianocore/edk2 / master |
| VS_TAG | VS2026（runner 上沒有 VS2026 時改成 VS2022） |
| WINDOWS_RUNNER / MACOS_RUNNER | windows-2025 / macos-15 |
