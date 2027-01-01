from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication, QFileDialog, QComboBox, QHBoxLayout, QLabel, QListWidget,
    QMainWindow, QMessageBox, QPushButton, QVBoxLayout, QWidget,
)

from bootpro import __version__
from bootpro.boot.windows_iso import IsoInspectionError, inspect_windows_iso
from bootpro.boot.windows_stage import (
    WindowsBootStageError,
    stage_windows_boot_payload,
)
from bootpro.core.disks import (
    BootPartition, list_removable_disks, list_removable_partitions,
)
from bootpro.core.usb_updater import UsbUpdateError, update_usb_boot_components
from bootpro.core.iso import IsoEntry, scan_iso_files


TEXT = {
    "fa": {
        "title": "مدیریت فلش چندبوتی BootPro",
        "scan": "اسکن ISOها",
        "inspect": "بررسی ISO انتخاب‌شده",
        "inspect_none": "ابتدا یک فایل ISO را انتخاب کنید.",
        "inspect_error": "بررسی فایل ناموفق بود: {}",
        "inspect_result": "نتیجه بررسی فقط‌خواندنی ISO",
        "yes": "بله",
        "no": "خیر",
        "refresh_usb": "بروزرسانی فلش‌ها",
        "refresh_partitions": "بروزرسانی پارتیشن‌ها",
        "partition_label": "پارتیشن بوت FAT32 روی USB",
        "no_partition": "پارتیشن FAT32 متصل روی فلش USB پیدا نشد.",
        "stage": "آماده‌سازی فایل‌های بوت ویندوز",
        "update": "به‌روزرسانی فایل‌های بوت UEFI",
        "update_confirm": "فقط فایل‌های GRUB UEFI، iPXE و wimboot در مسیرهای رزروشده BootPro به‌روزرسانی می‌شوند. فایل‌های ISO و سایر اطلاعات USB حذف یا تغییر نمی‌کنند. این عملیات MBR/BIOS را به‌روزرسانی نمی‌کند. ادامه می‌دهید؟",
        "update_done": "فایل‌های بوت UEFI به‌روزرسانی شدند:\n{}\nISOها و فایل‌های دیگر دست‌نخورده باقی ماندند.",
        "update_error": "به‌روزرسانی انجام نشد: {}",
        "update_none": "ابتدا یک پارتیشن FAT32 روی USB و پوشه خروجی BootPro-UEFI-USB-Boot-Files را انتخاب کنید.",
        "stage_confirm": (
            "فایل‌های بوت و WinPE سفارشی روی پارتیشن FAT32 کپی می‌شوند و ISO انتخابی "
            "در پوشه ISO پارتیشن NTFS با برچسب BOOTDATA همین فلش ذخیره می‌شود. "
            "فایل هم‌نام متفاوت بازنویسی نمی‌شود؛ هیچ پارتیشنی فرمت یا پاک نمی‌شود. ادامه؟"
        ),
        "stage_done": "WinPE سفارشی نصب شد و ISO با SHA-256 بررسی و در BOOTDATA ذخیره شد.\n{}\nUEFI: {}\nBIOS: {}\nSHA-256 ISO: {}",
        "stage_error": "آماده‌سازی انجام نشد: {}",
        "stage_none": "یک ISO، پارتیشن FAT32 و پارتیشن NTFS با برچسب BOOTDATA روی همان USB لازم است.",
        "custom_wim": "انتخاب WinPE سفارشی BootPro",
        "bootdata_missing": "روی همین USB پارتیشن NTFS متصل با برچسب BOOTDATA پیدا نشد.",
        "bootdata_ambiguous": "چند پارتیشن BOOTDATA روی همین USB پیدا شد؛ فقط باید یکی وجود داشته باشد.",
        "iso_label": "فایل ISO",
        "windows_media": "رسانه نصب ویندوز",
        "uefi_structure": "ساختار بوت UEFI x64",
        "bios_structure": "ورودی بوت BIOS",
        "bcd": "فایل BOOT/BCD",
        "boot_sdi": "فایل BOOT/BOOT.SDI",
        "boot_wim": "فایل SOURCES/BOOT.WIM",
        "sha256": "هش SHA-256",
        "preflight_only": "این بررسی فقط ساختار ISO را کنترل می‌کند و Windows Setup را اجرا نمی‌کند.",
        "backend_missing": "موتور نهایی بوت و اجرای Windows Setup هنوز تکمیل نشده است.",
        "read_only": "ISO فقط‌خواندنی بررسی شد؛ هیچ دیسک یا پارتیشنی تغییر نکرد.",
        "folder": "انتخاب پوشه ISO",
        "disk": "دیسک‌های USB شناسایی‌شده (فقط‌خواندنی)",
        "count": "تعداد فایل‌های ISO: {}",
        "empty": "پوشه ISO را انتخاب کنید تا فایل‌ها فهرست شوند.",
        "safe": (
            "BootPro مستقل از Ventoy است. دیسک‌ها فقط‌خواندنی شناسایی می‌شوند. "
            "در آماده‌سازی، فایل‌های بوت و WinPE سفارشی به FAT32 و ISO به پارتیشن "
            "NTFS با برچسب BOOTDATA روی همان USB کپی می‌شود. هیچ پارتیشنی پاک، "
            "فرمت یا پارتیشن‌بندی نمی‌شود."
        ),
        "no_disks": "فلش USB شناسایی نشد.",
        "fat32_only": "فقط پارتیشن FAT32 روی دیسک USB قابل انتخاب است.",
    },
    "en": {
        "title": "BootPro Multiboot USB Manager",
        "scan": "Scan ISO files",
        "inspect": "Inspect selected ISO",
        "inspect_none": "Select an ISO file first.",
        "inspect_error": "ISO inspection failed: {}",
        "inspect_result": "Read-only ISO inspection result",
        "yes": "Yes",
        "no": "No",
        "refresh_usb": "Refresh USB devices",
        "refresh_partitions": "Refresh partitions",
        "partition_label": "FAT32 boot partition on USB",
        "no_partition": "No mounted FAT32 partition on a USB device was found.",
        "stage": "Stage Windows boot files",
        "update": "Update UEFI boot files",
        "update_confirm": "Only the GRUB UEFI, iPXE and wimboot files in BootPro-reserved paths will be updated. ISO files and all other USB data will be preserved. This does not update the BIOS MBR. Continue?",
        "update_done": "UEFI boot files updated:\n{}\nISO files and all other data were preserved.",
        "update_error": "Update failed: {}",
        "update_none": "Select a FAT32 USB partition and the extracted BootPro-UEFI-USB-Boot-Files folder first.",
        "stage_confirm": (
            "The Windows boot files and customized WinPE will be copied to FAT32. "
            "The selected ISO will be stored under ISO on the NTFS BOOTDATA partition "
            "of the same USB. A different same-name file is never overwritten. "
            "No partition is formatted or erased. Continue?"
        ),
        "stage_done": "Customized WinPE staged and ISO copied to BOOTDATA with SHA-256 verification.\n{}\nUEFI: {}\nBIOS: {}\nISO SHA-256: {}",
        "stage_error": "Staging failed: {}",
        "stage_none": "An ISO, a FAT32 partition, and an NTFS BOOTDATA partition on the same USB are required.",
        "custom_wim": "Choose customized BootPro WinPE",
        "bootdata_missing": "No mounted NTFS BOOTDATA partition was found on this USB.",
        "bootdata_ambiguous": "Multiple BOOTDATA partitions were found on this USB; exactly one is required.",
        "iso_label": "ISO file",
        "windows_media": "Windows installer media",
        "uefi_structure": "UEFI x64 boot structure",
        "bios_structure": "BIOS boot entry",
        "bcd": "BOOT/BCD file",
        "boot_sdi": "BOOT/BOOT.SDI file",
        "boot_wim": "SOURCES/BOOT.WIM file",
        "sha256": "SHA-256",
        "preflight_only": "This checks ISO structure only; it does not launch Windows Setup.",
        "backend_missing": "The final Windows boot and Setup launch engine is not complete yet.",
        "read_only": "The ISO was inspected read-only; no disk or partition was changed.",
        "folder": "Choose ISO folder",
        "disk": "Detected USB devices (read-only)",
        "count": "ISO files: {}",
        "empty": "Choose an ISO folder to list files.",
        "safe": (
            "BootPro is independent of Ventoy. Disk discovery is read-only. "
            "Staging copies boot files and customized WinPE to FAT32 and the ISO "
            "to the NTFS BOOTDATA partition on the same USB. No partition is "
            "erased, formatted, or repartitioned."
        ),
        "no_disks": "No USB devices detected.",
        "fat32_only": "Only FAT32 partitions on USB disks can be selected.",
    },
}


class BootProWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.language = "fa"
        self.iso_root: Path | None = None
        self.iso_entries: list[IsoEntry] = []
        self.boot_partitions: list[BootPartition] = []
        self.removable_partitions: list[BootPartition] = []
        self.setMinimumSize(820, 600)

        root = QWidget()
        layout = QVBoxLayout(root)
        header = QHBoxLayout()
        self.heading = QLabel()
        self.heading.setStyleSheet("font-size: 22px; font-weight: 700")
        header.addWidget(self.heading)
        header.addStretch()
        self.language_box = QComboBox()
        self.language_box.addItem("فارسی", "fa")
        self.language_box.addItem("English", "en")
        self.language_box.currentIndexChanged.connect(self.change_language)
        header.addWidget(self.language_box)
        layout.addLayout(header)

        self.safe_label = QLabel()
        self.safe_label.setWordWrap(True)
        self.safe_label.setStyleSheet(
            "padding: 10px; background: #fff3cd; color: #594300; border-radius: 6px"
        )
        layout.addWidget(self.safe_label)

        self.disk_label = QLabel()
        layout.addWidget(self.disk_label)
        disk_row = QHBoxLayout()
        self.disk_box = QComboBox()
        disk_row.addWidget(self.disk_box, 1)
        self.refresh_button = QPushButton()
        self.refresh_button.clicked.connect(self.refresh_disks)
        disk_row.addWidget(self.refresh_button)
        layout.addLayout(disk_row)

        self.partition_label = QLabel()
        layout.addWidget(self.partition_label)
        partition_row = QHBoxLayout()
        self.partition_box = QComboBox()
        partition_row.addWidget(self.partition_box, 1)
        self.refresh_partitions_button = QPushButton()
        self.refresh_partitions_button.clicked.connect(self.refresh_partitions)
        partition_row.addWidget(self.refresh_partitions_button)
        self.stage_button = QPushButton()
        self.stage_button.clicked.connect(self.stage_selected_iso)
        partition_row.addWidget(self.stage_button)
        self.update_button = QPushButton()
        self.update_button.clicked.connect(self.update_usb_boot_files)
        partition_row.addWidget(self.update_button)
        layout.addLayout(partition_row)

        actions = QHBoxLayout()
        self.folder_button = QPushButton()
        self.folder_button.clicked.connect(self.choose_folder)
        self.scan_button = QPushButton()
        self.scan_button.clicked.connect(self.scan_folder)
        self.inspect_button = QPushButton()
        self.inspect_button.clicked.connect(self.inspect_selected_iso)
        actions.addWidget(self.folder_button)
        actions.addWidget(self.scan_button)
        actions.addWidget(self.inspect_button)
        layout.addLayout(actions)

        self.iso_list = QListWidget()
        layout.addWidget(self.iso_list, 1)
        self.count_label = QLabel()
        layout.addWidget(self.count_label)
        self.setCentralWidget(root)
        self.apply_language()
        self.refresh_disks()
        self.refresh_partitions()

    def t(self, key: str) -> str:
        return TEXT[self.language][key]

    def apply_language(self) -> None:
        self.setWindowTitle(self.t("title") + f"  v{__version__}")
        self.heading.setText(self.t("title"))
        self.safe_label.setText(self.t("safe"))
        self.disk_label.setText(self.t("disk"))
        self.partition_label.setText(self.t("partition_label"))
        self.refresh_button.setText(self.t("refresh_usb"))
        self.refresh_partitions_button.setText(self.t("refresh_partitions"))
        self.stage_button.setText(self.t("stage"))
        self.update_button.setText(self.t("update"))
        self.folder_button.setText(self.t("folder"))
        self.scan_button.setText(self.t("scan"))
        self.inspect_button.setText(self.t("inspect"))
        self.count_label.setText(self.t("count").format(self.iso_list.count()))
        direction = (
            Qt.LayoutDirection.RightToLeft
            if self.language == "fa"
            else Qt.LayoutDirection.LeftToRight
        )
        self.iso_list.setLayoutDirection(direction)
        if self.iso_list.count() == 0:
            self.iso_list.setToolTip(self.t("empty"))

    def change_language(self) -> None:
        self.language = self.language_box.currentData()
        self.apply_language()
        self.refresh_disks()
        self.refresh_partitions()

    def refresh_disks(self) -> None:
        self.disk_box.clear()
        try:
            disks = list_removable_disks()
            for disk in disks:
                self.disk_box.addItem(
                    f"{disk.device} — {disk.name} ({disk.size_gib:.1f} GiB)",
                    disk.device,
                )
            if not disks:
                self.disk_box.addItem(self.t("no_disks"), "")
        except Exception as exc:
            self.disk_box.addItem(f"Detection error: {exc}", "")

    def refresh_partitions(self) -> None:
        self.partition_box.clear()
        self.boot_partitions = []
        try:
            all_partitions = list_removable_partitions()
            self.removable_partitions = all_partitions
            self.boot_partitions = [
                part for part in all_partitions
                if part.filesystem.casefold() in {"vfat", "fat", "fat32"}
            ]
            for part in self.boot_partitions:
                label = part.label or "FAT32"
                self.partition_box.addItem(
                    f"{part.disk_name} | {part.device} | {part.mountpoint} | "
                    f"{label} | {part.size_gib:.1f} GiB",
                    str(part.mountpoint),
                )
            if not self.boot_partitions:
                self.partition_box.addItem(self.t("no_partition"), "")
        except Exception as exc:
            self.partition_box.addItem(f"Detection error: {exc}", "")

    def choose_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, self.t("folder"))
        if folder:
            self.iso_root = Path(folder)
            self.scan_folder()

    def scan_folder(self) -> None:
        if self.iso_root is None:
            QMessageBox.information(self, self.t("title"), self.t("empty"))
            return
        entries = scan_iso_files(self.iso_root)
        self.iso_entries = entries
        self.iso_list.clear()
        for item in entries:
            size_gib = item.size_bytes / (1024 ** 3)
            self.iso_list.addItem(f"{item.relative_path}  ({size_gib:.2f} GiB)")
        self.count_label.setText(self.t("count").format(len(entries)))

    def inspect_selected_iso(self) -> None:
        row = self.iso_list.currentRow()
        if row < 0 or row >= len(self.iso_entries):
            QMessageBox.information(self, self.t("title"), self.t("inspect_none"))
            return
        entry = self.iso_entries[row]
        try:
            report = inspect_windows_iso(entry.path)
        except (IsoInspectionError, OSError) as exc:
            QMessageBox.warning(
                self, self.t("inspect_result"), self.t("inspect_error").format(exc)
            )
            return

        yes, no = self.t("yes"), self.t("no")
        lines = [
            f"{self.t('iso_label')}: {report.path.name}",
            f"{self.t('windows_media')}: {yes if report.is_windows_installer else no}",
            f"{self.t('uefi_structure')}: {yes if report.uefi_x64_ready else no}",
            f"{self.t('bios_structure')}: {yes if report.legacy_bios_ready else no}",
            f"{self.t('bcd')}: {yes if report.boot_bcd else no}",
            f"{self.t('boot_sdi')}: {yes if report.boot_sdi else no}",
            f"{self.t('boot_wim')}: {yes if report.boot_wim else no}",
            f"{self.t('sha256')}: {report.sha256}",
            "",
            self.t("preflight_only"),
            self.t("backend_missing"),
            self.t("read_only"),
        ]
        QMessageBox.information(self, self.t("inspect_result"), "\n".join(lines))

    def update_usb_boot_files(self) -> None:
        mountpoint = self.partition_box.currentData()
        if not mountpoint:
            QMessageBox.information(self, self.t("title"), self.t("update_none"))
            return
        partition = next(
            (part for part in self.boot_partitions
             if str(part.mountpoint) == str(mountpoint)),
            None,
        )
        if partition is None or partition.filesystem.casefold() not in {
            "vfat", "fat", "fat32"
        }:
            QMessageBox.warning(self, self.t("update"), self.t("fat32_only"))
            return
        artifact_folder = QFileDialog.getExistingDirectory(
            self, self.t("update"), str(Path.home())
        )
        if not artifact_folder:
            return
        confirmation = (
            f"{self.t('update_confirm')}\n\n"
            f"USB: {partition.disk_name}\n"
            f"Device: {partition.device}\n"
            f"Partition: {partition.mountpoint}\n"
            f"Partition size: {partition.size_gib:.1f} GiB\n"
            f"Update package: {artifact_folder}"
        )
        answer = QMessageBox.question(
            self, self.t("update"), confirmation,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            result = update_usb_boot_components(partition, artifact_folder)
        except (UsbUpdateError, OSError) as exc:
            QMessageBox.warning(
                self, self.t("update"), self.t("update_error").format(exc)
            )
            return
        details = "\n".join(
            f"{item.relative_path}: {item.size_bytes} bytes, SHA-256 {item.sha256}"
            for item in result.files
        )
        QMessageBox.information(
            self, self.t("update"), self.t("update_done").format(details)
        )

    def stage_selected_iso(self) -> None:
        row = self.iso_list.currentRow()
        mountpoint = self.partition_box.currentData()
        if row < 0 or row >= len(self.iso_entries) or not mountpoint:
            QMessageBox.information(self, self.t("title"), self.t("stage_none"))
            return
        partition = next(
            (part for part in self.boot_partitions
             if str(part.mountpoint) == str(mountpoint)),
            None,
        )
        if partition is None or partition.filesystem.casefold() not in {
            "vfat", "fat", "fat32"
        }:
            QMessageBox.warning(self, self.t("stage"), self.t("fat32_only"))
            return
        iso = self.iso_entries[row]
        data_candidates = [
            part for part in self.removable_partitions
            if part.disk_device == partition.disk_device
            and part.device != partition.device
            and part.filesystem.casefold() == "ntfs"
            and part.label.casefold() == "bootdata"
        ]
        if not data_candidates:
            QMessageBox.warning(self, self.t("stage"), self.t("bootdata_missing"))
            return
        if len(data_candidates) != 1:
            QMessageBox.warning(self, self.t("stage"), self.t("bootdata_ambiguous"))
            return
        data_partition = data_candidates[0]
        custom_wim, _ = QFileDialog.getOpenFileName(
            self, self.t("custom_wim"), str(Path.home()),
            "Windows image (*.wim);;All files (*)",
        )
        if not custom_wim:
            return
        confirmation = (
            f"{self.t('stage_confirm')}\n\n"
            f"USB: {partition.disk_name}\n"
            f"Disk: {partition.disk_device}\n"
            f"FAT32: {partition.device} | {partition.mountpoint}\n"
            f"BOOTDATA: {data_partition.device} | {data_partition.mountpoint}\n"
            f"ISO: {iso.path.name}\n"
            f"Customized WinPE: {custom_wim}"
        )
        answer = QMessageBox.question(
            self, self.t("stage"), confirmation,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            result = stage_windows_boot_payload(
                iso.path, partition, custom_boot_wim=custom_wim,
                boot_data_partition=data_partition,
            )
        except (WindowsBootStageError, IsoInspectionError, OSError) as exc:
            QMessageBox.warning(
                self, self.t("stage"), self.t("stage_error").format(exc)
            )
            return
        files = "\n".join(
            f"{item.destination.name}: {item.size_bytes} bytes"
            for item in result.files
        )
        QMessageBox.information(
            self, self.t("stage"),
            self.t("stage_done").format(
                files, result.ipxe_menu, result.bios_menu, result.iso_sha256
            ),
        )


def main() -> None:
    app = QApplication(sys.argv)
    window = BootProWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
