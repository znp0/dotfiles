# CachyOS setup

## Dual-booting with Windows

For more details, see `_docs/dual-boot/CachyOS_Windows.md`.

## Bootstrap

Run bootstrap as your normal user for package installation, config deployment, and login-shell setup. Individual steps use `sudo` when needed.

```bash
linux/bootstrap.sh
```

You can rerun any step independently, without installing packages or changing your login shell when you only want to update configs:

```bash
linux/_scripts/setup/install-packages.sh
linux/_scripts/setup/link-configs.sh
linux/_scripts/setup/configure-onlyoffice.sh
linux/_scripts/setup/setup-shell.sh
```

`configure-onlyoffice.sh` sets ONLYOFFICE's system title bar while preserving its other local settings. Close ONLYOFFICE before running it so the application does not overwrite the change on exit.

`link-configs.sh` reads `configs.toml` using Python 3.11+ (included in the package list), validates all entries, and skips existing symlinks that already point to the right source. Conflicting destinations are moved into timestamped `<destination>.dotfiles-backup.*` directories alongside the destination; the backup path is printed. Copy and merge operations prepare the replacement before backing up the original. Merge preserves unrelated files and skips configs whose supplied files already match. System destinations, including `/var/lib/noctalia-greeter`, are deployed with `sudo`.

List apps that use all defaults under `defaults`, before any table headers. Use named tables only for apps with overrides. For each app without an explicit `source`, the script looks for a directory at `linux/<app>` and `shared/<app>`. Exactly one must exist; missing sources stop deployment, and ambiguous sources require an explicit repository-relative `source`. Define each app in either `defaults` or a named table, without repeating it in both.

```toml
defaults = ["kitty", "bat", "btop", "keyd", "niri", "noctalia", "nvim"]

[mangohud]
destination = "~/.config/MangoHud"

[zed]
files = ["settings.json", "keymap.json", "tasks.json"]
```

The default destination is `$XDG_CONFIG_HOME/<source basename>` or `~/.config/<source basename>`, and the default method is `symlink` (also supported: `copy` and `merge`). Use array tables such as `[[zsh]]` when an app needs multiple deployment entries. Explicit sources also support unusual paths, such as `linux/sushi/plugins-1`.

The Zed entry above finds `shared/zed` and links only the three listed files into its config directory while leaving its other files alone. Each `files` path is relative to both the source and destination directories. Omit `files` to deploy the whole source.

Use `dot sync-config` from any directory to run the same deployment. Pass app names to sync only those apps, or a source path from `configs.toml` (including a path expanded from `files`) to select a single entry. An app name such as `zsh` selects all its entries. Unknown names stop the command before any configs change.

```bash
dot sync-config bat           # Install just the bat config.
dot sync-config kitty zed     # Sync selected apps.
dot sync-config linux/zsh/home # Sync one manifest entry.
dot sync-config shared/zed/settings.json # Sync just Zed settings.
dot sync-config --list        # List available apps.
dot sync-config              # Sync all configs.
```

The setup script accepts the same arguments, for example `bash linux/_scripts/setup/link-configs.sh bat`.

To restore a deployment backup, move the current destination aside and move its original entry out of the printed backup directory. Use `sudo` for system paths.

To also install this laptop's CPU cap and automatic AC/battery GPU and display settings, explicitly select its host profile:

```bash
linux/bootstrap.sh --host zen --laptop-power
```

The power settings can also be installed separately without running the full bootstrap:

```bash
sudo bash linux/_scripts/laptop-power/install.sh --host zen
```

## Organization and commands

Directories without a leading `_` contain application configurations. Supporting files are grouped in:

- `_scripts/commands/`: executable scripts you run with `dot <script> [arguments...]`.
- `_scripts/setup/`: setup steps and their shared `_deploy.sh` helper. The leading `_` marks a helper that is sourced, rather than run directly.
- `_scripts/laptop-power/`: the power service helper and installer.
- `_hosts/`: device-specific configuration, selected explicitly with `--host`.
- `_packages/`: package lists and external installation commands.
- `_themes/dev/` and `_themes/desktop/`: independent theme bundles selected by `dot set-theme`.
- `_fonts/`: bundled font files.

