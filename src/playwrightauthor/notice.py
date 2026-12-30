# this_file: src/playwrightauthor/notice.py
"""A small floating note that never blocks the script or takes the focus.

`dialognano.notify_interactive_task()` uses it to say which browser window needs
the user. On macOS it is a floating panel with a button that brings that window to
the front. Elsewhere a separate process shows the plain `dialognano` dialog.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

DEFAULT_BROWSER = "Google Chrome for Testing"
# Engine -> the name that the Dock and the menu bar show.
BROWSERS = {
    "chrome": DEFAULT_BROWSER,
    "cloak": "Chromium (CloakBrowser)",
    "camoufox": "Camoufox",
    "chromium": DEFAULT_BROWSER,
    "firefox": "Nightly (Playwright Firefox)",
}

# argv: title, body, pid of the process that needs the user, debug port (0 = unknown),
# profile folder ("" = unknown). The port or the folder identifies the browser process.
# The panel appears when the browser runs. It closes when the browser quits, or when the
# requesting process ends; in that case it stays for at least MIN_SECONDS, because
# `playwrightauthor browse` ends as soon as the browser is open.
_PANEL_JXA = r"""
ObjC.import('Cocoa');
ObjC.bindFunction('kill', ['int', ['int', 'int']]);
const MIN_SECONDS = 20, WIDTH = 400, PAD = 16, BUTTON = 32;

function browserApp(port, folder) {
  // The oldest process with exactly this folder in its arguments is the browser;
  // the pattern needs an end, or `work` would also find the profile `work2`.
  const pattern = folder.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '( |$)';
  const quoted = "'" + pattern.replace(/'/g, "'\\''") + "'";
  const find = port ? `/usr/sbin/lsof -nP -t -iTCP:${port} -sTCP:LISTEN | head -1`
                    : `/usr/bin/pgrep -o -f -- ${quoted}`;
  const me = Application.currentApplication();
  me.includeStandardAdditions = true;
  try {
    const pid = parseInt(me.doShellScript(find), 10);
    if (pid === $.NSProcessInfo.processInfo.processIdentifier) return null;
    const app = $.NSRunningApplication.runningApplicationWithProcessIdentifier(pid);
    return app.isNil() ? null : app;
  } catch (error) { return null; }
}

function run(argv) {
  const [title, body] = argv, owner = Number(argv[2]);
  const port = Number(argv[3]), folder = argv[4], known = port || folder;
  let browser = null, visible = false, tries = 0;
  const app = $.NSApplication.sharedApplication;
  app.setActivationPolicy($.NSApplicationActivationPolicyAccessory);
  const started = Date.now();

  ObjC.registerSubclass({
    name: 'PlaywrightAuthorNotice',
    methods: {
      'show:': { types: ['void', ['id']], implementation: () => {
        // macOS lets only an active app pass the focus on, and becoming active takes
        // a moment, so `raise:` tries a few times.
        tries = 10;
        app.activateIgnoringOtherApps(true);
        $.NSTimer.scheduledTimerWithTimeIntervalTargetSelectorUserInfoRepeats(
          0.2, target, 'raise:', null, true);
      } },
      'raise:': { types: ['void', ['id']], implementation: timer => {
        if (browser.active || tries-- <= 0) { timer.invalidate; return; }
        if (app.active && app.respondsToSelector('yieldActivationToApplication:'))
          app.yieldActivationToApplication(browser);
        browser.activateWithOptions(3);
      } },
      'close:': { types: ['void', ['id']], implementation: () => app.terminate(null) },
      'tick:': { types: ['void', ['id']], implementation: () => {
        const ended = $.kill(owner, 0) !== 0;
        const old = Date.now() - started > MIN_SECONDS * 1000;
        if ((ended && old) || (browser && browser.terminated)) app.terminate(null);
        if (visible) return;
        if (known) browser = browserApp(port, folder);
        if (browser || !known) { visible = true; panel.orderFrontRegardless; }
      } },
    },
  });
  const target = $.PlaywrightAuthorNotice.alloc.init;

  const text = $.NSTextField.wrappingLabelWithString(body);
  text.preferredMaxLayoutWidth = WIDTH - 2 * PAD;
  const height = Math.ceil(text.intrinsicContentSize.height);
  text.frame = $.NSMakeRect(PAD, PAD + BUTTON + 12, WIDTH - 2 * PAD, height);

  // Titled, closable, utility, non-activating.
  const panel = $.NSPanel.alloc.initWithContentRectStyleMaskBackingDefer(
    $.NSMakeRect(0, 0, WIDTH, height + BUTTON + 12 + 2 * PAD),
    1 | 2 | 16 | 128, $.NSBackingStoreBuffered, false);
  panel.title = title;
  panel.floatingPanel = true;
  panel.hidesOnDeactivate = false;
  panel.collectionBehavior = 1;  // on every Space
  panel.contentView.addSubview(text);

  const button = (label, action, x, width) => {
    const item = $.NSButton.buttonWithTitleTargetAction(label, target, action);
    item.frame = $.NSMakeRect(x, PAD, width, BUTTON);
    panel.contentView.addSubview(item);
  };
  button('Dismiss', 'close:', WIDTH - PAD - 90, 90);
  if (known) button('Show Browser Window', 'show:', WIDTH - PAD - 90 - 178, 170);
  $.NSNotificationCenter.defaultCenter.addObserverSelectorNameObject(
    target, 'close:', $.NSWindowWillCloseNotification, panel);

  const area = $.NSScreen.mainScreen.visibleFrame;
  panel.setFrameTopLeftPoint($.NSMakePoint(
    area.origin.x + area.size.width - WIDTH - 20,
    area.origin.y + area.size.height - 20));
  $.NSTimer.scheduledTimerWithTimeIntervalTargetSelectorUserInfoRepeats(
    1, target, 'tick:', null, true);
  app.run;
}
"""


_helpers: list[subprocess.Popen] = []  # Kept, so that Python does not warn about them.


def requester() -> str:
    """Name the command that opened the browser, for example `pypitrust`."""
    script = Path(sys.argv[0]) if sys.argv and sys.argv[0] else Path()
    if script.name == "__main__.py":
        return script.parent.name
    return script.name if script.name not in ("", "-c", "-m") else "A Python script"


def notice_command(
    message: str, title: str, port: int = 0, profile_dir: str = ""
) -> list[str]:
    """Return the command that shows the note in a process of its own."""
    if sys.platform == "darwin":
        panel = ["/usr/bin/osascript", "-l", "JavaScript", "-e", _PANEL_JXA]
        return [*panel, title, message, str(os.getpid()), str(port), profile_dir]
    helper = str(Path(__file__).with_name("dialognano.py"))
    return [sys.executable, helper, message, title]


def show_notice(message: str, title: str, port: int = 0, profile_dir: str = "") -> bool:
    """Show the note and return at once; also print it, for terminals without a GUI."""
    print(f"\n{title}\n{message}\n", file=sys.stderr, flush=True)
    try:
        helper = subprocess.Popen(
            notice_command(message, title, port, profile_dir),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        _helpers.append(helper)
    except OSError:
        pass  # The printed text is enough to go on.
    return True
