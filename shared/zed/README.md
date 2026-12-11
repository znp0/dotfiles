# Zed configuration

On Linux, deploy with `linux/_scripts/setup/link-configs.sh` so Zed uses this
directory and its bundled custom themes. Existing local configs are backed up.

`dot set-theme dev <name>` changes only the top-level `theme` preference in
`settings.json`, preserving JSONC comments, formatting and other settings. Zed
watches that file for changes. An existing separate local settings file is also
updated, preserving its other preferences. `dot set-theme desktop <name>` leaves Zed untouched.

The available groups and themes are documented in the
[Linux setup instructions](../../linux/README.md#set-themes).
