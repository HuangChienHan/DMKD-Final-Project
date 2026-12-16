import { useCurrentFrame } from "remotion";
// Local edit frames [in,out), then x,y,width,height in the answer pane.
// Reference crop: 700x1100 at (1860,180) in 2560x1500, measured at 60%.
type Mark = [number, number, number, number, number, number];
const missing: Mark[] = [
  [130, 193, 283, 537, 95, 19],
  [142, 193, 309, 577, 78, 19],
  [142, 193, 26, 598, 302, 18],
];
const owner: Mark[] = [
  [143, 180, 58, 313, 203, 18],
  [143, 180, 279, 313, 92, 18],
];
const marks: Record<string, Mark[]> = {
  S04: [[40, 106, 55, 101, 277, 22], [55, 106, 189, 175, 134, 22], ...missing],
  S12: [
    [3, 49, 55, 136, 163, 19],
    [49, 125, 57, 314, 124, 19],
    [53, 125, 57, 354, 151, 19],
    [57, 125, 57, 394, 115, 19],
    [96, 125, 211, 495, 135, 18],
    [125, 180, 211, 333, 135, 18],
    ...owner,
  ],
  "S13-0": missing.map(([, , x, y, w, h]) => [0, 90, x, y, w, h]),
  "S13-1": owner.map(([, , x, y, w, h]) => [0, 90, x, y, w, h]),
  TestD: [
    [45, 101, 55, 150, 162, 19],
    [126, 184, 176, 405, 84, 19],
    [185, 390, 44, 270, 228, 18],
    [194, 390, 155, 310, 92, 19],
  ],
};
export function AnswerMarks({ id }: { id: string }) {
  const f = useCurrentFrame();
  if (!marks[id]) return null;
  const color = id === "S04" || id === "S13-0" ? "#ffbb43" : "#45ffcf";
  return (
    <svg
      viewBox="0 0 420 660"
      style={{
        position: "absolute",
        left: "72.65625%",
        top: "12%",
        width: "27.34375%",
        height: "73.333333%",
      }}
    >
      {marks[id].map(([a, b, x, y, w, h], i) =>
        f >= a && f < b ? (
          <rect
            key={i}
            x={x}
            y={y}
            width={w}
            height={h}
            rx={4}
            stroke={color}
            strokeWidth={1.2}
            fill={color}
            fillOpacity={0.18}
            opacity={Math.min(1, (f - a + 1) / 6)}
          />
        ) : null,
      )}
    </svg>
  );
}
