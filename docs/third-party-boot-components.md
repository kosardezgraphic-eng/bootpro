# Third-party boot components and source obligations

BootPro's boot components are separately built and version-pinned. They are
not merged into the proprietary/application source code by source inclusion;
they are separate boot executables copied to the USB boot partition.

| Component | Pin | License/source note |
|---|---|---|
| GNU GRUB 2 | Ubuntu distribution package used by CI | GPL-licensed. Exact package version and corresponding source/notices must accompany redistributed GRUB binaries. |\n| PyCdlib | Python dependency (minimum 1.14.0) | LGPL-2.1-only. Include the license text and preserve the library's notices in application distributions. |
| iPXE | Commit 12798ec29aa8a64d8675c4378b99f5fe28447afb (v2.0.0) | iPXE files declare GPL-2.0-or-later and/or UBDL. The exact resulting binary license must be obtained with make bin-x86_64-efi/ipxe.efi.licence; do not assume one license applies to every object. |
| wimboot | Commit e5875648bd52a3b915ae54933d9adf8ac763baca (v2.9.0) | GPL-2.0. The official binary is SHA-256 verified and its exact matching source archive is packaged. |

## Build provenance

- scripts/build-ipxe-uefi.sh checks out the pinned iPXE commit, applies a
  local serial-console build configuration, embeds BootPro's local menu
  bootstrap, builds the EFI binary, and archives the exact source commit.
- scripts/fetch-wimboot.sh downloads the official v2.9.0 binary, verifies
  SHA-256 5f067ccdc4d084d5bf77b6c853bd0f8402dfc2b4cd1b103d358993ae97fae8e3,
  checks out the matching source commit, and archives that source.
- The wimboot binary must not be used if the checksum fails.
- The iPXE binary must not be distributed until its generated .licence
  report has been captured and included with the release materials.
- Any GRUB binary must be accompanied by the applicable GPL license text,
  exact corresponding source (or another compliant source offer), and build
  provenance.

## Distribution gate

The source archives and license notices are part of the corresponding
third-party artifacts. A commercial BootPro distribution must preserve the
recipients' rights under each applicable license. Do not remove, hide, or
override those notices, and do not claim that the boot executables are
proprietary BootPro code.
