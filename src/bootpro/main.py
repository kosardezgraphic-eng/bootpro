from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication, QFileDialog, QComboBox, QHBoxLayout, QLabel, QListWidget,
    QMainWindow, QMessageBox, QPushButton, QVBoxLayout, QWidget,
)

from bootpro import __version__
from bootpro.core.disks import list_removable_disks
from bootpro.core.iso import IsoEntry, scan_iso_files
from bootpro.boot.windows_iso import IsoInspectionError, inspect_windows_iso
from bootpro.core.ventoy import (
    VentoyPartition, copy_iso_without_overwrite, list_ventoy_partitions,
)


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
        "ventoy_label": "پارتیشن داده Ventoy (فقط کپی فایل)",
        "refresh_ventoy": "بروزرسانی پارتیشن‌ها",
        "copy_iso": "کپی ISO انتخاب‌شده به Ventoy",
        "no_ventoy": "پارتیشن داده Ventoy نصب‌شده و متصل پیدا نشد.",
        "copy_confirm": "فایل ISO بدون فرمت یا پاک‌کردن اطلاعات به این پارتیشن کپی می‌شود. ادامه می‌دهید؟",
        "copy_done": "کپی انجام شد: {}\\nSHA-256: {}",
        "copy_error": "کپی انجام نشد: {}",
        "copy_none": "ابتدا ISO و پارتیشن Ventoy را انتخاب کنید.",
        "fat32_limit": "این فایل بیش از محدودیت ۴ گیگابایتی FAT32 است. از پارتیشن exFAT یا NTFS استفاده کنید.",
        "iso_label": "فایل ISO",
        "windows_media": "ساختار رسانه نصب ویندوز",
        "uefi_structure": "ساختار بوت UEFI x64",
        "bios_structure": "ورودی بوت BIOS",
        "bcd": "فایل BOOT/BCD",
        "sha256": "هش SHA-256",
        "preflight_only": "این بررسی فقط ساختار ISO را کنترل می‌کند و Windows Setup را اجرا نمی‌کند.",
        "backend_missing": "موتور واقعی بوت ISO ویندوز هنوز در این نسخه نصب نشده است.",
        "read_only": "فایل ISO فقط‌خواندنی باز شد؛ هیچ دیسک یا پارتیشنی تغییر نکرد.",
        "folder": "انتخاب پوشه ISO",
        "refresh": "بروزرسانی فلش‌ها",
        "disk": "فلش USB (فقط شناسایی)",
        "mode_info": (
            "حالت UEFI/GPT یا Legacy/MBR را Firmware سیستم تعیین می‌کند؛ BootPro فقط حالت فعلی را تشخیص می‌دهد. "
            "اگر فلش از قبل Ventoy داشته باشد، ISO را بدون فرمت به آن کپی کنید؛ بوت را Ventoy انجام می‌دهد. برای GPT ورودی UEFI فلش را انتخاب کنید؛ برای MBR فقط در صورت پشتیبانی، Legacy/CSM. برای ISO رسمی ویندوز در صورت مشکل حالت عادی، W را برای WIMBOOT بزنید."
        ),
        "count": "تعداد فایل‌های ISO: {}",
        "empty": "پوشه ISO را انتخاب کنید یا فلش را برای مشاهده فایل‌ها اسکن کنید.",
        "safe": "هیچ دیسکی پاک، فرمت یا پارتیشن‌بندی نمی‌شود. کپی ISO فقط با تأیید شما انجام می‌شود و فایل موجود بازنویسی نخواهد شد.",
        "no_disks": "فلش USB شناسایی نشد.",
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
        "ventoy_label": "Ventoy data partition (file copy only)",
        "refresh_ventoy": "Refresh volumes",
        "copy_iso": "Copy selected ISO to Ventoy",
        "no_ventoy": "No mounted existing Ventoy data partition was found.",
        "copy_confirm": "The ISO will be copied to this partition without formatting or deleting existing data. Continue?",
        "copy_done": "Copy complete: {}\\nSHA-256: {}",
        "copy_error": "Copy failed: {}",
        "copy_none": "Select an ISO and a Ventoy partition first.",
        "fat32_limit": "This ISO exceeds FAT32's 4 GiB file-size limit. Use an exFAT or NTFS data partition.",
        "iso_label": "ISO file",
        "windows_media": "Windows installer structure",
        "uefi_structure": "UEFI x64 boot structure",
        "bios_structure": "BIOS boot entry",
        "bcd": "BOOT/BCD file",
        "sha256": "SHA-256",
        "preflight_only": "This checks ISO structure only; it does not launch Windows Setup.",
        "backend_missing": "The real Windows ISO boot backend is not installed in this build.",
        "read_only": "The ISO was opened read-only; no disk or partition was changed.",
        "folder": "Choose ISO folder",
        "refresh": "Refresh USB devices",
        "disk": "USB device (read-only detection)",
        "mode_info": (
            "The system firmware determines UEFI/GPT or Legacy/MBR boot mode; BootPro only detects the active mode. "
            "If the USB already has Ventoy installed, BootPro copies ISOs without formatting; Ventoy performs the boot. Choose the USB's UEFI entry for GPT, or Legacy/CSM for MBR only where supported. For an official Windows ISO, press W in Ventoy for the WIMBOOT fallback if normal mode fails."
        ),
        "count": "ISO files: {}",
        "empty": "Choose an ISO folder or scan a USB device to list its files.",
        "safe": "No disk is erased, formatted, or partitioned. ISO copying requires your confirmation and never overwrites an existing file.",
        "no_disks": "No USB devices detected.",
    },
}


class BootProWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.language = "fa"
        self.iso_root: Path | None = None
        self.iso_entries: list[IsoEntry] = []
        self.ventoy_partitions: list[VentoyPartition] = []
        self.setMinimumSize(760, 520)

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

        self.ventoy_label = QLabel()
        layout.addWidget(self.ventoy_label)
        ventoy_row = QHBoxLayout()
        self.ventoy_box = QComboBox()
        ventoy_row.addWidget(self.ventoy_box, 1)
        self.refresh_ventoy_button = QPushButton()
        self.refresh_ventoy_button.clicked.connect(self.refresh_ventoy)
        ventoy_row.addWidget(self.refresh_ventoy_button)
        self.copy_iso_button = QPushButton()
        self.copy_iso_button.clicked.connect(self.copy_selected_iso)
        ventoy_row.addWidget(self.copy_iso_button)
        layout.addLayout(ventoy_row)

        self.mode_info_label = QLabel()
        self.mode_info_label.setWordWrap(True)
        self.mode_info_label.setStyleSheet(
            "padding: 10px; background: #e8f1fb; color: #17324d; border-radius: 6px"
        )
        layout.addWidget(self.mode_info_label)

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
        self.refresh_ventoy()

    def t(self, key: str) -> str:
        return TEXT[self.language][key]

    def apply_language(self) -> None:
        self.setWindowTitle(self.t("title") + f"  v{__version__}")
        self.heading.setText(self.t("title"))
        self.safe_label.setText(self.t("safe"))
        self.disk_label.setText(self.t("disk"))
        self.mode_info_label.setText(self.t("mode_info"))
        self.refresh_button.setText(self.t("refresh"))
        self.ventoy_label.setText(self.t("ventoy_label"))
        self.refresh_ventoy_button.setText(self.t("refresh_ventoy"))
        self.copy_iso_button.setText(self.t("copy_iso"))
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

    def refresh_ventoy(self) -> None:
        self.ventoy_box.clear()
        self.ventoy_partitions = []
        try:
            self.ventoy_partitions = list_ventoy_partitions()
            for partition in self.ventoy_partitions:
                label = partition.label or "Ventoy"
                self.ventoy_box.addItem(
                    f"{partition.mountpoint} — {label} ({partition.filesystem})",
                    str(partition.mountpoint),
                )
            if not self.ventoy_partitions:
                self.ventoy_box.addItem(self.t("no_ventoy"), "")
        except Exception as exc:
            self.ventoy_box.addItem(f"Detection error: {exc}", "")

    def copy_selected_iso(self) -> None:
        row = self.iso_list.currentRow()
        destination = self.ventoy_box.currentData()
        if row < 0 or row >= len(self.iso_entries) or not destination:
            QMessageBox.information(self, self.t("title"), self.t("copy_none"))
            return
        selected_partition = next(
            (part for part in self.ventoy_partitions
             if str(part.mountpoint) == str(destination)),
            None,
        )
        if (
            selected_partition
            and selected_partition.filesystem.casefold() in {"vfat", "fat", "fat32"}
            and self.iso_entries[row].size_bytes >= 4 * 1024 ** 3
        ):
            QMessageBox.warning(self, self.t("copy_iso"), self.t("fat32_limit"))
            return
        answer = QMessageBox.question(
            self, self.t("copy_iso"), self.t("copy_confirm"),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            result = copy_iso_without_overwrite(self.iso_entries[row].path, destination)
        except Exception as exc:
            QMessageBox.warning(
                self, self.t("copy_iso"), self.t("copy_error").format(exc)
            )
            return
        QMessageBox.information(
            self, self.t("copy_iso"),
            self.t("copy_done").format(result.destination, result.sha256),
        )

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
        status = yes if report.is_windows_installer else no
        lines = [
            f"{self.t('iso_label')}: {report.path.name}",
            f"{self.t('windows_media')}: {status}",
            f"{self.t('uefi_structure')}: {yes if report.uefi_x64_ready else no}",
            f"{self.t('bios_structure')}: {yes if report.legacy_bios_ready else no}",
            f"{self.t('bcd')}: {yes if report.boot_bcd else no}",
            f"{self.t('sha256')}: {report.sha256}",
            "",
            self.t("preflight_only"),
            self.t("backend_missing"),
            self.t("read_only"),
        ]
        QMessageBox.information(self, self.t("inspect_result"), "\n".join(lines))


def main() -> None:
    app = QApplication(sys.argv)
    window = BootProWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