`dot` is a Zsh function in `zsh/home/functions.zsh`, loaded by `.zshrc`. It resolves the scripts directory relative to that config, so the repository can live anywhere. No command installation or additional `PATH` entry is needed. Open a new terminal after deploying the Zsh config, or reload the functions:

```zsh
source "$ZDOTDIR/functions.zsh"
```

Run `dot` to list scripts, or `dot <script> [arguments...]` to run one from any directory. Zsh completes script names with `dot <Tab>`. New executable files in `_scripts/commands/` are discovered automatically; no reinstall is needed. For example:

```bash
dot
dot sync-config bat
dot set-theme dev everforest-void
dot set-theme desktop boreal
dot codex-unscope-sessions
```

The function takes precedence over Graphviz's command of the same name; use `command dot` for Graphviz.

## Laptop power

Host settings live in [`_hosts/zen/laptop-power.env`](./_hosts/zen/laptop-power.env). Edit that file to change the desktop user, CPU cap, AC adapter, GPU address, display output, or battery display mode. Use plain, unquoted `KEY=VALUE` lines; the installer validates the six supported settings without executing the file. The service definition lives in [`systemd/laptop-power.service`](./systemd/laptop-power.service), while the helper and installer live in [`_scripts/laptop-power/`](./_scripts/laptop-power/).

Validate a profile and its hardware without installing or changing power settings:

```bash
bash linux/_scripts/laptop-power/install.sh --host zen --check
```

The checks require the configured user, Niri, Intel `intel_pstate` CPU controls, AC adapter, and DRM display output. When present, the GPU must be a PCI display controller with removal and power controls. An absent GPU is allowed on battery because the service removes it there; its class is checked after rescan on AC. These checks do not establish whether detaching a GPU is appropriate for a different machine or whether its display supports the selected custom mode.

To configure another compatible machine, add `_hosts/<profile>/laptop-power.env` with that machine's values and install using `--host <profile>`. Profiles are never selected automatically from the hostname, and laptop power remains opt-in with `--laptop-power` during bootstrap.

- CPU cap: `max_perf_pct=60` on AC and battery.
- Battery: set `eDP-1` to `2560x1600@60`, then remove GPU `0000:03:00.0`.
- AC: restore the GPU, set `power/control=auto`, then select the automatic display mode.

The helper checks AC every two seconds and applies changes at boot, when AC changes, when a niri session starts, and after resume gaps longer than five seconds. Niri commands run as `zen`; sysfs writes run as root. Failed commands are retried.

The installer copies the selected host profile to `/etc/laptop-power/config.env` as a root-owned file. The service loads it through `EnvironmentFile=`. It also copies the helper to `/usr/local/lib/laptop-power/` and the unit to `/etc/systemd/system/`, then enables and restarts the service. Rerun the installer after changing the profile, helper, or unit. The environment file is required; there are no fallback hardware settings in the service definition.

```bash
systemctl status laptop-power.service
journalctl -u laptop-power.service -b
sudo systemctl disable --now laptop-power.service
```

Disabling leaves the current settings in place. To restore the defaults:

```bash
echo 100 | sudo tee /sys/devices/system/cpu/intel_pstate/max_perf_pct
echo 1 | sudo tee /sys/bus/pci/rescan
echo auto | sudo tee /sys/bus/pci/devices/0000:03:00.0/power/control
niri msg output eDP-1 mode auto
```

