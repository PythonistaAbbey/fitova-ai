"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import type { PoseLandmarker } from "@mediapipe/tasks-vision";
import {
  ALL_BINS, MESSAGES, ReadyGate, RotationCoverage, assessLive, meanLuma, orientationBin, topIssue, yawDegrees,
  type Bin, type Issue,
} from "@/lib/guidance";
import { loadPoseLandmarker } from "@/lib/pose";
import type { CaptureMethod } from "./prepare-step";

type Phase = "loading" | "positioning" | "countdown" | "recording" | "error";

const MIN_RECORD_MS = 15_000;
const MAX_RECORD_MS = 45_000;

function pickMime(): { mime: string; ext: string } {
  const candidates = [
    ["video/mp4;codecs=avc1", "mp4"], ["video/mp4", "mp4"],
    ["video/webm;codecs=vp9", "webm"], ["video/webm;codecs=vp8", "webm"], ["video/webm", "webm"],
  ];
  for (const [m, ext] of candidates) if (typeof MediaRecorder !== "undefined" && MediaRecorder.isTypeSupported(m)) return { mime: m, ext };
  return { mime: "", ext: "webm" };
}

export function CaptureStep({ method, onDone, onBack }: {
  method: CaptureMethod;
  onDone: (v: { blob: Blob; filename: string; complete: boolean }) => void;
  onBack: () => void;
}) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const lumaCanvas = useRef<HTMLCanvasElement | null>(null);
  const [phase, setPhase] = useState<Phase>("loading");
  const [error, setError] = useState<string | null>(null);
  const [instruction, setInstruction] = useState<string>("Starting camera…");
  const [blocking, setBlocking] = useState(true);
  const [covered, setCovered] = useState<Bin[]>([]);
  const [readyProgress, setReadyProgress] = useState(0);
  const [countdown, setCountdown] = useState(3);
  const [elapsed, setElapsed] = useState(0);
  const [audio, setAudio] = useState(false);
  const [facing, setFacing] = useState<"user" | "environment">(method === "self_rotation" ? "user" : "environment");

  // mutable loop state
  const st = useRef({
    landmarker: null as PoseLandmarker | null, stream: null as MediaStream | null, raf: 0, lastTime: -1, frame: 0,
    luma: null as number | null, gate: new ReadyGate(1500), coverage: new RotationCoverage(3), phase: "loading" as Phase,
    recorder: null as MediaRecorder | null, chunks: [] as Blob[], recStart: 0, lastSpoken: "", lastSpokenAt: 0,
    audio: false, mime: pickMime(),
  });

  const setPhaseBoth = (p: Phase) => { st.current.phase = p; setPhase(p); };

  const speak = useCallback((text: string) => {
    const s = st.current;
    if (!s.audio || typeof speechSynthesis === "undefined") return;
    const now = performance.now();
    if (text === s.lastSpoken && now - s.lastSpokenAt < 6000) return;
    if (now - s.lastSpokenAt < 2500) return;
    s.lastSpoken = text;
    s.lastSpokenAt = now;
    speechSynthesis.cancel();
    speechSynthesis.speak(new SpeechSynthesisUtterance(text));
  }, []);

  const stopRecording = useCallback(() => {
    const s = st.current;
    if (s.recorder && s.recorder.state !== "inactive") s.recorder.stop();
  }, []);

  const startRecording = useCallback(() => {
    const s = st.current;
    if (!s.stream) return;
    s.chunks = [];
    s.coverage = new RotationCoverage(3);
    const rec = new MediaRecorder(s.stream, s.mime.mime ? { mimeType: s.mime.mime, videoBitsPerSecond: 6_000_000 } : undefined);
    rec.ondataavailable = (e) => e.data.size && s.chunks.push(e.data);
    rec.onstop = () => {
      const blob = new Blob(s.chunks, { type: rec.mimeType || s.mime.mime || "video/webm" });
      const ext = (rec.mimeType || s.mime.mime).includes("mp4") ? "mp4" : "webm";
      onDone({ blob, filename: `fitova-scan.${ext}`, complete: s.coverage.complete() });
    };
    rec.start(1000);
    s.recorder = rec;
    s.recStart = performance.now();
    setPhaseBoth("recording");
  }, [onDone]);

  const loop = useCallback(() => {
    const s = st.current;
    const v = videoRef.current;
    s.raf = requestAnimationFrame(loop);
    if (!v || !s.landmarker || v.readyState < 2 || v.currentTime === s.lastTime) return;
    s.lastTime = v.currentTime;
    s.frame++;
    const now = performance.now();

    if (s.frame % 10 === 1) {
      const c = (lumaCanvas.current ??= document.createElement("canvas"));
      c.width = 32;
      c.height = 18;
      const ctx = c.getContext("2d", { willReadFrequently: true });
      if (ctx) {
        ctx.drawImage(v, 0, 0, 32, 18);
        s.luma = meanLuma(ctx.getImageData(0, 0, 32, 18).data);
      }
    }

    const res = s.landmarker.detectForVideo(v, now);
    const people = res.landmarks;
    let bin: Bin | null = null;
    if (res.worldLandmarks?.[0]) bin = orientationBin(yawDegrees(res.worldLandmarks[0]));
    const frontal = bin === "front" || bin === "back";
    const issues: Issue[] = assessLive({ people, aspect: v.videoWidth / v.videoHeight, luma: s.luma, frontal });
    const top = topIssue(issues);
    const hasBlocking = issues.some((i) => i.blocking);
    setBlocking(hasBlocking);

    if (s.phase === "positioning") {
      const ready = s.gate.update(now, !hasBlocking && bin === "front");
      setReadyProgress(s.gate.progress(now));
      const msg = top ? MESSAGES[top.code] : bin !== "front" ? "Face the camera." : "Hold still…";
      setInstruction(msg);
      speak(msg);
      if (ready) {
        setPhaseBoth("countdown");
        speak("Get ready.");
      }
    } else if (s.phase === "recording") {
      const t = now - s.recStart;
      setElapsed(t);
      if (bin && !hasBlocking) s.coverage.add(bin);
      setCovered(s.coverage.coveredBins());
      let msg: string;
      if (top && top.blocking) msg = MESSAGES[top.code];
      else if (!s.coverage.complete()) msg = method === "self_rotation" ? "Turn slowly to your left, keep turning." : "Walk slowly around them, keeping their whole body in frame.";
      else msg = method === "self_rotation" ? "Great. Face the camera again." : "Great. Return to the front.";
      setInstruction(msg);
      speak(msg);
      if ((s.coverage.complete() && bin === "front" && t > MIN_RECORD_MS) || t > MAX_RECORD_MS) stopRecording();
    }
  }, [method, speak, stopRecording]);

  // camera + model setup
  useEffect(() => {
    let cancelled = false;
    const s = st.current;
    (async () => {
      try {
        if (!navigator.mediaDevices?.getUserMedia) throw new Error("This browser can't access the camera. Try Chrome or Safari.");
        const [lm, stream] = await Promise.all([
          loadPoseLandmarker(),
          navigator.mediaDevices.getUserMedia({
            audio: false,
            video: { facingMode: facing, width: { ideal: 1080 }, height: { ideal: 1920 }, frameRate: { ideal: 30 } },
          }),
        ]);
        if (cancelled) { stream.getTracks().forEach((t) => t.stop()); return; }
        s.landmarker = lm;
        s.stream = stream;
        const v = videoRef.current!;
        v.srcObject = stream;
        await v.play();
        s.gate = new ReadyGate(1500);
        setPhaseBoth("positioning");
        s.raf = requestAnimationFrame(loop);
      } catch (e) {
        const err = e as DOMException;
        setError(err.name === "NotAllowedError" ? "Camera permission was denied. Allow camera access and try again." : err.message);
        setPhaseBoth("error");
      }
    })();
    return () => {
      cancelled = true;
      cancelAnimationFrame(s.raf);
      if (s.recorder && s.recorder.state !== "inactive") { s.recorder.onstop = null; s.recorder.stop(); }
      s.stream?.getTracks().forEach((t) => t.stop());
      if (typeof speechSynthesis !== "undefined") speechSynthesis.cancel();
    };
  }, [facing, loop]);

  // countdown
  useEffect(() => {
    if (phase !== "countdown") return;
    setCountdown(3);
    let n = 3;
    const id = setInterval(() => {
      n -= 1;
      setCountdown(n);
      if (n > 0) speak(String(n));
      if (n <= 0) { clearInterval(id); startRecording(); }
    }, 1000);
    return () => clearInterval(id);
  }, [phase, speak, startRecording]);

  useEffect(() => { st.current.audio = audio; }, [audio]);

  const frameColor = phase === "recording" ? "border-mint" : blocking ? "border-gold" : "border-mint";

  return (
    <section>
      <div className="relative mx-auto aspect-[9/16] max-h-[70dvh] overflow-hidden rounded-[20px] bg-navy">
        <video ref={videoRef} playsInline muted aria-label="Camera preview"
          className={`h-full w-full object-cover ${facing === "user" ? "-scale-x-100" : ""}`} />
        {/* body guide frame */}
        <div aria-hidden className={`pointer-events-none absolute inset-x-[18%] top-[5%] bottom-[5%] rounded-[48px] border-2 border-dashed opacity-70 transition-colors ${frameColor}`} />
        {/* instruction pill */}
        <div className="absolute inset-x-3 top-3" aria-live="polite">
          <p className="glass mx-auto w-fit max-w-full px-4 py-2.5 text-center text-lg font-semibold">{error ?? instruction}</p>
        </div>
        {phase === "countdown" && (
          <div className="absolute inset-0 flex items-center justify-center">
            <span className="font-display text-8xl font-semibold text-pearl drop-shadow-lg">{countdown}</span>
          </div>
        )}
        {phase === "positioning" && readyProgress > 0 && (
          <div className="absolute inset-x-10 bottom-24 h-1.5 overflow-hidden rounded-full bg-pearl/20">
            <div className="h-full bg-mint transition-[width]" style={{ width: `${readyProgress * 100}%` }} />
          </div>
        )}
        <div className="absolute bottom-3 left-3"><RotationRing covered={covered} recording={phase === "recording"} /></div>
        {phase === "recording" && (
          <span className="absolute right-3 bottom-4 flex items-center gap-2 rounded-full bg-navy/70 px-3 py-1 text-sm text-pearl">
            <span className="h-2.5 w-2.5 animate-pulse rounded-full bg-[#E5484D]" /> {Math.floor(elapsed / 1000)}s
          </span>
        )}
      </div>
      <div className="mt-4 flex flex-wrap items-center justify-center gap-3">
        <button className="btn-secondary" onClick={onBack}>Back</button>
        <button className="btn-secondary" disabled={phase === "recording"}
          onClick={() => setFacing((f) => (f === "user" ? "environment" : "user"))}>Switch camera</button>
        <label className="btn-secondary cursor-pointer">
          <input type="checkbox" className="h-4 w-4 accent-[#0F766E]" checked={audio} onChange={(e) => setAudio(e.target.checked)} />
          Voice guidance
        </label>
        {phase === "recording" && <button className="btn-primary" onClick={stopRecording}>Stop</button>}
      </div>
      <p className="mt-3 text-center text-sm opacity-60">
        The live assistant runs on this device. Video is uploaded only when you submit it on the next screen.
      </p>
    </section>
  );
}

/** 8-sector ring showing which viewing angles have been captured. */
function RotationRing({ covered, recording }: { covered: Bin[]; recording: boolean }) {
  const r = 26;
  const c = 2 * Math.PI * r;
  const seg = c / 8;
  return (
    <svg width="72" height="72" viewBox="0 0 72 72" role="img"
      aria-label={`${covered.length} of 8 viewing angles captured`}>
      <circle cx="36" cy="36" r="33" fill="rgb(10 20 35 / 0.6)" />
      {ALL_BINS.map((b, i) => (
        <circle key={b} cx="36" cy="36" r={r} fill="none" strokeWidth="6"
          stroke={covered.includes(b) ? "#64E6CE" : recording ? "rgb(248 250 252 / 0.25)" : "rgb(248 250 252 / 0.12)"}
          strokeDasharray={`${seg - 3} ${c - seg + 3}`} strokeDashoffset={-i * seg + c / 4 + seg / 2}
          transform="rotate(0 36 36)" />
      ))}
      <text x="36" y="41" textAnchor="middle" fill="#F8FAFC" fontSize="14" fontWeight="600">{covered.length}/8</text>
    </svg>
  );
}
