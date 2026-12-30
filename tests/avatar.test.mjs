// Clicking the footer circle chooses a photo; right-clicking goes back to the initial.
import { test } from "node:test";
import assert from "node:assert/strict";
import { choosePhoto, removePhoto } from "../mods/factory-sidebar/avatar.js";

function herdr({ chosen = ["C:\\Pictures\\me & you.jpg"], result = { code: 0, stdout: "avatar-42.png\r\n", stderr: "" } } = {}) {
  const calls = { exec: [], shared: [], notify: [] };
  return {
    calls,
    pickFiles: async () => chosen,
    appHome: () => "C:\\Users\\u\\.config\\herdr-app",
    exec: async (command, args) => {
      calls.exec.push([command, ...args]);
      if (result instanceof Error) throw result;
      return result;
    },
    setShared: (key, value) => calls.shared.push([key, value]),
    notify: (note) => calls.notify.push(note),
  };
}

test("the chosen photo is converted and shown", async () => {
  const h = herdr();
  await choosePhoto(h);
  const [command, ...args] = h.calls.exec[0];
  assert.equal(command, "powershell.exe");
  assert.equal(args[args.indexOf("-Source") + 1], "C:\\Pictures\\me & you.jpg");
  assert.match(args[args.indexOf("-File") + 1], /mods\/factory-sidebar\/avatar\.ps1$/);
  assert.match(args[args.indexOf("-Folder") + 1], /data\/factory-sidebar$/);
  assert.deepEqual(h.calls.shared, [["factory.avatar", "data/factory-sidebar/avatar-42.png"]]);
  assert.deepEqual(h.calls.notify, []);
});

test("closing the picker changes nothing", async () => {
  const h = herdr({ chosen: null });
  await choosePhoto(h);
  assert.deepEqual([h.calls.exec, h.calls.shared, h.calls.notify], [[], [], []]);
});

for (const [what, result] of [
  ["a file that cannot be read", { code: 1, stdout: "", stderr: "bad image" }],
  ["a converter that cannot start", new Error("not found")],
]) {
  test(`${what} keeps the old picture and says so`, async () => {
    const h = herdr({ result });
    await choosePhoto(h);
    assert.deepEqual(h.calls.shared, []);
    assert.equal(h.calls.notify.length, 1);
  });
}

test("a picker that fails says so", async () => {
  const h = herdr();
  h.pickFiles = async () => { throw new Error("no picker"); };
  await choosePhoto(h);
  assert.deepEqual(h.calls.shared, []);
  assert.equal(h.calls.notify.length, 1);
});

test("removing the photo brings the initial back", () => {
  const h = herdr();
  removePhoto(h);
  assert.deepEqual(h.calls.shared, [["factory.avatar", null]]);
});
