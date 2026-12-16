import {
  Freeze,
  AbsoluteFill,
  Img,
  OffthreadVideo,
  Sequence,
  staticFile,
  useCurrentFrame,
} from "remotion";
import { AnswerMarks } from "./AnswerMarks";
import edl from "./config/demo-edl.json";
import type { ReactNode } from "react";
type Shot = (typeof edl.shots)[number];
type Props = { shot: Shot };
const ease = (x: number) => {
  const v = Math.min(1, Math.max(0, x));
  return v * v * (3 - 2 * v);
};
const pct = (n: number, total: number) => (100 * n) / total + "%";
const blend = (a: number, b: number, p: number) => a + (b - a) * p;
function camera(keys: number[][], f: number) {
  const i = keys.filter((k) => k[0] <= f).length - 1;
  if (i < 0) return [0, 1280, 750, 1];
  const a = keys[i],
    b = keys[i + 1];
  return b
    ? a.map((v, j) => blend(v, b[j], ease((f - a[0]) / (b[0] - a[0]))))
    : a;
}
function Frame({ pose, children }: { pose: number[]; children: ReactNode }) {
  const [, x, y, z] = pose;
  const offset = (center: number, total: number) =>
    Math.min(0, Math.max(1 - z, 0.5 - (z * center) / total)) * 100 + "%";
  return (
    <AbsoluteFill
      style={{
        transformOrigin: "0 0",
        transform:
          "translate(" +
          offset(x, 2560) +
          "," +
          offset(y, 1500) +
          ") scale(" +
          z +
          ")",
      }}
    >
      {children}
    </AbsoluteFill>
  );
}
const Clip = ({ id }: { id: string }) => (
  <OffthreadVideo
    muted
    src={staticFile("demo/" + id + ".mp4")}
    style={{ width: "100%", height: "100%", objectFit: "fill" }}
  />
);
export function PortalTransition({
  shot,
  children,
}: Props & { children: ReactNode }) {
  const f = useCurrentFrame(),
    p = shot.portal;
  const [x, y, w, h] = edl.window;
  const push = p ? ease((f - p.at) / (p.frames - 1)) : 0;
  const t = p?.direction === "out" ? 1 - push : push;
  const paper = shot.reopen && f >= shot.reopen.at ? shot.reopen : shot.paper;
  const [left, top, width, height] = edl.popup;
  const scale = paper ? ease((f - paper.at) / (paper.frames - 1)) : 0;
  const move = paper?.direction === "out" ? 1 - scale : scale;
  const zoom = 1 + move * (Math.min(1500 / height, 1.7) - 1);
  return (
    <>
      <Frame
        pose={
          move
            ? [0, left + width / 2, top + height / 2, zoom]
            : camera(shot.camera, f)
        }
      >
        {children}
      </Frame>
      {p && (
        <Sequence
          from={p.overlayAt}
          durationInFrames={
            p.direction === "out" ? p.frames : shot.frames - p.overlayAt
          }
          layout="none"
        >
          <div
            style={{
              position: "absolute",
              left: pct(x * (1 - t), 2560),
              top: pct(y * (1 - t), 1500),
              width: pct(blend(w, 2560, t), 2560),
              height: pct(blend(h, 1500, t), 1500),
              overflow: "hidden",
            }}
          >
            <Clip id={shot.id + "-overlay"} />
          </div>
        </Sequence>
      )}
    </>
  );
}
export function ImmersiveView({ shot }: Props) {
  return (
    <PortalTransition shot={shot}>
      <Clip id={shot.id} />
    </PortalTransition>
  );
}
export function InvestigationView({ shot }: Props) {
  const f = useCurrentFrame();
  return (
    <Frame pose={camera(shot.camera, f)}>
      <Clip id={shot.id} />
      <AnswerMarks id={shot.id} />
    </Frame>
  );
}
export function TestD({ asset }: { asset: string }) {
  const f = useCurrentFrame();
  const first = f < 184;
  const pose = camera(
    [
      [0, 1280, 750, 1],
      [20, 1280, 750, 1],
      [47, 2190, 490, 3.32],
      [90, 2190, 490, 3.32],
      [155, 2190, 865, 3.32],
      [183, 2190, 865, 3.32],
      [184, 2190, 760, 3.32],
      [389, 2190, 705, 3.32],
    ],
    f,
  );
  return (
    <div
      style={{
        position: "absolute",
        top: 100,
        left: 272,
        width: 1376,
        height: 806.25,
        overflow: "hidden",
        borderRadius: 10,
      }}
    >
      <Frame pose={pose}>
        <Freeze frame={first ? 210 : 360}>
          <OffthreadVideo
            src={staticFile(asset)}
            muted
            style={{ width: "100%", height: "100%" }}
          />
        </Freeze>
        <AnswerMarks id="TestD" />
      </Frame>
    </div>
  );
}
function Detail({
  mark,
  file,
  box,
  full,
  limit,
}: {
  mark?: string;
  file: string;
  box: number[];
  full: number[];
  limit: number[];
}) {
  const [x, y, w, h] = box;
  const z = Math.min(limit[0] / w, limit[1] / h);
  return (
    <div
      style={{
        position: "relative",
        width: w * z,
        height: h * z,
        overflow: "hidden",
        borderRadius: 8,
        outline: "2px solid #52cbb9",
      }}
    >
      <Img
        src={staticFile(file)}
        style={{
          position: "absolute",
          left: -x * z,
          top: -y * z,
          width: full[0] * z,
          height: full[1] * z,
        }}
      />
      {mark && (
        <div
          style={{
            position: "absolute",
            left: -x * z,
            top: -y * z,
            width: full[0] * z,
            height: full[1] * z,
          }}
        >
          <AnswerMarks id={mark} />
        </div>
      )}
    </div>
  );
}
export function EvidenceView({ shot }: Props) {
  const f = useCurrentFrame();
  const [x, y, w, h] = shot.box!,
    z = 0.4;
  const right = 178 + (x + w) * z,
    cy = 106 + (y + h / 2) * z;
  return (
    <>
      <Img
        src={staticFile(shot.image!)}
        style={{
          position: "absolute",
          left: 178,
          top: 106,
          width: 943 * z,
          height: 2000 * z,
        }}
      />
      <svg
        viewBox="0 0 1920 1080"
        style={{ position: "absolute", inset: 0, width: "100%" }}
      >
        <rect
          x={178 + x * z}
          y={106 + y * z}
          width={w * z}
          height={h * z}
          fill="none"
          stroke="#00c6a9"
          strokeWidth={5}
        />
        <path
          d={"M" + right + " " + cy + " H610 L715 487 H766"}
          stroke="#69e4d4"
          strokeWidth={3}
          fill="none"
          pathLength="1"
          strokeDasharray="1"
          strokeDashoffset={1 - ease(f / 10)}
        />
        <circle cx={right} cy={cy} r="7" fill="#00c6a9" />
      </svg>
      <div
        style={{
          position: "absolute",
          left: 766,
          top: 101,
          width: 1080,
          height: 795,
          display: "flex",
          flexDirection: "column",
          alignItems: "flex-start",
          justifyContent: "center",
          gap: 22,
        }}
      >
        <div style={{ fontSize: 37, fontWeight: 600 }}>{shot.purpose}</div>
        {shot.strips ? (
          <div style={{ display: "grid", gap: 14 }}>
            {shot.strips.map((box) => (
              <Detail
                key={box[1]}
                file={shot.image!}
                box={box}
                full={[943, 2000]}
                limit={[1040, 176]}
              />
            ))}
          </div>
        ) : (
          <Detail
            file={shot.image!}
            box={shot.box!}
            full={[943, 2000]}
            limit={[1050, 600]}
          />
        )}
        <div style={{ display: "flex", gap: 24 }}>
          {shot.tags!.map((t) => (
            <span
              className="mono"
              key={t}
              style={{ fontSize: 25, letterSpacing: 0 }}
            >
              {t}
            </span>
          ))}
        </div>
      </div>
    </>
  );
}
function Compare({ shot }: Props) {
  return (
    <div
      style={{
        position: "absolute",
        inset: "110px 78px 190px",
        display: "flex",
        gap: 40,
        alignItems: "center",
      }}
    >
      {shot.compare!.map((c, i) => (
        <div key={c.label} style={{ height: 540, width: 855 }}>
          <div
            className="mono"
            style={{ marginBottom: 30, color: i ? "#69e4d4" : "#ffbc53" }}
          >
            {c.label}
          </div>
          <Detail
            mark={shot.id + "-" + i}
            file={"demo/" + shot.id + "-" + i + ".png"}
            full={[2560, 1500]}
            box={c.box}
            limit={[855, 460]}
          />
        </div>
      ))}
    </div>
  );
}
function ShotView({ shot }: Props) {
  return (
    <AbsoluteFill className="stage">
      <div className="grid" />
      <div className="head" style={{ top: 20, fontSize: 32, fontWeight: 600 }}>
        <span className="mono">◈ ARGUS</span>
        {shot.title}
        <span
          className="mono"
          style={{ marginLeft: "auto", color: "#ffbc53", fontSize: 20 }}
        >
          {shot.image
            ? "EVIDENCE  /  " + shot.evidenceId
            : shot.annotation
              ? "EDITORIAL  /  " + shot.annotation
              : shot.compare
                ? "RECORDED EXCERPTS"
                : shot.portal
                  ? "COMPOSITE  /  iStaging + ARGUS"
                  : shot.mode === "ImmersiveView"
                    ? "iStaging"
                    : "PROJECT BLACKBOX"}
        </span>
      </div>
      {shot.image ? (
        <EvidenceView shot={shot} />
      ) : shot.compare ? (
        <Compare shot={shot} />
      ) : (
        <div
          style={{
            position: "absolute",
            top: 77,
            left: 248,
            width: 1424,
            height: 834.375,
            overflow: "hidden",
            borderRadius: 10,
          }}
        >
          {shot.mode === "ImmersiveView" ? (
            <ImmersiveView shot={shot} />
          ) : (
            <InvestigationView shot={shot} />
          )}
        </div>
      )}
    </AbsoluteFill>
  );
}
export function DemoStory() {
  return (
    <>
      {edl.shots.map((shot) => (
        <Sequence
          key={shot.id}
          name={shot.id + " " + shot.title}
          from={shot.start}
          durationInFrames={shot.frames}
        >
          <ShotView shot={shot} />
        </Sequence>
      ))}
    </>
  );
}
