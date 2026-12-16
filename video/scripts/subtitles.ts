import { writeFileSync, mkdirSync } from "node:fs";
import { timeline, captions } from "../src/config/timeline";
const stamp = (frame: number) =>
  new Date(Math.round((frame * 1000) / 30))
    .toISOString()
    .slice(11, 23)
    .replace(".", ",");
mkdirSync("output", { recursive: true });
for (const demo of [false, true]) {
  const scenes = timeline.filter((s) => !demo || s.demo);
  const cues = scenes.flatMap((s) =>
    captions(s).map((c) => {
      if (!c.zh?.trim())
        throw Error("Missing Traditional Chinese subtitle: " + s.id);
      const base = s.start - scenes[0].start;
      return {
        scene: s.id,
        from: base + c.from,
        to: base + c.to,
        en: c.text,
        zh: c.zh,
      };
    }),
  );
  const path = "output/ARGUS_" + (demo ? "90sec" : "5min");
  writeFileSync(
    path + ".bilingual.json",
    JSON.stringify({ fps: 30, cues }, null, 2),
  );
  for (const lang of ["en", "zh-TW", "bilingual"]) {
    const lines = cues.map(({ from, to, en, zh }, i) => {
      const body = lang === "en" ? en : lang === "zh-TW" ? zh : en + "\n" + zh;
      return [i + 1, stamp(from) + " --> " + stamp(to), body, ""].join("\n");
    });
    writeFileSync(path + "." + lang + ".srt", lines.join("\n"));
  }
}
