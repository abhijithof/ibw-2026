import React from "react";
import {
  AbsoluteFill,
  Audio,
  Easing,
  Img,
  OffthreadVideo,
  Sequence,
  interpolate,
  staticFile,
  useCurrentFrame,
} from "remotion";
import { loadFont } from "@remotion/google-fonts/Jost";
import EDL from "./edl.json";

// v2: 3:4, picture on top, captions in their own band below so they never sit on a face or body.
// (the 78 s 9:16 v1 is in Main_v1_long.tsx.bak)

const { fontFamily: JOST } = loadFont("normal", { weights: ["500", "600"] });

export const FPS = EDL.fps;
export const DURATION = EDL.duration;
export const WIDTH = 1080;
export const HEIGHT = 1440;
const PIC_H = EDL.picH;

type ClipSeg = { kind: "clip"; clip: string; src: string; start: number; dur: number; zoom: number; caps: { f: number; text: string }[] };
type EndSeg = { kind: "end"; start: number; dur: number };
type Seg = ClipSeg | EndSeg;
const SEGS = EDL.segs as Seg[];

const GRAD = "linear-gradient(90deg, #FFC24D 0%, #FF6FA8 34%, #A47CFF 66%, #55C8FF 100%)";
const BG = "#06060A";
const ease = Easing.bezier(0.22, 1, 0.36, 1);
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

// ---------------------------------------------------------------- picture
const Clip: React.FC<{ seg: ClipSeg }> = ({ seg }) => {
  const frame = useCurrentFrame();
  // small punch on every cut keeps it moving with the beat
  const scale = seg.zoom * interpolate(frame, [0, 6], [1.045, 1], { ...clamp, easing: ease }) + interpolate(frame, [6, seg.dur], [0, 0.015], clamp);
  const fade = 2;
  return (
    <AbsoluteFill style={{ height: PIC_H, overflow: "hidden" }}>
      <AbsoluteFill style={{ transform: `scale(${scale})`, transformOrigin: "50% 42%" }}>
        <OffthreadVideo
          src={staticFile(seg.src)}
          volume={(f) => interpolate(f, [0, fade, seg.dur - fade, seg.dur], [0, 1, 1, 0], clamp)}
          style={{ width: "100%", height: "100%", objectFit: "cover" }}
        />
      </AbsoluteFill>
      <AbsoluteFill style={{ background: "linear-gradient(180deg, rgba(0,0,0,0.38) 0%, rgba(0,0,0,0) 16%)" }} />
    </AbsoluteFill>
  );
};

const Logo: React.FC = () => (
  <Img
    src={staticFile("img/ibw_logo.png")}
    style={{ position: "absolute", left: 50, top: 48, width: 190, filter: "drop-shadow(0 2px 10px rgba(0,0,0,0.4))" }}
  />
);

// ---------------------------------------------------------------- caption band
const Band: React.FC<{ seg?: ClipSeg }> = ({ seg }) => {
  const frame = useCurrentFrame();
  let cur: { f: number; text: string } | null = null;
  if (seg) seg.caps.forEach((c) => { if (frame >= c.f) cur = c; });
  const c = cur as { f: number; text: string } | null;
  const o = c ? interpolate(frame - c.f, [0, 3], [0, 1], clamp) * interpolate(frame, [seg!.dur - 2, seg!.dur], [1, 0], clamp) : 0;
  return (
    <div style={{ position: "absolute", left: 0, top: PIC_H, width: WIDTH, height: HEIGHT - PIC_H, background: BG }}>
      <div style={{ position: "absolute", left: 0, top: 0, width: "100%", height: 2, backgroundImage: GRAD, opacity: 0.55 }} />
      <div style={{ position: "absolute", inset: 0, display: "flex", alignItems: "center", justifyContent: "center", padding: "0 50px" }}>
        {c && (
          <div style={{ fontFamily: JOST, fontWeight: 600, fontSize: 46, lineHeight: 1.2, color: "#fff", textAlign: "center", opacity: o }}>
            {c.text}
          </div>
        )}
      </div>
    </div>
  );
};

// ---------------------------------------------------------------- end card: logo only
const EndCard: React.FC<{ dur: number }> = ({ dur }) => {
  const frame = useCurrentFrame();
  const a = interpolate(frame, [0, 12], [0, 1], { ...clamp, easing: ease });
  const out = interpolate(frame, [dur - 8, dur], [1, 0], clamp);
  return (
    <AbsoluteFill style={{ background: BG, opacity: out }}>
      <AbsoluteFill
        style={{
          background:
            "radial-gradient(55% 35% at 22% 30%, rgba(255,111,168,0.22), transparent 70%)," +
            "radial-gradient(50% 32% at 82% 45%, rgba(85,200,255,0.18), transparent 70%)," +
            "radial-gradient(55% 35% at 45% 85%, rgba(164,124,255,0.20), transparent 70%)",
        }}
      />
      <Img
        src={staticFile("img/Subtract.png")}
        style={{ position: "absolute", width: 1400, left: -160, top: 40, opacity: 0.045, transform: `rotate(${-8 + frame * 0.06}deg)` }}
      />
      <AbsoluteFill style={{ justifyContent: "center", alignItems: "center" }}>
        <Img src={staticFile("img/ibw_logo.png")} style={{ width: 660, opacity: a, transform: `scale(${0.92 + 0.08 * a + frame * 0.0008})` }} />
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- composition
export const Main: React.FC = () => (
  <AbsoluteFill style={{ background: BG }}>
    {SEGS.map((s, i) => (
      <Sequence key={i} from={s.start} durationInFrames={s.dur}>
        {s.kind === "clip" ? (
          <>
            <Clip seg={s} />
            <Logo />
            <Band seg={s} />
          </>
        ) : (
          <EndCard dur={s.dur} />
        )}
      </Sequence>
    ))}
    <Audio src={staticFile("audio/music.wav")} />
  </AbsoluteFill>
);