PCI removal detaches the GPU and may interrupt applications or displays using it. It does not guarantee physical power-off; see the [kernel documentation](https://docs.kernel.org/PCI/sysfs-pci.html).

## Set themes

Dev and desktop themes are selected independently. In Zsh, run these commands from any directory:

```bash
dot set-theme dev everforest-void
dot set-theme desktop boreal
dot set-theme --list
dot set-theme dev --list
dot set-theme desktop --list
```

You can also run `linux/_scripts/commands/set-theme <dev|desktop> <theme_name>` directly from the repository. The old single-theme argument is no longer accepted; each switch requires an explicit group.

| Group | Owns | Bundle location |
| --- | --- | --- |
| `dev` | Zed, Neovim, Kitty, btop, and terminal colors used by CLI tools | `_themes/dev/<name>/` |
| `desktop` | Noctalia, Niri borders and layout styling, GTK colors generated by Noctalia, and wallpaper settings | `_themes/desktop/<name>/` |

Dev themes include `boreal`, `everforest-void`, and `vesper`; desktop themes include `boreal` and `vesper`. Dev bundles contain `kitty.conf`, `btop.theme`, `nvim.lua` (the Base46 theme name), and `zed.json` (the Zed theme name). Boreal currently uses the Everforest Void editor themes, which share its dev palette. Zed's custom theme definitions are included in `shared/zed/themes/`. Desktop bundles contain `niri.kdl`, `noctalia.toml`, and an optional `noctalia.json` custom palette.

Dev switches update the Kitty, btop and Neovim theme links and only the top-level `theme` setting in `shared/zed/settings.json`, preserving comments and other preferences. If Zed has a separate settings file under `${XDG_CONFIG_HOME:-$HOME/.config}/zed/`, its theme preference is also updated while preserving its local settings. Dev switches leave desktop configs and Noctalia overrides untouched. Restart Neovim and btop after switching; reload Kitty's config with `Ctrl+Shift+F5`. Zed watches its settings file. CLI tools using ANSI colors, including Starship and fzf, follow Kitty's palette; bat uses its `ansi` theme so previews follow it too.

Deploy configs with `linux/_scripts/setup/link-configs.sh` when setting up these changes, or run `dot sync-config zed bat` for just those apps.

Desktop switches leave editor and terminal configs untouched. Keep Noctalia templates limited to desktop applications (currently GTK3 and GTK4); enabling templates for dev tools would give Noctalia control of their colors again. Cursor, fonts, greeter and boot styling remain in their existing desktop config directories and are independent of dev switches.

When a desktop theme includes a Noctalia config, switching (or reapplying) it backs up and clears **all GUI overrides**, so settings from the previous desktop theme do not carry over. It replaces `settings.toml` with an empty file so Noctalia's file watcher also clears cached overrides; deleting the file alone leaves those cached values active. Noctalia reloads when running; otherwise, the config is prepared for its next launch. Later GUI changes can create new overrides. Empty override files are not backed up again. Dev switches never clear these overrides.

Backups are timestamped files in `noctalia/theme-switch-backups/` under `${NOCTALIA_STATE_HOME:-${XDG_STATE_HOME:-$HOME/.local/state}}`. The script prints the backup path. Other Noctalia state is preserved.

To restore a backup, replace the example path below with the printed backup path:

```bash
state_root="${NOCTALIA_STATE_HOME:-${XDG_STATE_HOME:-$HOME/.local/state}}"
cp -- /path/to/settings.TIMESTAMP.UNIQUE.toml "$state_root/noctalia/settings.toml"
noctalia msg config-reload # Only needed if Noctalia is running.
```

Restoring brings back GUI overrides; the next desktop theme switch backs them up and clears them again.

## Font and Cursor

> [!TIP]
>
> Use `nwg-look` for easier GTK settings tweaking.

### Font

#### Installation

Place fonts in `~/.local/share/fonts` then run:

```bash
fc-cache -fv
```

> [!TIP]
>
> Dank Mono P is my patched version of Dank Mono, with added Vietnamese glyphs and Nerd Font icons, and fixes for ligature rendering issues.

#### Other fonts I use

- Inter: https://fonts.google.com/specimen/Inter
- Maple Mono: https://github.com/subframe7536/maple-font.
- More nerd fonts: https://github.com/ryanoasis/nerd-fonts.

### Cursor

#### Installation

Place cursor themes in `/usr/share/icons` then config your DE/WM.

#### Awesome cursor themes

- Bibata: https://github.com/ful1e5/Bibata_Cursor.
- Google Dot: https://github.com/ful1e5/Google_Cursor.
- More cursor themes: https://www.gnome-look.org/browse?cat=107&ord=latest.
