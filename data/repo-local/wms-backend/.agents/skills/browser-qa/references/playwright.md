# Driving the app with Playwright

## Tools

Prefer the **Playwright MCP** tools (`browser_navigate`, `browser_snapshot`, `browser_click`,
`browser_type`, `browser_fill_form`, `browser_select_option`, `browser_press_key`, `browser_take_screenshot`,
`browser_resize`, `browser_tabs`, `browser_console_messages`, `browser_network_requests`,
`browser_evaluate`, `browser_handle_dialog`, `browser_file_upload`, `browser_wait_for`). If they are not
loaded, search for them with ToolSearch (`playwright browser`).

### Setup, when the tools do not exist

`.mcp.json` is gitignored here, so each developer registers the server once. Give the user these two
commands to run from the repo root, then restart Claude Code:

```bash
claude mcp add -s project playwright -- npx -y @playwright/mcp@0.0.83 --browser chromium --isolated --output-dir storage/app/qa/.playwright-mcp
npx -y @playwright/mcp@0.0.83 install-browser chrome-for-testing
```

Why each flag matters:

- **Pinned version** — the MCP only runs the browser revision it was built against; `@latest` silently moves
  to a revision nobody installed. Bump the version in both commands together.
- **`--browser chromium`** — the default is the system Google Chrome at `/opt/google/chrome`, which most
  machines here lack; this uses Playwright's own Chrome for Testing from `~/.cache/ms-playwright`
  (installed by the second command, no root needed).
- **`--isolated`** — a fresh in-memory profile per session: no stale logins or cache between QA runs, and
  two Claude sessions can test at once.
- **`--output-dir`** — snapshots and console logs land in gitignored `storage/app/qa/` instead of a
  `.playwright-mcp/` folder in the repo root.

The browser opens headed so the user can watch; append `--headless` on a machine without a display.

Fallback when the MCP cannot be added: write small Node scripts with the `playwright` library (fetch its
browser first with `npx -y playwright install chromium`), run them from the scratchpad directory, and save
screenshots to the report folder. Scripts lose the interactive look-around,
so take more screenshots.

## Seeing the page

- `browser_snapshot` (accessibility tree) to find elements and read text — use it to act.
- `browser_take_screenshot` to judge anything visual — use it to evaluate. Look at every screenshot you
  take; a layout defect only shows in pixels. Save each one straight into the report folder by passing
  `filename` relative to the repo root, named for what it shows
  (`storage/app/qa/<branch-slug>-<date>/03-confirm-double-click-two-orders.png`).
- Full-page screenshots for long forms and printouts.

## App specifics

- **Login**: `/login`, email + password from `storage/app/admin_password`. Log the limited user in a second
  browser context/tab so you can switch without logging out.
- **Inertia SPA**: navigation does not reload the page. After a click that navigates or submits, wait for
  the new content (`browser_wait_for` on expected text) rather than a fixed delay. Validation errors (422)
  render inline under fields; a 403/404/500 renders an error page or modal.
- **Locale**: the header's language switch posts to `/locale/{en|ar}`; the page then renders RTL.
- **Toasts** disappear after a few seconds: snapshot or screenshot right after the action.
- **Native confirm dialogs** need `browser_handle_dialog`; SweetAlert-style dialogs are ordinary DOM.
- **Printouts** open in a new tab: switch with `browser_tabs`, screenshot the rendered document. For PDFs,
  read the network response or download and inspect it with the `pdf` skill.
- **Direct-URL probes** for permissions: `browser_navigate` to the action's route as the limited user. For
  non-GET routes, `browser_evaluate` a `fetch` with the page's CSRF token
  (`document.querySelector('meta[name=csrf-token]').content`) and `X-Inertia: true`, then read the status.
- **Two-tab races**: open the record in two tabs with `browser_tabs`, act in one, then the other.
- **Double submit**: `browser_click` with `doubleClick: true` on the submit button, then count the rows
  created in the database.
- **Widths**: `browser_resize` to 1440×900, 1024×768, 390×844.
