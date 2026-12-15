#!/usr/bin/env python3
"""Build the job matrices for .github/workflows/ci.yml.

The package groups mirror edk2's .azurepipelines/templates/pr-gate-build-job.yml,
but every group is built with every toolchain below instead of only the
toolchains the upstream PR gate runs (upstream skips CLANGDWARF and XCODE5).

Writes three JSON matrices (linux, windows, macos) to $GITHUB_OUTPUT.
"""
import argparse
import json
import os

# key: (runner kind, TOOL_CHAIN_TAG or None for the VS tag, arch list)
TOOLCHAINS = {
    "GCC":          ("linux",   "GCC",        "IA32,X64,AARCH64,RISCV64,LOONGARCH64"),
    "CLANGDWARF":   ("linux",   "CLANGDWARF", "IA32,X64,AARCH64,RISCV64"),
    "CLANGPDB":     ("linux",   "CLANGPDB",   "IA32,X64,AARCH64"),
    "VS":           ("windows", None,         "IA32,X64"),
    "CLANGPDB_WIN": ("windows", "CLANGPDB",   "X64,AARCH64"),
    # Current Xcode can no longer link i386, so XCODE5 is X64 only.
    "XCODE5":       ("macos",   "XCODE5",     "X64"),
}

UNIT_TEST_PKGS = (
    "ArmPkg,ArmPlatformPkg,MdePkg,UefiCpuPkg,MdeModulePkg,NetworkPkg,RedfishPkg,"
    "PcAtChipsetPkg,PrmPkg,ShellPkg,SourceLevelDebugPkg,StandaloneMmPkg,FmpDevicePkg,"
    "FatPkg,UnitTestFrameworkPkg,DynamicTablesPkg,CryptoPkg,IntelFsp2Pkg,"
    "IntelFsp2WrapperPkg,SecurityPkg,ArmVirtPkg,EmulatorPkg,OvmfPkg,UefiPayloadPkg"
)
UNIT_TEST_ARGS = "--disable-all HostUnitTestCompilerPlugin=run HostBasedUnitTestRunner=run"
ALL_TARGETS = "DEBUG,RELEASE,NO-TARGET"

# only: None = every toolchain, "GCC" = GCC only, "GCC_VS" = GCC and VS only
GROUPS = [
    dict(name="GCC_ONLY_UNIT_TEST", pkgs="EmbeddedPkg", targets="NOOPT", archs="X64", extra=UNIT_TEST_ARGS, only="GCC"),
    dict(name="UNIT_TEST", pkgs=UNIT_TEST_PKGS, targets="NOOPT", archs="X64", extra=UNIT_TEST_ARGS, only="GCC_VS"),
    dict(name="GCC_ONLY", pkgs="EmbeddedPkg", targets=ALL_TARGETS, only="GCC"),
    dict(name="ARM_ARMPLATFORM", pkgs="ArmPkg,ArmPlatformPkg", targets=ALL_TARGETS),
    dict(name="MDE_CPU", pkgs="MdePkg,UefiCpuPkg", targets=ALL_TARGETS),
    dict(name="MDEMODULE_DEBUG", pkgs="MdeModulePkg", targets="DEBUG"),
    dict(name="MDEMODULE_RELEASE", pkgs="MdeModulePkg", targets="RELEASE,NO-TARGET"),
    dict(name="NETWORK", pkgs="NetworkPkg,RedfishPkg", targets=ALL_TARGETS),
    dict(name="OTHER", pkgs="ManageabilityPkg,PcAtChipsetPkg,PrmPkg,ShellPkg,SourceLevelDebugPkg,StandaloneMmPkg", targets=ALL_TARGETS),
    dict(name="FMP_FAT_TEST", pkgs="FmpDevicePkg,FatPkg,UnitTestFrameworkPkg,DynamicTablesPkg", targets=ALL_TARGETS),
    dict(name="CRYPTO_PER_ARCH", pkgs="CryptoPkg", targets=None),  # expanded below
    dict(name="CRYPTO_NO_TARGET", pkgs="CryptoPkg", targets="NO-TARGET", only="GCC_VS"),
    dict(name="FSP", pkgs="IntelFsp2Pkg,IntelFsp2WrapperPkg", targets=ALL_TARGETS),
    dict(name="SECURITY", pkgs="SecurityPkg", targets=ALL_TARGETS),
    dict(name="UEFIPAYLOAD_IA32_X64", pkgs="UefiPayloadPkg", targets=ALL_TARGETS, archs="IA32,X64"),
    dict(name="UEFIPAYLOAD_AARCH64_GCC_ONLY", pkgs="UefiPayloadPkg", targets=ALL_TARGETS, archs="AARCH64", only="GCC"),
    dict(name="PLATFORMS", pkgs="ArmVirtPkg,EmulatorPkg,OvmfPkg", targets="NO-TARGET", only="GCC_VS"),
    dict(name="TCGTPM_AARCH64_GCC_ONLY", pkgs="TcgTpmPkg", targets="DEBUG,RELEASE,NO-TARGET,NOOPT", archs="AARCH64", only="GCC"),
]


def allowed(only, key):
    if only is None:
        return True
    if only == "GCC":
        return key == "GCC"
    if only == "GCC_VS":
        return key in ("GCC", "VS")
    raise ValueError(only)


def filter_targets(targets, key):
    # Upstream strips NOOPT and NO-TARGET for toolchains other than GCC and VS:
    # they only build/run tests and checks that GCC and VS already cover.
    if key in ("GCC", "VS"):
        return targets
    return ",".join(t for t in targets.split(",") if t not in ("NOOPT", "NO-TARGET"))


def arch_list(archs, tc_archs):
    # Keep only the archs this toolchain supports.
    supported = tc_archs.split(",")
    return ",".join(a for a in archs.split(",") if a in supported)


def expand_groups(tc_archs):
    for g in GROUPS:
        if g["name"] == "CRYPTO_PER_ARCH":
            # CryptoPkg builds one arch per job to stay within runner disk space.
            for arch in tc_archs.split(","):
                for target in ("DEBUG", "RELEASE"):
                    yield dict(name=f"CRYPTO_{target}_{arch}", pkgs="CryptoPkg", targets=target, archs=arch)
        else:
            yield g


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--vs-tag", default="VS2026")
    args = p.parse_args()

    matrices = {"linux": [], "windows": [], "macos": []}
    for key, (kind, tag, tc_archs) in TOOLCHAINS.items():
        tag = tag or args.vs_tag
        for g in expand_groups(tc_archs):
            if not allowed(g.get("only"), key):
                continue
            targets = filter_targets(g["targets"], key)
            archs = arch_list(g.get("archs") or tc_archs, tc_archs)
            if not targets or not archs:
                continue
            matrices[kind].append({
                "id": f"{key}-{g['name']}",
                "tc": tag,
                "pkgs": g["pkgs"],
                "targets": targets,
                "archs": archs,
                "extra": g.get("extra", ""),
            })

    out = os.environ.get("GITHUB_OUTPUT")
    for kind, jobs in matrices.items():
        print(f"{kind}: {len(jobs)} jobs")
        for j in jobs:
            print(f"  {j['id']}: {j['pkgs']} [{j['targets']}] [{j['archs']}]")
        if out:
            with open(out, "a") as f:
                f.write(f"{kind}={json.dumps(jobs, separators=(',', ':'))}\n")


if __name__ == "__main__":
    main()
