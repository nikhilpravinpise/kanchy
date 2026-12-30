// The footer photo: picked with the system's file picker, kept as a small square copy in
// Herdr's data folder (outside the mod, so it is never part of the layout).
export const PHOTO = "factory.avatar";

export async function choosePhoto({ pickFiles, exec, appHome, setShared, notify }) {
  try {
    const chosen = await pickFiles({ prompt: "Use photo" });
    if (!chosen?.length) return;
    const { code, stdout, stderr } = await exec("powershell.exe", [
      "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
      "-File", `${appHome()}/mods/factory-sidebar/avatar.ps1`,
      "-Source", chosen[0], "-Folder", `${appHome()}/data/factory-sidebar`,
    ]);
    const name = stdout.trim();
    if (code !== 0 || !name) throw new Error(stderr);
    setShared(PHOTO, `data/factory-sidebar/${name}`);
  } catch {
    notify({ title: "Could not use that picture", body: "Try a JPG or PNG file.", level: "error" });
  }
}

export function removePhoto({ setShared }) {
  setShared(PHOTO, null);
}
