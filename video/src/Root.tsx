import { ScorePreview, previewFrames } from "./ScorePreview";
import { registerRoot, Composition, Folder } from "remotion";
import { MasterVideo } from "./MasterVideo";
import { timeline, Scene } from "./config/timeline";
const comp = (id: string, rows: Scene[]) => (
  <Composition
    key={id}
    id={id}
    component={MasterVideo}
    width={1920}
    height={1080}
    fps={30}
    durationInFrames={rows.reduce((n, s) => n + s.duration, 0)}
    defaultProps={{ rows }}
  />
);
registerRoot(() => (
  <>
    {comp("Master", timeline)}
    {comp(
      "Demo",
      timeline.filter((s) => s.demo),
    )}
    <Composition
      id="ScorePreview"
      component={ScorePreview}
      width={1920}
      height={1080}
      fps={30}
      durationInFrames={previewFrames}
    />
    <Folder name="Scenes">{timeline.map((s) => comp(s.id, [s]))}</Folder>
  </>
));
