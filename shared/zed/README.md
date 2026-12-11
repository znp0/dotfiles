# Zed configuration

On Linux, run `dot sync-config zed` to link only `settings.json`, `tasks.json`,
and `keymap.json` into `~/.config/zed/`. Existing conflicting files are backed up.
The Zed config directory remains a normal directory; themes, snippets, rules,
and other local files are managed separately. Custom theme definitions stored
in this repository are not installed by the sync command.

`dot set-theme dev <name>` changes only the top-level `theme` preference in
`settings.json`, preserving JSONC comments, formatting and other settings. Zed
watches that file for changes. An existing separate local settings file is also
updated, preserving its other preferences. `dot set-theme desktop <name>` leaves Zed untouched.

The available groups and themes are documented in the
[Linux setup instructions](../../linux/README.md#set-themes).
