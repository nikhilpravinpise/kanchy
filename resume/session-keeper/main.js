// Starts the session saver (../watch.py) for this window. The saver follows the window and ends with it.
// Nothing else starts it, and it never starts Herdr. Setup: ../README.md.

import { View, div } from "gpui-kit";
import { exec, notify, checking } from "herdr";

// Change these two to where Python and your copy of this repository are.
const PYTHON = "C:/path/to/pythonw.exe";
const START = "C:/path/to/kanchy/resume/start.py";

export default class SessionKeeper extends View {
  init(_props, cx) {
    if (checking()) return;
    cx.spawn(async () => {
      const failed = await exec(PYTHON, ["-I", START]).then((run) => run.code && `exit code ${run.code}`, String);
      if (failed) notify({ title: "Sessions are not being saved", body: `${failed}; see watch.log`, level: "warning" });
    });
  }

  render() {
    return div();
  }
}
