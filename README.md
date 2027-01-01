# BootPro

Cross-platform multiboot USB project for Windows and Linux.

> **Development status:** early foundation / preview. This branch provides a bilingual desktop shell, ISO discovery, removable-disk inventory and GRUB menu generation. It does **not yet write partition tables or install a bootloader**. Do not use it to prepare production USB media yet.

## Planned workflow
1. Select a removable USB device.
2. Choose MBR (Legacy BIOS + compatible UEFI) or GPT (UEFI).
3. Install the BootPro boot files while preserving an ISO data partition.
4. Copy any number of ISO images into `/ISO` (subfolders supported).
5. Boot and select an image from the generated menu.

## Run from source
- Python 3.10+
- `python -m venv .venv`
- Activate the environment
- `pip install -e .`
- `bootpro`

## Safety
Disk-writing support is intentionally not enabled in this preview. Device inventory is read-only. Windows ISO boot requires a dedicated chainloading implementation; generic GRUB loopback is not a reliable Windows installer solution. Secure Boot signing and firmware-specific testing are also pending.

## Build
GitHub Actions builds Windows and Linux desktop artifacts on pushes and tags.
