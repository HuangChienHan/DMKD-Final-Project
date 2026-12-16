import { TestD } from "./DemoStory";
import { DemoStory } from "./DemoStory";
import edl from "./config/demo-edl.json";
import React, { ReactNode } from "react";
import {
  AbsoluteFill,
  Sequence,
  useCurrentFrame,
  Img,
  Audio,
  OffthreadVideo,
  staticFile,
} from "remotion";
import { captions, Key, media, Scene } from "./config/timeline";
import "./style.css";
import mix from "./config/mix.json";
const mint = "#69e4d4",
  gold = "#ffbc53";
const ease = (v: number) => {
  const x = Math.max(0, Math.min(1, v));
  return x * x * (3 - 2 * x);
};
type Wrap = { children: ReactNode };
export function SceneTransition({ children }: Wrap) {
  const t = ease(useCurrentFrame() / 16);
  return (
    <AbsoluteFill
      style={{
        opacity: 0.68 + 0.32 * t,
        transform: "translateY(" + 12 * (1 - t) + "px)",
      }}
    >
      {children}
    </AbsoluteFill>
  );
}
export function CameraZoom({
  children,
  k,
  prev,
  p,
}: { k: Key; prev: Key; p: number } & Wrap) {
  const pose = (a: Key) => {
    return [
      a.zoom,
      ...a.camera.map((c, i) =>
        Math.max(1 - a.zoom, Math.min(0, 0.5 - (a.zoom * c) / (i ? 234 : 500))),
      ),
    ];
  };
  const start = pose(prev);
  const [z, x, y] = pose(k).map((v, i) => start[i] + (v - start[i]) * p);
  return (
    <AbsoluteFill
      style={{
        transformOrigin: "0 0",
        overflow: "hidden",
        background: k.asset.startsWith("figures/") ? "#fafafa" : undefined,
        borderRadius: 14,
        transform:
          "translate(" + x * 100 + "%," + y * 100 + "%) scale(" + z + ")",
      }}
    >
      {children}
    </AbsoluteFill>
  );
}
// Magnify only the selected evidence, keeping the original chart in context.
function FigureFocus({ k, amount }: { k: Key; amount: number }) {
  const local = useCurrentFrame() - k.frame;
  const art = (
    <>
      <EvidenceDocument src={k.asset} />
      {k.trace && (
        <svg
          viewBox="0 0 756.72 352.8"
          style={{
            position: "absolute",
            inset: 0,
            width: "100%",
            height: "100%",
            pointerEvents: "none",
          }}
        >
          {k.trace.map((d, i) => (
            <path
              key={d}
              d={d}
              fill="none"
              pathLength={1}
              stroke="#00857e"
              strokeWidth={2.5}
              strokeDasharray={1}
              strokeDashoffset={1 - ease((local - 12 - i * 16) / 16)}
            />
          ))}
        </svg>
      )}
    </>
  );
  const box = k.region;

  if (!box || amount <= 0) return art;
  const [x, y, w, h] = box;
  const scale = 1 + (Math.min(k.zoom, 482 / w, 225 / h) - 1) * amount;
  const offset = (
    origin: number,
    size: number,
    extent: number,
    center: number,
  ) => {
    const target = extent / 2 + (origin - center) * scale;
    const bounded = Math.max(4, Math.min(extent - 4 - size * scale, target));
    return Math.max(
      4,
      Math.min(extent - 4 - size * scale, origin + (bounded - origin) * amount),
    );
  };
  return (
    <>
      {art}
      <Spotlight box={box} p={amount} />
      {k.zoom > 1 && (
        <>
          <AbsoluteFill
            style={{ background: "#071728", opacity: 0.52 * amount }}
          />
          <div
            style={{
              position: "absolute",
              overflow: "hidden",
              background: "#fafafa",
              left: offset(x, w, 500, k.camera[0]) / 5 + "%",
              top: offset(y, h, 234, k.camera[1]) / 2.34 + "%",
              width: (w * scale) / 5 + "%",
              height: (h * scale) / 2.34 + "%",
              borderRadius: 16,
              boxShadow: "0 0 0 4px #078b82, 0 18px 46px #07172866",
              opacity: Math.min(1, amount * 5),
            }}
          >
            <div
              style={{
                position: "absolute",
                width: 50000 / w + "%",
                height: 23400 / h + "%",
                left: (-100 * x) / w + "%",
                top: (-100 * y) / h + "%",
              }}
            >
              {art}
            </div>
          </div>
        </>
      )}
      {k.zoom === 1 && <HighlightBox box={box} p={amount} />}
    </>
  );
}
export const Spotlight = ({ box, p }: { box: number[]; p: number }) => (
  <div
    style={{
      position: "absolute",
      left: box[0] / 5 + "%",
      top: box[1] / 2.34 + "%",
      width: box[2] / 5 + "%",
      height: box[3] / 2.34 + "%",
      boxShadow: "0 0 0 3000px #07172859",
      borderRadius: 18,
      opacity: p,
    }}
  />
);
export const HighlightBox = ({ box, p }: { box: number[]; p: number }) => (
  <svg
    viewBox="0 0 500 234"
    style={{ position: "absolute", inset: 0, width: "100%" }}
  >
    <rect
      x={box[0]}
      y={box[1]}
      width={box[2]}
      height={box[3]}
      rx={5}
      fill="none"
      stroke="#078b82"
      strokeWidth={1.2}
      pathLength={1}
      strokeDasharray="1"
      strokeDashoffset={1 - p}
    />
  </svg>
);
export const CursorHighlight = ({
  x,
  y,
  p,
}: {
  x: number;
  y: number;
  p: number;
}) => (
  <div
    style={{
      position: "absolute",
      left: x / 5 + "%",
      top: y / 2.34 + "%",
      width: 32,
      height: 32,
      border: "4px solid #078b82",
      borderRadius: "100%",
      opacity: 4 * p * (1 - p),
      transform: "translate(-50%,-50%) scale(" + p * 2 + ")",
    }}
  />
);
export const AnimatedCounter = ({ value, p }: { value: number; p: number }) => (
  <>{Math.round(value * p)}</>
);
export const AnimatedBarChart = ({
  values,
  p,
}: {
  values: number[];
  p: number;
}) => (
  <div>
    {values.map((v, i) => (
      <div
        key={i}
        style={{
          background: mint,
          height: 6,
          marginTop: 6,
          width: v * p + "%",
        }}
      />
    ))}
  </div>
);
export const GraphNode = ({ x, y, p }: { x: number; y: number; p: number }) => (
  <g>
    <circle
      cx={x}
      cy={y}
      r={23 * p}
      fill="#112e3d"
      stroke={mint}
      strokeWidth={2}
    />
    <circle cx={x} cy={y} r={7 * p} fill={gold} />
  </g>
);
export const GraphEdge = ({ d, p }: { d: string; p: number }) => (
  <path
    d={d}
    stroke={mint}
    strokeWidth={3}
    fill="none"
    pathLength={1}
    strokeDasharray="1"
    strokeDashoffset={1 - p}
  />
);
export function ReasoningAnimation({ p }: { p: number }) {
  return (
    <svg
      width="700"
      height="700"
      viewBox="0 0 700 700"
      style={{ position: "absolute", right: 70, top: 145 }}
    >
      {[305, 256, 192, 115].map((r) => (
        <circle
          key={r}
          cx="350"
          cy="350"
          r={r}
          fill="none"
          stroke="#3c6574"
          strokeDasharray={r === 256 ? "3 9" : undefined}
        />
      ))}
      <g transform={"rotate(" + p * 90 + " 350 350)"}>
        <path d="M350 350 L350 45 A305 305 0 0 1 566 134Z" fill="#69e4d410" />
        <path d="M350 350 L566 134" stroke={mint} />
      </g>
      <GraphEdge
        d="M108 430 L253 185 L350 350 L541 364 L446 517 L350 350 L108 430"
        p={ease(p * 2)}
      />
      {[
        [108, 430],
        [253, 185],
        [350, 350],
        [541, 364],
        [446, 517],
      ].map(([x, y], i) => (
        <GraphNode key={x} x={x} y={y} p={ease(p * 4 - i * 0.36)} />
      ))}
    </svg>
  );
}
export const EvidenceDocument = ({ src }: { src: string }) => (
  <Img
    src={staticFile(src)}
    style={{ width: "100%", height: "100%", objectFit: "contain" }}
  />
);
export const VideoClip = ({ src }: { src: string }) => (
  <OffthreadVideo
    muted
    src={staticFile(src)}
    style={{ width: "100%", height: "100%", objectFit: "contain" }}
  />
);
const sizes = new Map<string, number>();
function captionSize(en: string, zh: string) {
  const key = en + "\n" + zh;
  const cached = sizes.get(key);
  if (cached) return cached;
  const ctx = document.createElement("canvas").getContext("2d")!;
  ctx.font = '400 44px Arial, "PingFang TC", "Noto Sans CJK TC", sans-serif';
  const width = Math.max(ctx.measureText(en).width, ctx.measureText(zh).width);
  const size = Math.min(44, Math.floor((44 * 1740) / width));
  sizes.set(key, size);
  return size;
}
export function SubtitleTrack({ s }: { s: Scene }) {
  const f = useCurrentFrame();
  const cue = captions(s).find((c) => f >= c.from && f < c.to);
  if (!cue) return null;
  const size = captionSize(cue.text, cue.zh ?? "");
  return (
    <div className="sub" style={{ fontSize: size }}>
      <div lang="en">{cue.text}</div>
      {cue.zh && <div lang="zh-Hant">{cue.zh}</div>}
    </div>
  );
}
function Stem({
  asset,
  gain,
  name,
}: {
  asset: string;
  gain: number;
  name: string;
}) {
  return media[asset] && gain > 0 ? (
    <Sequence
      name={name}
      durationInFrames={Math.ceil(media[asset])}
      layout="none"
    >
      <Audio volume={gain * mix.trim} src={staticFile(asset)} />
    </Sequence>
  ) : null;
}
export const VoiceoverTrack = ({ s }: { s: Scene }) => (
  <Stem asset={s.audio} gain={mix.voice} name="Narration" />
);
export const MusicTrack = ({ s }: { s: Scene }) => (
  <Stem asset={s.music} gain={mix.music} name="Score" />
);
export const EffectsTrack = ({ s }: { s: Scene }) => (
  <Stem asset={s.sfx} gain={mix.effects} name="Effects" />
);
export function SlideScene({ s }: { s: Scene }) {
  const f = useCurrentFrame();
  const clock = f;
  const i = s.keys.filter((k) => k.frame <= clock).length - 1,
    k = s.keys[i],
    old = s.keys[i - 1];
  const p = ease((clock - k.frame) / 24),
    progress = Math.min(
      1,
      Math.max(0, (f - s.graphCue) / Math.max(1, s.speechFrames - s.graphCue)),
    );
  if (s.demo)
    return (
      <>
        <SubtitleTrack s={s} />
        <VoiceoverTrack s={s} />
        <MusicTrack s={s} />
        <EffectsTrack s={s} />
      </>
    );
  const missing = !media[k.asset],
    hero = missing || s.page === 1;
  const title = k.outline || k.members ? k.label : s.title;
  const plain = { ...k, zoom: 1, camera: [250, 117] };
  return (
    <AbsoluteFill className="stage">
      <div className="grid" />
      <div className="head">
        <span className="mono">◈ ARGUS</span>
        <div style={{ fontSize: 40, fontWeight: 700 }}>
          {hero ? "Investigation OS" : title}
        </div>
        <span
          className="mono"
          style={{ marginLeft: "auto", color: gold, fontSize: 21 }}
        >
          {hero
            ? s.id + "   /   PROJECT BLACKBOX"
            : k.outline || k.members
              ? "PROJECT BLACKBOX"
              : k.label}
        </span>
      </div>
      <SceneTransition>
        {s.id === "M11" ? (
          <TestD asset={k.asset} />
        ) : k.outline || k.members ? (
          <div
            className="intro-text"
            style={{ transform: "translateY(" + 16 * (1 - p) + "px)" }}
          >
            {k.outline?.map((entry, index) => (
              <div className="outline-entry" key={entry}>
                <span className="mono">
                  {String(index + 1).padStart(2, "0")}
                </span>
                {entry}
              </div>
            ))}
            {k.members?.map((member, index) => (
              <div className="team-entry" key={member.studentId}>
                <span className="mono">
                  TEAM MEMBER {String(index + 1).padStart(2, "0")}
                </span>
                <strong>{member.name}</strong>
                <span className="mono">{member.studentId}</span>
              </div>
            ))}
          </div>
        ) : s.references ? (
          <div className="references">
            <ol>
              {s.references.map((entry, index) => (
                <li key={entry}>
                  <span className="mono">
                    {String(index + 1).padStart(2, "0")}
                  </span>
                  {entry}
                </li>
              ))}
            </ol>
            <div className="repository">
              <Img
                src={staticFile(k.asset)}
                style={{ width: 400, display: "block" }}
              />
            </div>
          </div>
        ) : hero ? (
          <>
            <ReasoningAnimation p={progress} />
            <div
              style={{ position: "absolute", left: 116, top: 290, width: 1010 }}
            >
              <div className="mono" style={{ color: gold }}>
                {missing
                  ? "PLACEHOLDER   /   " +
                    (s.demo ? "RECORDING REQUIRED" : "SCREENSHOT REQUIRED")
                  : "AN ONTOLOGY-DRIVEN AML INVESTIGATION SYSTEM"}
              </div>
              <div
                style={{
                  fontSize: missing ? 78 : 114,
                  fontWeight: 700,
                  letterSpacing: -3,
                  margin: "32px 0",
                  lineHeight: 1.06,
                  transform: "translateX(" + 30 * (1 - p) + "px)",
                }}
              >
                {title}
              </div>
              <div style={{ fontSize: 38, color: mint }}>{k.label}</div>
              <div style={{ marginTop: 54, fontSize: 27, color: "#b2c7d5" }}>
                {missing
                  ? "Awaiting source   /   " + k.asset
                  : "Chien-Han Huang    ·    Wei-Shan Hsu"}
              </div>
            </div>
          </>
        ) : (
          <div
            className="panel"
            style={
              k.asset.startsWith("figures")
                ? { background: "#fafafa" }
                : { width: 1332, left: 294, background: "#101f2e" }
            }
          >
            {k.asset.startsWith("figures/") ? (
              <FigureFocus
                k={k}
                amount={Math.min(
                  p,
                  ease(((s.keys[i + 1]?.frame ?? s.duration) - clock - 1) / 15),
                )}
              />
            ) : (
              <CameraZoom
                k={k}
                prev={old?.asset === k.asset ? old : plain}
                p={p}
              >
                {s.demo ? (
                  <VideoClip src={k.asset} />
                ) : (
                  <EvidenceDocument src={k.asset} />
                )}
                {k.region ? (
                  <>
                    <Spotlight box={k.region} p={p} />
                    <HighlightBox box={k.region} p={p} />
                    <CursorHighlight x={k.region[0]} y={k.region[1]} p={p} />
                  </>
                ) : null}
              </CameraZoom>
            )}
          </div>
        )}
      </SceneTransition>
      <SubtitleTrack s={s} />
      <VoiceoverTrack s={s} />
      <MusicTrack s={s} />
      <EffectsTrack s={s} />
    </AbsoluteFill>
  );
}
export function MasterVideo({ rows }: { rows: Scene[] }) {
  return (
    <AbsoluteFill>
      {rows.some((s) => s.demo) && (
        <Sequence
          name="Cinematic Demo"
          from={edl.masterIn - rows[0].start}
          durationInFrames={2700}
        >
          <DemoStory />
        </Sequence>
      )}
      {rows.map((s) => (
        <Sequence
          key={s.id}
          name={s.id + " " + s.title}
          from={s.start - rows[0].start}
          durationInFrames={s.duration}
        >
          <SlideScene s={s} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
}
