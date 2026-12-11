# Zen Browser

Set values for these configs in `about:config`:

<table>
  <tr>
    <th>Config</th>
    <th>Value</th>
    <th>Note</th>
  </tr>
  <tr>
    <td><code>zen.view.experimental-no-window-controls</code></td>
    <td>true</td>
    <td>Prevent the toolbar from being expanded on hover. Need to set <code>Bookmarks Toolbar</code> to <code>Never Show</code> by hitting <code>Ctrl+Shift+B</code> first.</td>
  </tr>
  <tr>
    <td><code>zen.workspaces.scroll-modifier-key</code></td>
    <td><code>ctrl</code></td>
    <td>Delete the current value to allow scrolling to cycle through workspaces while hovering on the sidebar without pressing any modifier key.</td>
  </tr>
  <tr>
    <td><code>full-screen-api.warning.timeout</code></td>
    <td>0</td>
    <td>Disable the pop-up message when entering full screen, like "YouTube now uses full screen".</td>
  </tr>
  <tr>
    <td><code>accessibility.typeaheadfind</code></td>
    <td>false</td>
    <td>Disable opening Find automatically when typing a character.</td>
  </tr>
  <tr>
    <td><code>dom.webgpu.enabled</code></td>
    <td>true</td>
    <td>Enable WebGPU and transparency.</td>
  </tr>
  <tr>
    <td><code>zen.widget.linux.transparency</code></td>
    <td>true</td>
    <td rowspan="2">Enable transparency. Allow compositor effects such as Niri's background blur to work.</td>
  </tr>
  <tr>
    <td><code>browser.tabs.allow_transparent_browser</code></td>
    <td>true</td>
  </tr>
</table>
