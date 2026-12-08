"use client";

import React, { useEffect, useRef, useState } from "react";
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";
import { Cpu, Eye, RotateCcw, ShieldAlert, ShieldCheck } from "lucide-react";
import { createMeterLcdTexture } from "@/lib/pbrTextures";

export interface SmartMeterHardwareProps {
  consNo: string;
  meanKwh: number | null;
  probPct: number | null;
  riskTier: string;
  tamperDetected: boolean;
  tamperDate: string | null;
}

export function SmartMeterHardware3D({
  consNo,
  meanKwh,
  probPct,
  riskTier,
  tamperDetected,
  tamperDate,
}: SmartMeterHardwareProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const [xray, setXray] = useState(false);
  const [viewMode, setViewMode] = useState<"front" | "terminals">("front");
  const [webglError, setWebglError] = useState<string | null>(null);

  const refs = useRef<{
    camera: THREE.PerspectiveCamera;
    controls: OrbitControls;
    coverMat: THREE.MeshPhysicalMaterial;
    sealMat: THREE.MeshStandardMaterial;
    sealMesh: THREE.Mesh;
    bypassGroup: THREE.Group;
    lcdMat: THREE.MeshStandardMaterial;
    lcdTex: THREE.CanvasTexture | null;
    pulseMat: THREE.MeshStandardMaterial;
    glideTarget: { cam: THREE.Vector3; target: THREE.Vector3 } | null;
    riskTier: string;
  } | null>(null);

  // Build hardware model once
  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: "high-performance" });
    } catch (err) {
      setWebglError(err instanceof Error ? err.message : "WebGL unavailable");
      return;
    }

    const width = Math.max(260, container.clientWidth);
    const height = Math.max(280, container.clientHeight);
    renderer.setSize(width, height);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.05;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;

    container.innerHTML = "";
    container.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(38, width / height, 0.1, 40);
    camera.position.set(1.6, 0.7, 5.1);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.target.set(0, -0.05, 0);
    controls.enableDamping = true;
    controls.dampingFactor = 0.08;
    controls.minDistance = 2.6;
    controls.maxDistance = 8.5;
    controls.maxPolarAngle = Math.PI * 0.85;
    controls.update();

    const pmrem = new THREE.PMREMGenerator(renderer);
    const roomEnv = new RoomEnvironment();
    const envTex = pmrem.fromScene(roomEnv, 0.04);
    scene.environment = envTex.texture;
    scene.environmentIntensity = 0.75;

    const keyLight = new THREE.DirectionalLight("#fffcf5", 2.0);
    keyLight.position.set(4, 6, 5);
    keyLight.castShadow = true;
    scene.add(keyLight);

    const rimLight = new THREE.DirectionalLight("#bfdbfe", 0.9);
    rimLight.position.set(-4, 2, -3);
    scene.add(rimLight);

    const geos: THREE.BufferGeometry[] = [];
    const mats: THREE.Material[] = [];
    const tg = <T extends THREE.BufferGeometry>(g: T): T => {
      geos.push(g);
      return g;
    };
    const tm = <T extends THREE.Material>(m: T): T => {
      mats.push(m);
      return m;
    };

    const meterRoot = new THREE.Group();

    // 1. Anthracite ABS housing base
    const baseMat = tm(new THREE.MeshStandardMaterial({ color: "#1f2937", roughness: 0.72, metalness: 0.12 }));
    const bezelMat = tm(new THREE.MeshStandardMaterial({ color: "#334155", roughness: 0.5, metalness: 0.25 }));
    const basePlate = new THREE.Mesh(tg(new THREE.BoxGeometry(2.1, 2.75, 0.56)), baseMat);
    basePlate.position.set(0, 0.08, -0.18);
    basePlate.castShadow = true;
    basePlate.receiveShadow = true;
    meterRoot.add(basePlate);

    // Top mounting bracket ear
    const mountTab = new THREE.Mesh(tg(new THREE.BoxGeometry(0.54, 0.28, 0.1)), bezelMat);
    mountTab.position.set(0, 1.54, -0.4);
    meterRoot.add(mountTab);

    // 2. Internal FR-4 Emerald Metrology PCB
    const pcbMat = tm(new THREE.MeshStandardMaterial({ color: "#0b4f3a", roughness: 0.45, metalness: 0.25 }));
    const pcb = new THREE.Mesh(tg(new THREE.BoxGeometry(1.76, 1.86, 0.06)), pcbMat);
    pcb.position.set(0, 0.28, 0.12);
    meterRoot.add(pcb);

    // Metering IC + SMD Oscillator + Relay Block on PCB
    const icMat = tm(new THREE.MeshStandardMaterial({ color: "#111827", roughness: 0.4, metalness: 0.3 }));
    const silverMat = tm(new THREE.MeshStandardMaterial({ color: "#cbd5e1", roughness: 0.22, metalness: 0.92 }));
    const copperMat = tm(new THREE.MeshStandardMaterial({ color: "#c26b2e", roughness: 0.24, metalness: 0.9 }));
    const brassMat = tm(new THREE.MeshStandardMaterial({ color: "#d4a644", roughness: 0.22, metalness: 0.92 }));

    const mcu = new THREE.Mesh(tg(new THREE.BoxGeometry(0.42, 0.42, 0.06)), icMat);
    mcu.position.set(-0.42, -0.16, 0.18);
    meterRoot.add(mcu);

    const xtal = new THREE.Mesh(tg(new THREE.CylinderGeometry(0.06, 0.06, 0.18, 12)), silverMat);
    xtal.rotation.z = Math.PI / 2;
    xtal.position.set(-0.42, 0.16, 0.18);
    meterRoot.add(xtal);

    const relay = new THREE.Mesh(tg(new THREE.BoxGeometry(0.46, 0.48, 0.24)), bezelMat);
    relay.position.set(0.46, -0.16, 0.26);
    meterRoot.add(relay);

    // Copper-wound Toroidal Current Transformer (CT) Coil
    const ferriteMat = tm(new THREE.MeshStandardMaterial({ color: "#27272a", roughness: 0.65, metalness: 0.25 }));
    const ctCore = new THREE.Mesh(tg(new THREE.TorusGeometry(0.24, 0.075, 14, 28)), ferriteMat);
    ctCore.position.set(0, -0.18, 0.22);
    meterRoot.add(ctCore);

    const ctWinding = new THREE.Mesh(tg(new THREE.TorusGeometry(0.24, 0.088, 10, 24)), copperMat);
    ctWinding.position.set(0, -0.18, 0.22);
    ctWinding.scale.set(1, 1, 0.65);
    meterRoot.add(ctWinding);

    // 3. Dynamic Live LCD Readout Panel mounted on front faceplate
    const lcdFrame = new THREE.Mesh(tg(new THREE.BoxGeometry(1.56, 0.96, 0.12)), icMat);
    lcdFrame.position.set(0, 0.72, 0.34);
    meterRoot.add(lcdFrame);

    const initialTex = createMeterLcdTexture({
      consNo,
      meanKwh,
      probPct,
      riskTier,
      tamperDate,
    });
    const lcdMat = tm(
      new THREE.MeshStandardMaterial({
        map: initialTex,
        emissiveMap: initialTex,
        emissive: new THREE.Color("#d9ead3"),
        emissiveIntensity: 0.28,
        roughness: 0.22,
        metalness: 0.04,
      })
    );
    const lcdScreen = new THREE.Mesh(tg(new THREE.PlaneGeometry(1.42, 0.8)), lcdMat);
    lcdScreen.position.set(0, 0.72, 0.405);
    meterRoot.add(lcdScreen);

    // Metrology LED indicator beside LCD
    const pulseMat = tm(
      new THREE.MeshStandardMaterial({
        color: "#dc2626",
        emissive: "#ef4444",
        emissiveIntensity: 1.2,
        roughness: 0.25,
      })
    );
    const pulseLed = new THREE.Mesh(tg(new THREE.SphereGeometry(0.052, 12, 12)), pulseMat);
    pulseLed.position.set(0.7, 0.16, 0.37);
    meterRoot.add(pulseLed);

    // 4. Recessed Lower Brass Terminal Block & Heavy Gauge Feeders (Phase-In, N-In, N-Out, Phase-Out)
    const termBlock = new THREE.Mesh(tg(new THREE.BoxGeometry(1.88, 0.56, 0.36)), icMat);
    termBlock.position.set(0, -0.98, 0.04);
    meterRoot.add(termBlock);

    const terminalXs = [-0.62, -0.21, 0.21, 0.62];
    const wireColors = ["#7c2d12", "#1d4ed8", "#2563eb", "#9a3412"];
    terminalXs.forEach((tx, idx) => {
      const collar = new THREE.Mesh(tg(new THREE.CylinderGeometry(0.095, 0.095, 0.14, 14)), brassMat);
      collar.rotation.x = Math.PI / 2;
      collar.position.set(tx, -0.96, 0.23);
      meterRoot.add(collar);

      // Insulated feeder conductor entering from bottom
      const wireCurve = new THREE.CatmullRomCurve3([
        new THREE.Vector3(tx, -1.78, 0.05),
        new THREE.Vector3(tx, -1.36, 0.12),
        new THREE.Vector3(tx, -1.04, 0.14),
      ]);
      const wireMat = tm(new THREE.MeshStandardMaterial({ color: wireColors[idx], roughness: 0.55, metalness: 0.08 }));
      const wireMesh = new THREE.Mesh(tg(new THREE.TubeGeometry(wireCurve, 12, 0.052, 8, false)), wireMat);
      meterRoot.add(wireMesh);

      // Stripped copper tip inside terminal block
      const tip = new THREE.Mesh(tg(new THREE.CylinderGeometry(0.036, 0.036, 0.16, 8)), copperMat);
      tip.position.set(tx, -0.98, 0.16);
      meterRoot.add(tip);
    });

    // 5. Polycarbonate Front Cover Housing (opaque satin shell normally -> ghost X-Ray when toggled)
    const coverMat = tm(
      new THREE.MeshPhysicalMaterial({
        color: "#d4dce6",
        transparent: true,
        opacity: 0.94,
        roughness: 0.24,
        metalness: 0.08,
        clearcoat: 0.65,
        clearcoatRoughness: 0.12,
        depthWrite: true,
      })
    );
    const coverMesh = new THREE.Mesh(tg(new THREE.BoxGeometry(2.04, 2.08, 0.26)), coverMat);
    coverMesh.position.set(0, 0.34, 0.23);
    meterRoot.add(coverMesh);

    // Outer polycarbonate rim
    const coverRim = new THREE.Mesh(tg(new THREE.BoxGeometry(2.08, 2.12, 0.06)), bezelMat);
    coverRim.position.set(0, 0.34, 0.11);
    meterRoot.add(coverRim);

    // 6. Physical Anti-Tamper Wire Seal + External Physical Bypass Shunt Wire (when tampered / High risk)
    const sealMat = tm(new THREE.MeshStandardMaterial({ color: "#059669", roughness: 0.35, metalness: 0.2 }));
    const sealMesh = new THREE.Mesh(tg(new THREE.CylinderGeometry(0.085, 0.085, 0.1, 16)), sealMat);
    sealMesh.rotation.x = Math.PI / 2;
    sealMesh.position.set(-0.82, -1.12, 0.26);
    meterRoot.add(sealMesh);

    const bypassGroup = new THREE.Group();
    const shuntCurve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(-0.62, -1.04, 0.28),
      new THREE.Vector3(-0.35, -1.32, 0.44),
      new THREE.Vector3(0.35, -1.32, 0.44),
      new THREE.Vector3(0.62, -1.04, 0.28),
    ]);
    const shuntMat = tm(
      new THREE.MeshStandardMaterial({
        color: "#ef4444",
        emissive: "#b91c1c",
        emissiveIntensity: 0.3,
        roughness: 0.3,
        metalness: 0.65,
      })
    );
    const shuntWire = new THREE.Mesh(tg(new THREE.TubeGeometry(shuntCurve, 20, 0.038, 8, false)), shuntMat);
    bypassGroup.add(shuntWire);

    for (const clampX of [-0.62, 0.62]) {
      const clamp = new THREE.Mesh(tg(new THREE.SphereGeometry(0.068, 10, 10)), copperMat);
      clamp.position.set(clampX, -1.04, 0.29);
      bypassGroup.add(clamp);
    }
    meterRoot.add(bypassGroup);

    scene.add(meterRoot);

    refs.current = {
      camera,
      controls,
      coverMat,
      sealMat,
      sealMesh,
      bypassGroup,
      lcdMat,
      lcdTex: initialTex,
      pulseMat,
      glideTarget: null,
      riskTier,
    };

    const ro = new ResizeObserver(() => {
      if (!container) return;
      const nw = Math.max(260, container.clientWidth);
      const nh = Math.max(280, container.clientHeight);
      camera.aspect = nw / nh;
      camera.updateProjectionMatrix();
      renderer.setSize(nw, nh);
    });
    ro.observe(container);

    const clock = new THREE.Clock();
    let raf = 0;
    const animate = () => {
      raf = window.requestAnimationFrame(animate);
      if (document.hidden) return;
      const t = clock.getElapsedTime();

      const cur = refs.current;
      if (cur) {
        if (cur.glideTarget) {
          camera.position.lerp(cur.glideTarget.cam, 0.12);
          controls.target.lerp(cur.glideTarget.target, 0.12);
          if (camera.position.distanceTo(cur.glideTarget.cam) < 0.04) {
            cur.glideTarget = null;
          }
        }
        const blink = cur.riskTier === "High" ? 0.4 + 1.8 * Math.max(0, Math.sin(t * 7.5)) : 0.3 + 0.9 * Math.max(0, Math.sin(t * 2.8));
        cur.pulseMat.emissiveIntensity = blink;
      }
      controls.update();
      renderer.render(scene, camera);
    };
    animate();

    return () => {
      window.cancelAnimationFrame(raf);
      ro.disconnect();
      controls.dispose();
      envTex.dispose();
      roomEnv.dispose();
      pmrem.dispose();
      if (refs.current?.lcdTex) refs.current.lcdTex.dispose();
      for (const g of geos) g.dispose();
      for (const m of mats) m.dispose();
      renderer.dispose();
      refs.current = null;
    };
  }, []);

  // Sync live LCD screen & physical tamper bypass wire without rebuilding scene
  useEffect(() => {
    const cur = refs.current;
    if (!cur) return;

    const nextTex = createMeterLcdTexture({ consNo, meanKwh, probPct, riskTier, tamperDate });
    cur.lcdMat.map = nextTex;
    cur.lcdMat.emissiveMap = nextTex;
    cur.lcdMat.needsUpdate = true;
    if (cur.lcdTex) cur.lcdTex.dispose();
    cur.lcdTex = nextTex;
    cur.riskTier = riskTier;

    const isTampered = riskTier === "High" || tamperDetected;
    cur.bypassGroup.visible = isTampered;
    cur.sealMat.color.set(isTampered ? "#dc2626" : "#059669");
    cur.sealMesh.scale.setScalar(isTampered ? 0.72 : 1.0);
  }, [consNo, meanKwh, probPct, riskTier, tamperDetected, tamperDate]);

  // Sync X-ray housing transparency & camera angle presets
  useEffect(() => {
    const cur = refs.current;
    if (!cur) return;
    cur.coverMat.opacity = xray ? 0.06 : 0.94;
    cur.coverMat.depthWrite = !xray;
    cur.coverMat.needsUpdate = true;
  }, [xray]);

  const setPresetView = (mode: "front" | "terminals") => {
    setViewMode(mode);
    const cur = refs.current;
    if (!cur) return;
    cur.glideTarget =
      mode === "terminals"
        ? { cam: new THREE.Vector3(0.45, -1.05, 3.3), target: new THREE.Vector3(0, -1.02, 0.18) }
        : { cam: new THREE.Vector3(1.6, 0.7, 5.1), target: new THREE.Vector3(0, -0.05, 0) };
  };

  if (webglError) {
    return (
      <div className="panel-subtle p-4 text-xs" style={{ color: "var(--text-secondary)" }}>
        3D Hardware Twin unavailable ({webglError}).
      </div>
    );
  }

  const isBypassVisible = riskTier === "High" || tamperDetected;

  return (
    <div className="panel p-4 flex flex-col justify-between gap-3 h-full">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-sm font-semibold flex items-center gap-1.5">
            <Cpu className="w-4 h-4" style={{ color: "var(--accent)" }} />
            3D IEC Smart Meter Hardware Twin
          </h2>
          <p className="text-[11px]" style={{ color: "var(--text-secondary)" }}>
            Drag 360° to inspect internal CT coil, FR-4 PCB &amp; terminal clamps
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          <button
            type="button"
            onClick={() => setXray((v) => !v)}
            aria-pressed={xray}
            className="inline-flex items-center gap-1 px-2.5 py-1 rounded text-[11px] font-semibold border cursor-pointer"
            style={{
              backgroundColor: xray ? "var(--accent)" : "var(--bg-canvas)",
              borderColor: xray ? "var(--accent)" : "var(--border-strong)",
              color: xray ? "#ffffff" : "var(--text-secondary)",
            }}
          >
            <Eye className="w-3 h-3" aria-hidden="true" /> X-Ray Cover
          </button>

          <div
            className="inline-flex rounded border overflow-hidden"
            style={{ borderColor: "var(--border-strong)" }}
          >
            {(
              [
                ["front", "Front"],
                ["terminals", "Terminals"],
              ] as const
            ).map(([m, label]) => (
              <button
                key={m}
                type="button"
                onClick={() => setPresetView(m)}
                aria-pressed={viewMode === m}
                className="px-2 py-1 text-[11px] font-semibold cursor-pointer"
                style={{
                  backgroundColor: viewMode === m ? "var(--accent-soft)" : "var(--bg-canvas)",
                  color: viewMode === m ? "var(--accent)" : "var(--text-secondary)",
                }}
              >
                {label}
              </button>
            ))}
          </div>

          <button
            type="button"
            onClick={() => setPresetView(viewMode)}
            className="p-1.5 rounded border cursor-pointer btn-secondary"
            aria-label="Reset 3D camera view"
            title="Reset 3D camera view"
          >
            <RotateCcw className="w-3 h-3" />
          </button>
        </div>
      </div>

      <div className="relative w-full h-[300px]">
        <div
          ref={containerRef}
          className="w-full h-full rounded-lg border overflow-hidden"
          style={{
            borderColor: "var(--border-subtle)",
            background: "radial-gradient(circle at 50% 35%, rgba(59,130,246,0.10), transparent 72%)",
          }}
          aria-label="Interactive 3D Smart Meter Hardware Twin"
        />
        <div
          className="hud-glass pointer-events-none absolute bottom-2 left-2 px-2 py-1 text-[10px]"
          style={{ color: "var(--text-secondary)" }}
        >
          Drag to rotate · Scroll to zoom
        </div>
      </div>

      <div
        className="panel-subtle px-3 py-2 text-xs flex items-center justify-between gap-2"
        style={{ color: isBypassVisible ? "var(--signal-high)" : "var(--signal-low)" }}
      >
        <span className="inline-flex items-center gap-1.5 font-semibold">
          {isBypassVisible ? <ShieldAlert className="w-3.5 h-3.5 shrink-0" /> : <ShieldCheck className="w-3.5 h-3.5 shrink-0" />}
          {isBypassVisible
            ? "Physical Phase-to-Phase Bypass Shunt Modeled"
            : "Seal Circuit Intact · Current Flow Through CT Coil"}
        </span>
        <span className="font-mono-code text-[11px]" style={{ color: "var(--text-secondary)" }}>
          {meanKwh !== null ? `${meanKwh.toFixed(1)} kWh/d` : "N/A"}
        </span>
      </div>
    </div>
  );
}
