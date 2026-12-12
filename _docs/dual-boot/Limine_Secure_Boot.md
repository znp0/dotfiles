# Secure Boot: CachyOS + Limine + Windows

For dual-booting CachyOS and Windows on x86-64 UEFI machines, using Limine with `limine-mkinitcpio-hook` and native Linux boot entries. Other distributions and UKI-based setups need different update/signing integration. Firmware menus and disk layouts vary by manufacturer.

## 1. Identify your boot partition

```sh
lsblk -f
findmnt -t vfat
efibootmgr -v
```

Find the EFI System Partition (ESP) containing the Limine executable used by your firmware boot entry. Linux and Windows may share an ESP or use separate ones. Set these variables to match your installation; `/boot` and the filename below are examples:

```sh
ESP=/boot
LIMINE_EFI="$ESP/EFI/limine/limine_x64.efi"
sudo test -f "$LIMINE_EFI"
sudo test -f "$ESP/limine.conf"
```

Use the same paths throughout this guide. Re-set these variables whenever you open a new terminal or return from a reboot. Do not copy someone else's disk names or EFI boot numbers.

## 2. Prepare recovery and keys

Test a CachyOS live USB. If Windows uses BitLocker/device encryption, save its recovery key and suspend protection before changing firmware keys.

```sh
sudo pacman -S --needed sbctl sbsigntools efitools
sudo sbctl status
```

Back up your boot files and current firmware certificates before entering Setup Mode:

```sh
BACKUP="/var/backups/limine-secure-boot-$(date +%Y%m%d-%H%M%S)"
sudo install -d -m 700 "$BACKUP"
sudo tar -C "$ESP" -cf "$BACKUP/boot.tar" .
sudo cp -a /etc/default/limine "$BACKUP/limine.defaults"
efibootmgr -v | sudo tee "$BACKUP/efibootmgr.txt" >/dev/null
for name in PK KEK db dbx; do
  sudo efi-readvar -v "$name" -o "$BACKUP/$name.esl"
done
```

Record the backup location. An internal-disk backup still requires a working recovery USB. A firmware variable that does not exist cannot be exported; check any errors before proceeding.

Create signing keys if `sbctl` has not already been configured:

```sh
sudo sbctl create-keys
```

Existing keys should be reused. Keep `/var/lib/sbctl/keys/` private and out of version control.

## 3. Configure Limine

Edit `/etc/default/limine`, keeping your existing kernel parameters. Set `ESP_PATH` to your actual mount point and enable:

```sh
ENABLE_VERIFICATION=yes
ENABLE_ENROLL_LIMINE_CONFIG=yes
ENABLE_LIMINE_FALLBACK=no
```

Limine verifies kernel/initramfs hashes, and its signed executable protects the configuration checksum. The installed boot hooks must reset enrollment before changes and enroll/sign afterward; check `/etc/boot/hooks/pre.d/10-limine-reset-enroll` and `/etc/boot/hooks/post.d/90-limine-enroll-config`. Snapshot integration must use these hooks too.

For this native Linux boot setup, mask `sbctl`'s generic mkinitcpio kernel-signing hook so it leaves kernel bytes to Limine's hash verification. If `/etc/initcpio/post/sbctl` already exists, inspect it rather than overwrite custom configuration:

```sh
sudo install -d /etc/initcpio/post
sudo ln -s /dev/null /etc/initcpio/post/sbctl
```

Rebuild entries, enroll the configuration checksum, and sign Limine:

```sh
sudo limine-update
sudo limine-enroll-config
sudo sbverify --cert /var/lib/sbctl/keys/db/db.pem "$LIMINE_EFI"
```

Require `Signature verification OK`. Check `limine.conf`: kernel and initramfs paths must include their BLAKE2B hashes (`#...`). EFI chainloads, including Windows, use firmware signature verification. Wallpaper/font paths also need hashes if you want those assets displayed with enforcement active.

## 4. Enroll keys and enable Secure Boot

Reboot into firmware with `systemctl reboot --firmware-setup`, or use your manufacturer's setup key. Enter Secure Boot **Setup Mode**, keep enforcement disabled, and boot back into Linux. Depending on firmware, this can mean **Reset to Setup Mode**, removing the platform key, or using Custom Mode's key-management menu. Consult your device's instructions; disabling Secure Boot alone does not enter Setup Mode. Restoring factory keys does not enroll your own key.

Confirm `sudo sbctl status` reports **Setup Mode: Enabled**, then enroll:

```sh
sudo sbctl enroll-keys --microsoft --firmware-builtin
sudo limine-enroll-config
sudo sbctl status
```

This includes Microsoft certificates for Windows and the firmware's built-in certificates for manufacturer compatibility. **ASUS/Gigabyte exception:** CachyOS documents duplicate-key problems with `--firmware-builtin` on some models; use `sudo sbctl enroll-keys --microsoft` there and consult the vendor if additional OEM certificates are needed. Stop if enrollment fails; do not force past safety checks.

Re-enter firmware and enable Secure Boot. Labels vary: some ASUS firmware uses **Windows UEFI Mode**. Boot Linux through the signed Limine entry, then run `sudo sbctl status`: expect **Secure Boot: Enabled** and **Setup Mode: Disabled**. Test Windows and your next normal kernel update, then resume BitLocker protection if suspended.

## Updates and recovery

Normal updates should use the Limine hooks. After manually editing `limine.conf`, run `sudo limine-enroll-config` before rebooting. After changing boot files, run `sudo limine-update`. Avoid `sbctl-batch-sign` and signing kernels after their hashes have been recorded.

`sbctl verify` can report unsigned native Linux kernels; Limine authenticates them by hash. An unsigned EFI fallback cannot boot with Secure Boot enabled. Do not sign a separate Limine fallback unless it also enforces configuration and file integrity.

If boot fails, disable Secure Boot in firmware. If necessary, boot the CachyOS USB and use `sudo cachy-chroot` to select your installed root and mount its ESP at the correct location. Inside the chroot, check `/etc/default/limine`, run `limine-update`, then `limine-enroll-config`. A config checksum mismatch can prevent booting even with Secure Boot disabled.

References: [CachyOS Secure Boot setup](https://wiki.cachyos.org/configuration/secure_boot_setup/), [Limine Secure Boot](https://github.com/limine-bootloader/limine/blob/v12.x/USAGE.md), [sbctl](https://github.com/Foxboron/sbctl).
