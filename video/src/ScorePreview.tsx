import { MasterVideo } from "./MasterVideo";
import { timeline } from "./config/timeline";

const scenes = timeline.filter((s) => s.demo && s.start < 5850 + 35 * 30);
export const previewFrames = scenes.reduce((total, s) => total + s.duration, 0);

// The short audition and the full Demo share the same final cue tracks.
export function ScorePreview() {
  return <MasterVideo rows={scenes} />;
}
