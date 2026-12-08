"use client";

import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import * as THREE from "three";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";
import { Sky } from "three/examples/jsm/objects/Sky.js";
import {
  Camera,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Eye,
  FileDown,
  Layers,
  Maximize2,
  Minimize2,
  Moon,
  Pause,
  Play,
  Route,
  Search,
  Sun,
  Sunrise,
  Sunset,
  X,
} from "lucide-react";
import { api, type BatchResponse, type CaseStatus } from "@/lib/api";
import { RiskBadge } from "@/components/RiskBadge";
import { useToast } from "@/components/ToastProvider";
import {
  createAsphaltTextures,
  createConcreteTextures,
  createFacadeTextures,
  disposeTextures,
} from "@/lib/pbrTextures";

export type QueueRow = BatchResponse["queue"][number];

type TimeOfDay = "morning" | "midday" | "golden" | "night";
type VisualMode = "architectural" | "thermal";
type CameraPresetKey = "overview" | "substation" | "street" | "topdown";

interface LightingConfig {
  label: string;
  elevationDeg: number;
  azimuthDeg: number;
  sunColor: string;
  sunIntensity: number;
  hemiSky: string;
  hemiGround: string;
  hemiIntensity: number;
  fogColor: string;
  fogDensity: number;
  exposure: number;
  turbidity: number;
  rayleigh: number;
  mieCoefficient: number;
  mieDirectionalG: number;
  isNight: boolean;
}

const LIGHTING_PRESETS: Record<TimeOfDay, LightingConfig> = {
  morning: {
    label: "Morning",
    elevationDeg: 24,
    azimuthDeg: 118,
    sunColor: "#fff1dc",
    sunIntensity: 2.35,
    hemiSky: "#cfe3f8",
    hemiGround: "#8d8a84",
    hemiIntensity: 0.72,
    fogColor: "#dce6f2",
    fogDensity: 0.0032,
    exposure: 0.96,
    turbidity: 4.0,
    rayleigh: 1.5,
    mieCoefficient: 0.005,
    mieDirectionalG: 0.82,
    isNight: false,
  },
  midday: {
    label: "Midday Heatwave",
    elevationDeg: 62,
    azimuthDeg: 158,
    sunColor: "#fffaf2",
    sunIntensity: 2.8,
    hemiSky: "#dbeafe",
    hemiGround: "#9e988e",
    hemiIntensity: 0.85,
    fogColor: "#e3ebf3",
    fogDensity: 0.0026,
    exposure: 1.0,
    turbidity: 2.8,
    rayleigh: 1.1,
    mieCoefficient: 0.004,
    mieDirectionalG: 0.78,
    isNight: false,
  },
  golden: {
    label: "Golden Hour",
    elevationDeg: 9,
    azimuthDeg: 242,
    sunColor: "#ffb870",
    sunIntensity: 2.4,
    hemiSky: "#e9c496",
    hemiGround: "#6f675f",
    hemiIntensity: 0.58,
    fogColor: "#e6cdb5",
    fogDensity: 0.0042,
    exposure: 0.92,
    turbidity: 8.5,
    rayleigh: 2.7,
    mieCoefficient: 0.01,
    mieDirectionalG: 0.88,
    isNight: false,
  },
  night: {
    label: "Night Shift",
    elevationDeg: -4,
    azimuthDeg: 220,
    sunColor: "#8fb1e8",
    sunIntensity: 0.52,
    hemiSky: "#1f3052",
    hemiGround: "#101622",
    hemiIntensity: 0.48,
    fogColor: "#0e1626",
    fogDensity: 0.0052,
    exposure: 0.85,
    turbidity: 2.0,
    rayleigh: 0.4,
    mieCoefficient: 0.003,
    mieDirectionalG: 0.65,
    isNight: true,
  },
};

const CAMERA_PRESETS: Record<CameraPresetKey, { label: string; pos: [number, number, number]; target: [number, number, number] }> = {
  overview: { label: "Feeder Overview", pos: [50, 38, 56], target: [-8, 4, 0] },
  substation: { label: "Substation", pos: [-54, 13, 3], target: [-70, 5, -11.5] },
  street: { label: "Street Audit", pos: [-46, 8, 4.5], target: [24, 5, 0] },
  topdown: { label: "Top-Down GIS", pos: [0, 96, 12], target: [0, 0, 0] },
};

const TIER_COLORS: Record<string, string> = {
  High: "#dc2626",
  Watchlist: "#d97706",
  Low: "#059669",
};

interface BuildingLot {
  x: number;
  z: number;
  faceZ: number;
  poleIdx: number;
  meter: QueueRow;
  w: number;
  d: number;
  h: number;
  paletteIdx: 0 | 1 | 2;
}

function makeCatenaryCurve(
  a: THREE.Vector3,
  b: THREE.Vector3,
  sag: number,
  segments = 14
): THREE.CatmullRomCurve3 {
  const pts: THREE.Vector3[] = [];
  for (let i = 0; i <= segments; i++) {
    const t = i / segments;
    const p = new THREE.Vector3().lerpVectors(a, b, t);
    p.y -= 4 * sag * t * (1 - t);
    pts.push(p);
  }
  return new THREE.CatmullRomCurve3(pts);
}

function buildUrbanLots(meters: QueueRow[]): BuildingLot[] {
  // Deterministic 48 real-scale urban feeder parcels flanking the central boulevard & side avenue
  const gridSlots: Array<{ x: number; z: number; faceSign: number }> = [];
  const xCols = [-58, -44, -30, -16, 16, 30, 44, 58];
  const zRows = [-18, 18, -36, 36, -54, 54];
  for (const z of zRows) {
    for (const x of xCols) {
      gridSlots.push({ x, z, faceSign: z < 0 ? 1 : -1 });
    }
  }

  const poleXs = [-56, -28, -10, 14, 38, 62];
  return meters.slice(0, gridSlots.length).map((m, idx) => {
    const slot = gridSlots[idx];
    // Deterministic seeded variation for realistic streetscape rhythm
    const seed = idx * 37 + m.lvl_mean * 3.1;
    const w = 7.4 + (seed % 3.2);
    const d = 7.0 + ((seed * 1.7) % 2.8);
    // Physical building height scales cleanly with daily baseline consumption (2 to 8 stories)
    const floors = Math.max(2, Math.min(8, Math.round(1.6 + Math.sqrt(Math.max(m.lvl_mean, 0.5)) * 1.1)));
    const h = floors * 3.15;
    const faceZ = slot.z + slot.faceSign * (d / 2 + 0.14);

    // Nearest sidewalk utility pole along boulevard
    let nearestPole = 0;
    let bestDist = Infinity;
    const sideOffset = slot.z < 0 ? 0 : poleXs.length;
    poleXs.forEach((px, pIdx) => {
      const dist = Math.abs(slot.x - px);
      if (dist < bestDist) {
        bestDist = dist;
        nearestPole = sideOffset + pIdx;
      }
    });

    return {
      x: slot.x,
      z: slot.z,
      faceZ,
      poleIdx: nearestPole,
      meter: m,
      w,
      d,
      h,
      paletteIdx: (idx % 3) as 0 | 1 | 2,
    };
  });
}

export function GridDigitalTwin3D({
  queue,
  onCaseUpdated,
}: {
  queue: QueueRow[];
  onCaseUpdated: (consNo: string, status: CaseStatus, notes: string) => void;
}) {
  const toast = useToast();
  const containerRef = useRef<HTMLDivElement | null>(null);
  const viewportRef = useRef<HTMLDivElement | null>(null);

  const [timeOfDay, setTimeOfDay] = useState<TimeOfDay>("morning");
  const [visualMode, setVisualMode] = useState<VisualMode>("architectural");
  const [tierFilter, setTierFilter] = useState<Record<string, boolean>>({
    High: true,
    Watchlist: true,
    Low: true,
  });
  const [showCables, setShowCables] = useState(true);
  const [showBypassMarkers, setShowBypassMarkers] = useState(true);
  const [showDispatchRoute, setShowDispatchRoute] = useState(true);
  const [animateFlow, setAnimateFlow] = useState(true);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [activePreset, setActivePreset] = useState<CameraPresetKey | null>("overview");
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [webglError, setWebglError] = useState<string | null>(null);

  // Case editor state for selected building
  const [drawerStatus, setDrawerStatus] = useState<CaseStatus>("queued");
  const [drawerNotes, setDrawerNotes] = useState("");
  const [savingCase, setSavingCase] = useState(false);
  const [savedToast, setSavedToast] = useState<string | null>(null);

  // Balanced showcase of top-48 meters across tiers so the urban feeder represents real grid risk mix
  const sceneMeters = useMemo(() => {
    if (!queue || queue.length === 0) return [];
    const highs = queue.filter((q) => q.risk_tier === "High").slice(0, 16);
    const watches = queue.filter((q) => q.risk_tier === "Watchlist").slice(0, 14);
    const lows = queue.filter((q) => q.risk_tier === "Low").slice(0, 18);
    const picked = new Set([...highs, ...watches, ...lows].map((q) => q.cons_no));
    const extras = queue.filter((q) => !picked.has(q.cons_no)).slice(0, Math.max(0, 48 - picked.size));
    return [...highs, ...watches, ...lows, ...extras].slice(0, 48);
  }, [queue]);

  const lots = useMemo(() => buildUrbanLots(sceneMeters), [sceneMeters]);
  const highLots = useMemo(() => lots.filter((l) => l.meter.risk_tier === "High"), [lots]);
  const sortedLots = useMemo(() => [...lots].sort((a, b) => a.meter.rank - b.meter.rank), [lots]);
  const selectedLot = useMemo(() => lots.find((l) => l.meter.cons_no === selectedId) || null, [lots, selectedId]);
  const activeHighIndex = useMemo(
    () => (selectedId ? highLots.findIndex((l) => l.meter.cons_no === selectedId) : -1),
    [highLots, selectedId]
  );

  useEffect(() => {
    if (!selectedLot) return;
    setDrawerStatus(selectedLot.meter.case_status || "queued");
    setDrawerNotes(selectedLot.meter.case_notes || "");
    setSavedToast(null);
  }, [selectedLot]);

  // Respect OS reduced-motion preference on mount
  useEffect(() => {
    if (typeof window !== "undefined" && window.matchMedia?.("(prefers-reduced-motion: reduce)").matches) {
      setAnimateFlow(false);
    }
  }, []);

  // Live scene handles for zero-rebuild lighting / layer / camera toggles
  const sceneRefs = useRef<{
    scene: THREE.Scene;
    camera: THREE.PerspectiveCamera;
    renderer: THREE.WebGLRenderer;
    controls: OrbitControls;
    sky: Sky;
    sunLight: THREE.DirectionalLight;
    hemiLight: THREE.HemisphereLight;
    buildingGroups: Map<string, THREE.Group>;
    buildingFacadeMats: Map<string, { archMat: THREE.MeshStandardMaterial; thermalMat: THREE.MeshStandardMaterial; mesh: THREE.Mesh }>;
    ringMeshes: Map<string, THREE.Mesh>;
    bypassGroups: THREE.Group[];
    cablesGroup: THREE.Group;
    routeGroup: THREE.Group;
    streetLamps: { bulbMat: THREE.MeshStandardMaterial; lights: THREE.PointLight[] };
    flowDots: Array<{ curve: THREE.CatmullRomCurve3; mesh: THREE.Mesh; speed: number; phase: number; consNo: string; tier: string }>;
    glideTarget: { cam: THREE.Vector3; target: THREE.Vector3 } | null;
    facadeSetsDayNight: { day: ReturnType<typeof createFacadeTextures>[]; night: ReturnType<typeof createFacadeTextures>[] };
  } | null>(null);

  const glideTo = useCallback((camPos: [number, number, number], targetPos: [number, number, number]) => {
    const refs = sceneRefs.current;
    if (!refs) return;
    refs.glideTarget = {
      cam: new THREE.Vector3(...camPos),
      target: new THREE.Vector3(...targetPos),
    };
  }, []);

  const focusBuilding = useCallback(
    (lot: BuildingLot) => {
      setActivePreset(null);
      setSelectedId(lot.meter.cons_no);
      const offsetZ = lot.z < 0 ? 22 : -22;
      glideTo([lot.x + 14, Math.max(12, lot.h * 0.78 + 4), lot.z + offsetZ], [lot.x, lot.h * 0.45, lot.z]);
    },
    [glideTo]
  );

  const stepHighRisk = useCallback(
    (dir: -1 | 1) => {
      if (highLots.length === 0) return;
      const nextIdx =
        activeHighIndex < 0
          ? dir > 0
            ? 0
            : highLots.length - 1
          : (activeHighIndex + dir + highLots.length) % highLots.length;
      focusBuilding(highLots[nextIdx]);
    },
    [highLots, activeHighIndex, focusBuilding]
  );

  // Keyboard shortcuts ('Escape' closes drawer, '[' and ']' step through High-risk suspects) & fullscreen listener
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement | null;
      const tag = target?.tagName?.toLowerCase();
      const typing = tag === "input" || tag === "textarea" || tag === "select" || Boolean(target?.isContentEditable);
      if (e.key === "Escape") {
        setSelectedId(null);
        return;
      }
      if (!typing && e.key === "[") {
        e.preventDefault();
        stepHighRisk(-1);
      } else if (!typing && e.key === "]") {
        e.preventDefault();
        stepHighRisk(1);
      }
    };
    const onFullscreenChange = () => {
      setIsFullscreen(document.fullscreenElement === viewportRef.current);
    };
    window.addEventListener("keydown", onKeyDown);
    document.addEventListener("fullscreenchange", onFullscreenChange);
    return () => {
      window.removeEventListener("keydown", onKeyDown);
      document.removeEventListener("fullscreenchange", onFullscreenChange);
    };
  }, [stepHighRisk]);

  // Clear active camera preset badge when user starts dragging the 3D canvas
  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;
    const onPointerDown = () => setActivePreset(null);
    el.addEventListener("pointerdown", onPointerDown);
    return () => el.removeEventListener("pointerdown", onPointerDown);
  }, []);

  const toggleFullscreen = async () => {
    if (!viewportRef.current) return;
    try {
      if (document.fullscreenElement === viewportRef.current) {
        await document.exitFullscreen();
      } else {
        await viewportRef.current.requestFullscreen();
      }
    } catch {
      toast.error("Fullscreen mode unavailable in this browser context");
    }
  };

  // Build WebGL scene once when lots change cleanly
  useEffect(() => {
    const container = containerRef.current;
    if (!container || lots.length === 0) return;

    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "high-performance" });
    } catch (err) {
      setWebglError(err instanceof Error ? err.message : "WebGL2 context unavailable on this device.");
      return;
    }

    const width = Math.max(320, container.clientWidth);
    const height = Math.max(420, container.clientHeight);
    renderer.setSize(width, height);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 0.96;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;

    container.innerHTML = "";
    container.appendChild(renderer.domElement);

    const scene = new THREE.Scene();
    scene.fog = new THREE.FogExp2("#dce6f2", 0.0032);

    const camera = new THREE.PerspectiveCamera(45, width / height, 0.4, 520);
    camera.position.set(...CAMERA_PRESETS.overview.pos);

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.target.set(...CAMERA_PRESETS.overview.target);
    controls.enableDamping = true;
    controls.dampingFactor = 0.06;
    controls.maxPolarAngle = Math.PI / 2 - 0.03;
    controls.minDistance = 8;
    controls.maxDistance = 155;
    controls.update();

    // Physically realistic environment reflection lighting
    const pmrem = new THREE.PMREMGenerator(renderer);
    const roomEnv = new RoomEnvironment();
    const envTarget = pmrem.fromScene(roomEnv, 0.04);
    scene.environment = envTarget.texture;
    scene.environmentIntensity = 0.48;

    const sky = new Sky();
    sky.scale.setScalar(4500);
    scene.add(sky);

    const sunLight = new THREE.DirectionalLight("#fff1dc", 2.35);
    sunLight.castShadow = true;
    sunLight.shadow.mapSize.set(2048, 2048);
    sunLight.shadow.camera.near = 10;
    sunLight.shadow.camera.far = 260;
    sunLight.shadow.camera.left = -95;
    sunLight.shadow.camera.right = 95;
    sunLight.shadow.camera.top = 95;
    sunLight.shadow.camera.bottom = -95;
    sunLight.shadow.bias = -0.0005;
    scene.add(sunLight);

    const hemiLight = new THREE.HemisphereLight("#cfe3f8", "#8d8a84", 0.72);
    scene.add(hemiLight);

    const maxAniso = Math.min(8, renderer.capabilities.getMaxAnisotropy());
    const disposableTextures: THREE.Texture[] = [];
    const disposableGeometries: THREE.BufferGeometry[] = [];
    const disposableMaterials: THREE.Material[] = [];

    const trackGeo = <T extends THREE.BufferGeometry>(g: T): T => {
      disposableGeometries.push(g);
      return g;
    };
    const trackMat = <T extends THREE.Material>(m: T): T => {
      disposableMaterials.push(m);
      return m;
    };

    const asphalt = createAsphaltTextures(1, 8, maxAniso);
    const crossAsphalt = createAsphaltTextures(1, 6, maxAniso);
    const concrete = createConcreteTextures(14, 14, maxAniso);
    disposableTextures.push(...asphalt.textures, ...crossAsphalt.textures, ...concrete.textures);

    const dayFacades = ([0, 1, 2] as const).map((i) => createFacadeTextures(i, false, maxAniso));
    const nightFacades = ([0, 1, 2] as const).map((i) => createFacadeTextures(i, true, maxAniso));
    for (const s of [...dayFacades, ...nightFacades]) {
      disposableTextures.push(...s.textures);
    }

    // 1. Ground terrain + Sidewalk District Blocks + Central Boulevard + Cross Street
    const groundGeo = trackGeo(new THREE.PlaneGeometry(320, 320));
    const groundMat = trackMat(new THREE.MeshStandardMaterial({ color: "#b6bcc4", roughness: 0.96, metalness: 0.0 }));
    const ground = new THREE.Mesh(groundGeo, groundMat);
    ground.rotation.x = -Math.PI / 2;
    ground.position.y = -0.04;
    ground.receiveShadow = true;
    scene.add(ground);

    const sidewalkGeo = trackGeo(new THREE.BoxGeometry(158, 0.14, 134));
    const sidewalkMat = trackMat(
      new THREE.MeshStandardMaterial({
        map: concrete.map,
        bumpMap: concrete.bumpMap,
        bumpScale: 0.04,
        roughness: 0.9,
        metalness: 0.02,
      })
    );
    const sidewalk = new THREE.Mesh(sidewalkGeo, sidewalkMat);
    sidewalk.position.y = 0.02;
    sidewalk.receiveShadow = true;
    scene.add(sidewalk);

    // Main Boulevard (East-West)
    const roadMainGeo = trackGeo(new THREE.PlaneGeometry(164, 12));
    const roadMainMat = trackMat(
      new THREE.MeshStandardMaterial({
        map: asphalt.map,
        bumpMap: asphalt.bumpMap,
        bumpScale: 0.06,
        roughness: 0.88,
        metalness: 0.04,
      })
    );
    const roadMain = new THREE.Mesh(roadMainGeo, roadMainMat);
    roadMain.rotation.x = -Math.PI / 2;
    roadMain.rotation.z = Math.PI / 2;
    roadMain.position.y = 0.1;
    // PlaneGeometry rotated along X-axis neatly
    roadMain.rotation.set(-Math.PI / 2, 0, Math.PI / 2);
    // Wait: rotating a 164x12 plane by z=pi/2 flips width/height! Use exact Plane(12, 164) rotated z=pi/2 cleanly!
    scene.remove(roadMain);

    const roadEBGeo = trackGeo(new THREE.PlaneGeometry(12, 164));
    const roadEB = new THREE.Mesh(roadEBGeo, roadMainMat);
    roadEB.rotation.set(-Math.PI / 2, 0, Math.PI / 2);
    roadEB.position.y = 0.105;
    roadEB.receiveShadow = true;
    scene.add(roadEB);

    // Cross Street (North-South at X = 0)
    const roadNSMat = trackMat(
      new THREE.MeshStandardMaterial({
        map: crossAsphalt.map,
        bumpMap: crossAsphalt.bumpMap,
        bumpScale: 0.06,
        roughness: 0.88,
        metalness: 0.04,
      })
    );
    const roadNSGeo = trackGeo(new THREE.PlaneGeometry(10, 140));
    const roadNS = new THREE.Mesh(roadNSGeo, roadNSMat);
    roadNS.rotation.x = -Math.PI / 2;
    roadNS.position.y = 0.11;
    roadNS.receiveShadow = true;
    scene.add(roadNS);

    // 2. Corner MV/LV Pole-Mounted Transformer Substation (Corner Plaza X = -14, Z = -12 -> wait: X=-16,Z=-18 has lot #3; let's place Substation in clean central plaza at X=0 offset OR X=-7, Z=-10? No, lots start X=-16 and X=16! Between X=-6 and X=6 is roadNS! Wait: X=-8.5, Z=-10.5 is clear! Even cleaner: Substation Corner Pad at X = -72, Z = 0? No, let's put a dedicated corner substation yard at X = -70, Z = -10.5 -> clear of X=-58 lot and north of road! Wait: X = -70, Z = -11 has width 7, clear of X=-58 (halfW=5.3 -> ends -63.3)!)
    const subX = -70;
    const subZ = -11.5;
    const subGroup = new THREE.Group();
    const steelMat = trackMat(new THREE.MeshStandardMaterial({ color: "#8a94a3", metalness: 0.82, roughness: 0.34 }));
    const darkSteelMat = trackMat(new THREE.MeshStandardMaterial({ color: "#334155", metalness: 0.72, roughness: 0.4 }));
    const tankMat = trackMat(new THREE.MeshStandardMaterial({ color: "#526071", metalness: 0.65, roughness: 0.42 }));
    const porcelainMat = trackMat(
      new THREE.MeshPhysicalMaterial({ color: "#cbd5e1", metalness: 0.05, roughness: 0.1, clearcoat: 1.0, clearcoatRoughness: 0.08 })
    );
    const copperMat = trackMat(new THREE.MeshStandardMaterial({ color: "#b87333", metalness: 0.88, roughness: 0.25 }));
    const padMesh = new THREE.Mesh(
      trackGeo(new THREE.BoxGeometry(6.8, 0.35, 5.2)),
      trackMat(new THREE.MeshStandardMaterial({ color: "#9aa3af", roughness: 0.88 }))
    );
    padMesh.position.set(subX, 0.22, subZ);
    padMesh.castShadow = true;
    padMesh.receiveShadow = true;
    subGroup.add(padMesh);

    // Twin H-frame substation gantry poles
    const hPoleGeo = trackGeo(new THREE.CylinderGeometry(0.18, 0.22, 9.6, 12));
    for (const dx of [-1.8, 1.8]) {
      const p = new THREE.Mesh(hPoleGeo, steelMat);
      p.position.set(subX + dx, 4.9, subZ);
      p.castShadow = true;
      subGroup.add(p);
    }
    const crossBeam = new THREE.Mesh(trackGeo(new THREE.BoxGeometry(5.2, 0.24, 0.28)), steelMat);
    crossBeam.position.set(subX, 5.2, subZ);
    crossBeam.castShadow = true;
    subGroup.add(crossBeam);
    const hvBeam = new THREE.Mesh(trackGeo(new THREE.BoxGeometry(5.2, 0.2, 0.24)), steelMat);
    hvBeam.position.set(subX, 8.8, subZ);
    subGroup.add(hvBeam);

    // Oil-cooled MV/LV transformer drum + radiator fins + 3 porcelain bushings
    const xfmrTank = new THREE.Mesh(trackGeo(new THREE.BoxGeometry(2.2, 2.1, 1.5)), tankMat);
    xfmrTank.position.set(subX, 6.4, subZ);
    xfmrTank.castShadow = true;
    subGroup.add(xfmrTank);
    const finGeo = trackGeo(new THREE.BoxGeometry(0.08, 1.6, 1.75));
    for (let fx = -0.85; fx <= 0.86; fx += 0.28) {
      const fin = new THREE.Mesh(finGeo, darkSteelMat);
      fin.position.set(subX + fx, 6.35, subZ);
      subGroup.add(fin);
    }
    const bushGeo = trackGeo(new THREE.CylinderGeometry(0.11, 0.14, 0.9, 10));
    for (const bx of [-0.65, 0, 0.65]) {
      const b = new THREE.Mesh(bushGeo, porcelainMat);
      b.position.set(subX + bx, 7.85, subZ);
      subGroup.add(b);
    }

    // LV Feeder Cabinet next to gantry
    const feederCab = new THREE.Mesh(trackGeo(new THREE.BoxGeometry(1.5, 1.9, 0.9)), trackMat(new THREE.MeshStandardMaterial({ color: "#cbd5e1", metalness: 0.35, roughness: 0.45 })));
    feederCab.position.set(subX + 2.2, 1.3, subZ + 1.2);
    feederCab.castShadow = true;
    subGroup.add(feederCab);
    scene.add(subGroup);

    // 3. Sidewalk Utility Poles, Overhead 3-Phase Catenary Feeder Lines & Streetlamps
    const cablesGroup = new THREE.Group();
    const bypassGroups: THREE.Group[] = [];
    const poleXs = [-56, -28, -10, 14, 38, 62];
    const polePositions: THREE.Vector3[] = [];
    const lampBulbs = trackMat(
      new THREE.MeshStandardMaterial({
        color: "#e2e8f0",
        emissive: "#fbbf24",
        emissiveIntensity: 0.0,
        roughness: 0.2,
      })
    );
    const lampLights: THREE.PointLight[] = [];

    const poleGeo = trackGeo(new THREE.CylinderGeometry(0.13, 0.19, 8.6, 10));
    const poleWoodMat = trackMat(new THREE.MeshStandardMaterial({ color: "#8c8478", roughness: 0.88, metalness: 0.08 }));
    const armGeo = trackGeo(new THREE.BoxGeometry(0.14, 0.14, 1.8));
    const cableMat = trackMat(new THREE.MeshStandardMaterial({ color: "#1e293b", metalness: 0.45, roughness: 0.55 }));

    for (const zSide of [-7.1, 7.1]) {
      const sidePoles: THREE.Vector3[] = [];
      for (let i = 0; i < poleXs.length; i++) {
        const px = poleXs[i];
        const pz = zSide;
        const pMesh = new THREE.Mesh(poleGeo, poleWoodMat);
        pMesh.position.set(px, 4.35, pz);
        pMesh.castShadow = true;
        scene.add(pMesh);

        const arm = new THREE.Mesh(armGeo, steelMat);
        arm.position.set(px, 8.1, pz);
        scene.add(arm);

        const poleTop = new THREE.Vector3(px, 8.1, pz);
        polePositions.push(poleTop);
        sidePoles.push(poleTop);

        // Streetlamp arm every 2nd pole facing over boulevard
        if (i % 2 === 0) {
          const lumArm = new THREE.Mesh(trackGeo(new THREE.BoxGeometry(0.1, 0.1, 2.2)), steelMat);
          lumArm.position.set(px, 6.2, pz - Math.sign(pz) * 1.0);
          scene.add(lumArm);
          const bulb = new THREE.Mesh(trackGeo(new THREE.BoxGeometry(0.55, 0.12, 0.28)), lampBulbs);
          bulb.position.set(px, 6.12, pz - Math.sign(pz) * 2.0);
          scene.add(bulb);

          const pt = new THREE.PointLight("#ffcf87", 0.0, 26, 1.6);
          pt.position.set(px, 5.8, pz - Math.sign(pz) * 2.0);
          scene.add(pt);
          lampLights.push(pt);
        }
      }

      // Connect 3-phase LV overhead feeder cables between consecutive sidewalk poles
      for (let i = 0; i < sidePoles.length - 1; i++) {
        for (const dz of [-0.65, 0, 0.65]) {
          const a = new THREE.Vector3(sidePoles[i].x, sidePoles[i].y, sidePoles[i].z + dz);
          const b = new THREE.Vector3(sidePoles[i + 1].x, sidePoles[i + 1].y, sidePoles[i + 1].z + dz);
          const curve = makeCatenaryCurve(a, b, 0.42, 12);
          const tGeo = trackGeo(new THREE.TubeGeometry(curve, 12, 0.032, 5, false));
          cablesGroup.add(new THREE.Mesh(tGeo, cableMat));
        }
      }
    }

    // Feeders from Substation gantry to first boulevard pole(s)
    const subOutTop = new THREE.Vector3(subX + 1.8, 7.6, subZ);
    for (const firstPole of [polePositions[0], polePositions[poleXs.length]]) {
      const fCurve = makeCatenaryCurve(subOutTop, firstPole, 0.48, 12);
      cablesGroup.add(new THREE.Mesh(trackGeo(new THREE.TubeGeometry(fCurve, 12, 0.045, 6, false)), cableMat));
    }

    // Restrained Mediterranean olive-green trees along the boulevard edge
    const trunkMat = trackMat(new THREE.MeshStandardMaterial({ color: "#6e5a49", roughness: 0.92 }));
    const foliageMat = trackMat(new THREE.MeshStandardMaterial({ color: "#556b4e", roughness: 0.85 }));
    const trunkGeo = trackGeo(new THREE.CylinderGeometry(0.14, 0.2, 2.2, 7));
    const canopyGeo = trackGeo(new THREE.DodecahedronGeometry(1.35, 1));
    for (const tx of [-50, -37, -21, 21, 35, 51]) {
      for (const tz of [-9.4, 9.4]) {
        const trunk = new THREE.Mesh(trunkGeo, trunkMat);
        trunk.position.set(tx, 1.15, tz);
        trunk.castShadow = true;
        scene.add(trunk);
        const canopy = new THREE.Mesh(canopyGeo, foliageMat);
        canopy.position.set(tx, 2.95, tz);
        canopy.scale.set(1.05, 0.82, 1.05);
        canopy.castShadow = true;
        scene.add(canopy);
      }
    }

    // 4. 48 Multi-Story Neighborhood Buildings mapped 1-to-1 to scored SGCC meters
    const buildingGroups = new Map<string, THREE.Group>();
    const buildingFacadeMats = new Map<
      string,
      { archMat: THREE.MeshStandardMaterial; thermalMat: THREE.MeshStandardMaterial; mesh: THREE.Mesh }
    >();
    const ringMeshes = new Map<string, THREE.Mesh>();
    const clickableMeshes: THREE.Mesh[] = [];
    const flowDots: Array<{ curve: THREE.CatmullRomCurve3; mesh: THREE.Mesh; speed: number; phase: number; consNo: string; tier: string }> = [];

    const roofParapetMat = trackMat(new THREE.MeshStandardMaterial({ color: "#c2c7cf", roughness: 0.85 }));
    const hvacMat = trackMat(new THREE.MeshStandardMaterial({ color: "#94a3b8", metalness: 0.55, roughness: 0.45 }));
    const cabinetMat = trackMat(new THREE.MeshStandardMaterial({ color: "#e2e8f0", metalness: 0.25, roughness: 0.4 }));
    const bypassWireMat = trackMat(
      new THREE.MeshStandardMaterial({ color: "#ef4444", emissive: "#b91c1c", emissiveIntensity: 0.35, roughness: 0.35 })
    );
    const serviceDropMat = trackMat(new THREE.MeshStandardMaterial({ color: "#334155", roughness: 0.6 }));

    lots.forEach((lot, idx) => {
      const m = lot.meter;
      const tierColor = TIER_COLORS[m.risk_tier] || "#64748b";
      const grp = new THREE.Group();
      grp.userData = { consNo: m.cons_no };

      // Ground podium plinth
      const plinth = new THREE.Mesh(
        trackGeo(new THREE.BoxGeometry(lot.w + 0.5, 0.45, lot.d + 0.5)),
        roofParapetMat
      );
      plinth.position.set(lot.x, 0.28, lot.z);
      plinth.receiveShadow = true;
      grp.add(plinth);

      // Architectural PBR facade material + Thermal GIS risk material
      const texSet = dayFacades[lot.paletteIdx];
      const archMat = trackMat(
        new THREE.MeshStandardMaterial({
          map: texSet.map,
          roughnessMap: texSet.roughnessMap,
          emissiveMap: texSet.emissiveMap,
          emissive: new THREE.Color("#ffdca1"),
          emissiveIntensity: 0.0,
          roughness: 1.0,
          metalness: 0.06,
        })
      );
      const thermalMat = trackMat(
        new THREE.MeshStandardMaterial({
          color: tierColor,
          roughness: 0.52,
          metalness: 0.08,
        })
      );

      const bodyGeo = trackGeo(new THREE.BoxGeometry(lot.w, lot.h, lot.d));
      const bodyMesh = new THREE.Mesh(bodyGeo, archMat);
      bodyMesh.position.set(lot.x, 0.5 + lot.h / 2, lot.z);
      bodyMesh.castShadow = true;
      bodyMesh.receiveShadow = true;
      bodyMesh.userData = { consNo: m.cons_no };
      grp.add(bodyMesh);
      clickableMeshes.push(bodyMesh);
      buildingFacadeMats.set(m.cons_no, { archMat, thermalMat, mesh: bodyMesh });

      // Roof parapet cap & HVAC unit
      const cap = new THREE.Mesh(
        trackGeo(new THREE.BoxGeometry(lot.w + 0.25, 0.42, lot.d + 0.25)),
        roofParapetMat
      );
      cap.position.set(lot.x, 0.5 + lot.h + 0.21, lot.z);
      cap.castShadow = true;
      grp.add(cap);

      const hvac = new THREE.Mesh(trackGeo(new THREE.BoxGeometry(1.5, 0.85, 1.2)), hvacMat);
      hvac.position.set(lot.x + (idx % 2 === 0 ? -1.4 : 1.4), 0.5 + lot.h + 0.85, lot.z);
      hvac.castShadow = true;
      grp.add(hvac);

      // Stepped architectural penthouse / stair bulkhead on taller structures
      if (idx % 3 === 0 || lot.h > 13.0) {
        const pent = new THREE.Mesh(
          trackGeo(new THREE.BoxGeometry(lot.w * 0.52, 1.9, lot.d * 0.5)),
          roofParapetMat
        );
        pent.position.set(lot.x + (idx % 2 === 0 ? 1.1 : -1.1), 0.5 + lot.h + 1.35, lot.z);
        pent.castShadow = true;
        grp.add(pent);
      }

      // Street-facing wall-mounted meter cabinet
      const meterBox = new THREE.Mesh(trackGeo(new THREE.BoxGeometry(0.62, 0.82, 0.24)), cabinetMat);
      meterBox.position.set(lot.x, 1.85, lot.faceZ);
      grp.add(meterBox);

      // Subtle semantic base ring around podium (always informative, stronger on High/Selected)
      const ringGeo = trackGeo(new THREE.RingGeometry(Math.max(lot.w, lot.d) * 0.58, Math.max(lot.w, lot.d) * 0.65, 32));
      const ringMat = trackMat(
        new THREE.MeshBasicMaterial({
          color: tierColor,
          transparent: true,
          opacity: m.risk_tier === "High" ? 0.72 : m.risk_tier === "Watchlist" ? 0.4 : 0.16,
          side: THREE.DoubleSide,
        })
      );
      const ring = new THREE.Mesh(ringGeo, ringMat);
      ring.rotation.x = -Math.PI / 2;
      ring.position.set(lot.x, 0.14, lot.z);
      grp.add(ring);
      ringMeshes.set(m.cons_no, ring);

      // Service-drop cable from sidewalk utility pole to building meter mast
      const mastPt = new THREE.Vector3(lot.x, Math.min(lot.h + 0.3, 6.8), lot.faceZ);
      const polePt = polePositions[lot.poleIdx] || polePositions[0];
      const dropCurve = makeCatenaryCurve(polePt, mastPt, 0.38, 10);
      const dropMesh = new THREE.Mesh(
        trackGeo(new THREE.TubeGeometry(dropCurve, 10, 0.024, 5, false)),
        serviceDropMat
      );
      cablesGroup.add(dropMesh);

      // Animated energy pulse dot traveling along service drop
      const dotColor = m.risk_tier === "High" ? "#ef4444" : m.risk_tier === "Watchlist" ? "#f59e0b" : "#38bdf8";
      const dotMesh = new THREE.Mesh(
        trackGeo(new THREE.SphereGeometry(0.11, 8, 8)),
        trackMat(new THREE.MeshBasicMaterial({ color: dotColor }))
      );
      cablesGroup.add(dotMesh);
      flowDots.push({
        curve: dropCurve,
        mesh: dotMesh,
        speed: 0.18 + Math.min(0.45, m.lvl_mean / 45),
        phase: (idx * 0.19) % 1.0,
        consNo: m.cons_no,
        tier: m.risk_tier,
      });

      // Physical bypass shunt & red collar marker on High-risk meters
      if (m.risk_tier === "High") {
        const bypassGrp = new THREE.Group();
        const shuntCurve = makeCatenaryCurve(
          new THREE.Vector3(lot.x - 0.45, 2.35, lot.faceZ + (lot.z < 0 ? 0.15 : -0.15)),
          new THREE.Vector3(lot.x + 0.45, 1.35, lot.faceZ + (lot.z < 0 ? 0.15 : -0.15)),
          0.26,
          8
        );
        const shuntMesh = new THREE.Mesh(
          trackGeo(new THREE.TubeGeometry(shuntCurve, 8, 0.042, 6, false)),
          bypassWireMat
        );
        bypassGrp.add(shuntMesh);

        const beacon = new THREE.Mesh(
          trackGeo(new THREE.CylinderGeometry(0.28, 0.28, 0.14, 16)),
          bypassWireMat
        );
        beacon.position.set(lot.x, 0.5 + lot.h + 0.52, lot.z);
        bypassGrp.add(beacon);

        grp.add(bypassGrp);
        bypassGroups.push(bypassGrp);
      }

      scene.add(grp);
      buildingGroups.set(m.cons_no, grp);
    });

    scene.add(cablesGroup);

    // 5. Optimal Street-Level Field Crew Dispatch Route connecting High-risk buildings
    const routeGroup = new THREE.Group();
    const highLots = lots.filter((l) => l.meter.risk_tier === "High");
    if (highLots.length > 0) {
      const routePts: THREE.Vector3[] = [new THREE.Vector3(subX, 0.16, 0)];
      const remaining = [...highLots];
      let currX = subX;
      let currZ = 0;
      while (remaining.length > 0) {
        let bestIdx = 0;
        let bestD = Infinity;
        for (let i = 0; i < remaining.length; i++) {
          const dist = Math.hypot(remaining[i].x - currX, remaining[i].z - currZ);
          if (dist < bestD) {
            bestD = dist;
            bestIdx = i;
          }
        }
        const nxt = remaining.splice(bestIdx, 1)[0];
        // Follow central boulevard then turn into lot approach neatly
        if (Math.abs(currZ) > 0.5 && Math.abs(nxt.x - currX) > 1.0) {
          routePts.push(new THREE.Vector3(currX, 0.16, 0));
        }
        routePts.push(new THREE.Vector3(nxt.x, 0.16, 0));
        routePts.push(new THREE.Vector3(nxt.x, 0.16, nxt.faceZ + (nxt.z < 0 ? 1.8 : -1.8)));
        currX = nxt.x;
        currZ = nxt.z;
      }
      const routeCurve = new THREE.CatmullRomCurve3(routePts, false, "catmullrom", 0.08);
      const routeTube = new THREE.Mesh(
        trackGeo(new THREE.TubeGeometry(routeCurve, 120, 0.095, 6, false)),
        trackMat(
          new THREE.MeshStandardMaterial({
            color: "#1d4ed8",
            emissive: "#2563eb",
            emissiveIntensity: 0.45,
            roughness: 0.3,
          })
        )
      );
      routeGroup.add(routeTube);
    }
    scene.add(routeGroup);

    sceneRefs.current = {
      scene,
      camera,
      renderer,
      controls,
      sky,
      sunLight,
      hemiLight,
      buildingGroups,
      buildingFacadeMats,
      ringMeshes,
      bypassGroups,
      cablesGroup,
      routeGroup,
      streetLamps: { bulbMat: lampBulbs, lights: lampLights },
      flowDots,
      glideTarget: null,
      facadeSetsDayNight: { day: dayFacades, night: nightFacades },
    };

    // Raycast click (only when pointer did not drag) & hover pointer
    const raycaster = new THREE.Raycaster();
    const pointer = new THREE.Vector2();
    let downX = 0;
    let downY = 0;

    const handlePointerDown = (e: PointerEvent) => {
      downX = e.clientX;
      downY = e.clientY;
      // Interrupt camera preset glide if user starts orbiting manually
      if (sceneRefs.current) sceneRefs.current.glideTarget = null;
    };

    const getHitConsNo = (clientX: number, clientY: number): string | null => {
      const rect = renderer.domElement.getBoundingClientRect();
      pointer.x = ((clientX - rect.left) / rect.width) * 2 - 1;
      pointer.y = -((clientY - rect.top) / rect.height) * 2 + 1;
      raycaster.setFromCamera(pointer, camera);
      const visibleTargets = clickableMeshes.filter((m) => {
        const p = m.parent;
        return p ? p.visible : true;
      });
      const hits = raycaster.intersectObjects(visibleTargets, false);
      return hits.length > 0 ? String(hits[0].object.userData.consNo || "") : null;
    };

    const handlePointerUp = (e: PointerEvent) => {
      const moved = Math.hypot(e.clientX - downX, e.clientY - downY);
      if (moved > 6) return;
      const cid = getHitConsNo(e.clientX, e.clientY);
      if (cid) {
        const hitLot = lots.find((l) => l.meter.cons_no === cid);
        if (hitLot) focusBuilding(hitLot);
      }
    };

    const handlePointerMove = (e: PointerEvent) => {
      const cid = getHitConsNo(e.clientX, e.clientY);
      renderer.domElement.style.cursor = cid ? "pointer" : "grab";
    };

    renderer.domElement.addEventListener("pointerdown", handlePointerDown);
    renderer.domElement.addEventListener("pointerup", handlePointerUp);
    renderer.domElement.addEventListener("pointermove", handlePointerMove);

    const ro = new ResizeObserver(() => {
      if (!container) return;
      const nw = Math.max(320, container.clientWidth);
      const nh = Math.max(420, container.clientHeight);
      camera.aspect = nw / nh;
      camera.updateProjectionMatrix();
      renderer.setSize(nw, nh);
    });
    ro.observe(container);

    let rafId = 0;
    const clock = new THREE.Clock();
    const renderLoop = () => {
      rafId = window.requestAnimationFrame(renderLoop);
      if (document.hidden) return;
      const dt = Math.min(clock.getDelta(), 0.05);

      const refs = sceneRefs.current;
      if (refs) {
        if (refs.glideTarget) {
          camera.position.lerp(refs.glideTarget.cam, 0.1);
          controls.target.lerp(refs.glideTarget.target, 0.12);
          if (camera.position.distanceTo(refs.glideTarget.cam) < 0.15) {
            refs.glideTarget = null;
          }
        }
        if (refs.cablesGroup.visible) {
          for (const dot of refs.flowDots) {
            const bVis = refs.buildingGroups.get(dot.consNo)?.visible ?? true;
            if (!bVis || dot.speed <= 0) {
              dot.mesh.visible = false;
              continue;
            }
            dot.mesh.visible = true;
            const t = (dot.phase + clock.elapsedTime * dot.speed) % 1.0;
            dot.curve.getPointAt(t, dot.mesh.position);
          }
        }
      }
      controls.update();
      renderer.render(scene, camera);
    };
    renderLoop();

    return () => {
      window.cancelAnimationFrame(rafId);
      ro.disconnect();
      renderer.domElement.removeEventListener("pointerdown", handlePointerDown);
      renderer.domElement.removeEventListener("pointerup", handlePointerUp);
      renderer.domElement.removeEventListener("pointermove", handlePointerMove);
      controls.dispose();
      envTarget.dispose();
      roomEnv.dispose();
      pmrem.dispose();
      for (const g of disposableGeometries) g.dispose();
      for (const m of disposableMaterials) m.dispose();
      disposeTextures(disposableTextures);
      renderer.dispose();
      sceneRefs.current = null;
    };
  }, [lots, focusBuilding]);

  // Update physical lighting shift & sky without rebuilding WebGL scene
  useEffect(() => {
    const refs = sceneRefs.current;
    if (!refs) return;
    const cfg = LIGHTING_PRESETS[timeOfDay];

    const phi = THREE.MathUtils.degToRad(90 - cfg.elevationDeg);
    const theta = THREE.MathUtils.degToRad(cfg.azimuthDeg);
    const sunPos = new THREE.Vector3().setFromSphericalCoords(1, phi, theta);

    const uniforms = refs.sky.material.uniforms;
    uniforms["turbidity"].value = cfg.turbidity;
    uniforms["rayleigh"].value = cfg.rayleigh;
    uniforms["mieCoefficient"].value = cfg.mieCoefficient;
    uniforms["mieDirectionalG"].value = cfg.mieDirectionalG;
    uniforms["sunPosition"].value.copy(sunPos);

    refs.sunLight.position.copy(sunPos).multiplyScalar(110);
    refs.sunLight.color.set(cfg.sunColor);
    refs.sunLight.intensity = cfg.sunIntensity;
    refs.hemiLight.color.set(cfg.hemiSky);
    refs.hemiLight.groundColor.set(cfg.hemiGround);
    refs.hemiLight.intensity = cfg.hemiIntensity;
    refs.scene.fog = new THREE.FogExp2(cfg.fogColor, cfg.fogDensity);
    refs.renderer.toneMappingExposure = cfg.exposure;
    refs.scene.environmentIntensity = cfg.isNight ? 0.18 : 0.48;

    // Streetlamps & warm window lights toggle seamlessly in Night Shift
    refs.streetLamps.bulbMat.emissiveIntensity = cfg.isNight ? 2.4 : 0.0;
    for (const pt of refs.streetLamps.lights) {
      pt.intensity = cfg.isNight ? 18.0 : 0.0;
    }

    lots.forEach((lot) => {
      const matRec = refs.buildingFacadeMats.get(lot.meter.cons_no);
      if (!matRec) return;
      const set = cfg.isNight ? refs.facadeSetsDayNight.night[lot.paletteIdx] : refs.facadeSetsDayNight.day[lot.paletteIdx];
      matRec.archMat.map = set.map;
      matRec.archMat.roughnessMap = set.roughnessMap ?? null;
      matRec.archMat.emissiveMap = set.emissiveMap ?? null;
      matRec.archMat.emissiveIntensity = cfg.isNight ? 1.45 : 0.0;
      matRec.archMat.needsUpdate = true;
    });
  }, [timeOfDay, lots]);

  // Update visual mode, tier filtering, cable/route/animation visibility cleanly
  useEffect(() => {
    const refs = sceneRefs.current;
    if (!refs) return;

    refs.cablesGroup.visible = showCables;
    refs.routeGroup.visible = showDispatchRoute;
    for (const bg of refs.bypassGroups) {
      bg.visible = showBypassMarkers;
    }
    for (const d of refs.flowDots) {
      d.mesh.visible = animateFlow && (tierFilter[d.tier] ?? true);
      if (!animateFlow) d.speed = 0.0;
      else d.speed = 0.22;
    }

    for (const lot of lots) {
      const cid = lot.meter.cons_no;
      const grp = refs.buildingGroups.get(cid);
      const matRec = refs.buildingFacadeMats.get(cid);
      const ring = refs.ringMeshes.get(cid);
      const visible = tierFilter[lot.meter.risk_tier] ?? true;
      if (grp) grp.visible = visible;
      if (matRec) {
        matRec.mesh.material = visualMode === "thermal" ? matRec.thermalMat : matRec.archMat;
      }
      if (ring) {
        const ringMat = ring.material as THREE.MeshBasicMaterial;
        ringMat.opacity = cid === selectedId ? 0.95 : lot.meter.risk_tier === "High" ? 0.72 : lot.meter.risk_tier === "Watchlist" ? 0.42 : 0.16;
      }
    }
  }, [visualMode, tierFilter, showCables, showBypassMarkers, showDispatchRoute, animateFlow, selectedId, lots]);

  const saveDrawerCase = async (nextStatus?: CaseStatus) => {
    if (!selectedLot) return;
    const statusToSave = nextStatus ?? drawerStatus;
    setDrawerStatus(statusToSave);
    setSavingCase(true);
    setSavedToast(null);
    try {
      const saved = await api.upsertCase(selectedLot.meter.cons_no, statusToSave, drawerNotes);
      onCaseUpdated(saved.cons_no, saved.status, saved.notes);
      setSavedToast(`Saved (${saved.status.replace("_", " ")})`);
      toast.success(`Saved ${selectedLot.meter.cons_no.slice(0, 10)}... as ${saved.status.replace("_", " ")}`);
    } catch (err) {
      const msg = err instanceof Error ? err.message : String(err);
      toast.error(`Failed to update case: ${msg}`);
    } finally {
      setSavingCase(false);
    }
  };

  if (webglError) {
    return (
      <div className="panel p-6 space-y-2">
        <h2 className="text-base font-semibold">WebGL2 hardware acceleration unavailable</h2>
        <p className="text-sm" style={{ color: "var(--text-secondary)" }}>
          {webglError} The 2D inspection queue and meter forensics remain fully active at{" "}
          <Link href="/queue" className="underline" style={{ color: "var(--accent)" }}>
            /queue
          </Link>
          .
        </p>
      </div>
    );
  }

  const highCount = lots.filter((l) => l.meter.risk_tier === "High").length;
  const watchCount = lots.filter((l) => l.meter.risk_tier === "Watchlist").length;

  return (
    <div className="space-y-4">
      {/* Grouped Control Ribbon */}
      <div className="panel p-3.5 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-1.5" role="group" aria-label="Time of day lighting">
          {(
            [
              ["morning", Sunrise, "Morning"],
              ["midday", Sun, "Midday"],
              ["golden", Sunset, "Golden Hour"],
              ["night", Moon, "Night Shift"],
            ] as const
          ).map(([key, Icon, label]) => (
            <button
              key={key}
              type="button"
              onClick={() => setTimeOfDay(key)}
              aria-pressed={timeOfDay === key}
              className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-semibold border cursor-pointer"
              style={{
                backgroundColor: timeOfDay === key ? "var(--accent)" : "var(--bg-canvas)",
                borderColor: timeOfDay === key ? "var(--accent)" : "var(--border-strong)",
                color: timeOfDay === key ? "#ffffff" : "var(--text-secondary)",
              }}
            >
              <Icon className="w-3.5 h-3.5" aria-hidden="true" />
              {label}
            </button>
          ))}
        </div>

        <div className="hidden xl:block w-px h-5" style={{ backgroundColor: "var(--border-subtle)" }} aria-hidden="true" />

        <div className="flex flex-wrap items-center gap-1.5" role="group" aria-label="Rendering mode and grid overlays">
          <button
            type="button"
            onClick={() => setVisualMode(visualMode === "architectural" ? "thermal" : "architectural")}
            aria-pressed={visualMode === "thermal"}
            className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-semibold border cursor-pointer"
            style={{
              backgroundColor: visualMode === "thermal" ? "var(--accent-soft)" : "var(--bg-canvas)",
              borderColor: visualMode === "thermal" ? "var(--accent)" : "var(--border-strong)",
              color: visualMode === "thermal" ? "var(--accent)" : "var(--text-secondary)",
            }}
          >
            <Layers className="w-3.5 h-3.5" aria-hidden="true" />
            {visualMode === "architectural" ? "Architectural PBR" : "Thermal Risk GIS"}
          </button>

          <button
            type="button"
            onClick={() => setShowDispatchRoute((v) => !v)}
            aria-pressed={showDispatchRoute}
            className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-semibold border cursor-pointer"
            style={{
              backgroundColor: showDispatchRoute ? "var(--accent-soft)" : "var(--bg-canvas)",
              borderColor: showDispatchRoute ? "var(--accent)" : "var(--border-strong)",
              color: showDispatchRoute ? "var(--accent)" : "var(--text-secondary)",
            }}
          >
            <Route className="w-3.5 h-3.5" aria-hidden="true" /> Dispatch route
          </button>

          <div className="hidden sm:block w-px h-5 mx-0.5" style={{ backgroundColor: "var(--border-subtle)" }} aria-hidden="true" />

          <button
            type="button"
            onClick={() => setShowCables((v) => !v)}
            aria-pressed={showCables}
            className="px-2.5 py-1.5 rounded-lg text-xs font-medium border cursor-pointer"
            style={{
              backgroundColor: showCables ? "var(--bg-subtle)" : "var(--bg-canvas)",
              borderColor: showCables ? "var(--border-strong)" : "var(--border-subtle)",
              color: "var(--text-secondary)",
            }}
          >
            Feeder lines: {showCables ? "On" : "Off"}
          </button>

          <button
            type="button"
            onClick={() => setShowBypassMarkers((v) => !v)}
            aria-pressed={showBypassMarkers}
            className="px-2.5 py-1.5 rounded-lg text-xs font-medium border cursor-pointer"
            style={{
              backgroundColor: showBypassMarkers ? "var(--bg-subtle)" : "var(--bg-canvas)",
              borderColor: showBypassMarkers ? "var(--border-strong)" : "var(--border-subtle)",
              color: "var(--text-secondary)",
            }}
          >
            Bypass markers: {showBypassMarkers ? "On" : "Off"}
          </button>

          <button
            type="button"
            onClick={() => setAnimateFlow((v) => !v)}
            aria-pressed={animateFlow}
            className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs font-medium cursor-pointer btn-secondary"
            title="Toggle telemetry energy pulse animation"
          >
            {animateFlow ? <Pause className="w-3.5 h-3.5" aria-hidden="true" /> : <Play className="w-3.5 h-3.5" aria-hidden="true" />}
            {animateFlow ? "Live pulse" : "Paused"}
          </button>
        </div>
      </div>

      {/* Interactive 3D Viewport + Floating HUDs */}
      <div
        ref={viewportRef}
        className={`relative w-full ${isFullscreen ? "h-screen" : "h-[640px]"} rounded-xl overflow-hidden border`}
        style={{ borderColor: "var(--border-subtle)" }}
      >
        <div ref={containerRef} className="w-full h-full" aria-label="Interactive 3D Smart Grid Digital Twin" />

        {/* Top-Left Camera Presets, High-Risk Quick Stepper, Building Jump & Tier Filter */}
        <div className="hud-glass absolute top-3 left-3 p-3 space-y-2.5 max-w-[330px]">
          <div className="flex items-center justify-between gap-2 text-xs">
            <span className="font-semibold flex items-center gap-1.5">
              <Camera className="w-3.5 h-3.5" style={{ color: "var(--accent)" }} aria-hidden="true" />
              48-Building Feeder Sector
            </span>
            <span className="font-mono-code text-[11px]" style={{ color: "var(--text-secondary)" }}>
              {highCount}H · {watchCount}W
            </span>
          </div>

          <div className="grid grid-cols-2 gap-1.5">
            {(Object.keys(CAMERA_PRESETS) as CameraPresetKey[]).map((key) => {
              const isPresetActive = activePreset === key;
              return (
                <button
                  key={key}
                  type="button"
                  onClick={() => {
                    setActivePreset(key);
                    glideTo(CAMERA_PRESETS[key].pos, CAMERA_PRESETS[key].target);
                  }}
                  aria-pressed={isPresetActive}
                  className="px-2 py-1 rounded text-[11px] font-medium border text-left truncate cursor-pointer"
                  style={{
                    backgroundColor: isPresetActive ? "var(--accent-soft)" : "var(--bg-surface)",
                    borderColor: isPresetActive ? "var(--accent)" : "var(--border-strong)",
                    color: isPresetActive ? "var(--accent)" : "var(--text-primary)",
                  }}
                >
                  {CAMERA_PRESETS[key].label}
                </button>
              );
            })}
          </div>

          {/* High-Risk Stepper + Meter Jump */}
          <div className="space-y-1.5 pt-1 border-t" style={{ borderColor: "var(--border-subtle)" }}>
            <div className="flex items-center justify-between gap-1.5">
              <button
                type="button"
                disabled={highLots.length === 0}
                onClick={() => stepHighRisk(-1)}
                className="inline-flex items-center gap-0.5 px-2 py-1 rounded text-[11px] font-semibold cursor-pointer btn-secondary"
                title="Previous High-Risk Suspect ([)"
              >
                <ChevronLeft className="w-3 h-3" /> Prev High
              </button>
              <span className="font-mono-code text-[11px]" style={{ color: "var(--signal-high)" }}>
                {highLots.length > 0
                  ? `High ${activeHighIndex >= 0 ? activeHighIndex + 1 : 0}/${highLots.length}`
                  : "0 High"}
              </span>
              <button
                type="button"
                disabled={highLots.length === 0}
                onClick={() => stepHighRisk(1)}
                className="inline-flex items-center gap-0.5 px-2 py-1 rounded text-[11px] font-semibold cursor-pointer btn-secondary"
                title="Next High-Risk Suspect (])"
              >
                Next High <ChevronRight className="w-3 h-3" />
              </button>
            </div>

            <select
              aria-label="Jump to plotted meter lot"
              value={selectedId || ""}
              onChange={(e) => {
                const lot = lots.find((l) => l.meter.cons_no === e.target.value);
                if (lot) focusBuilding(lot);
              }}
              className="w-full px-2 py-1 rounded border text-[11px] font-mono-code"
              style={{
                backgroundColor: "var(--bg-surface)",
                borderColor: "var(--border-strong)",
                color: "var(--text-primary)",
              }}
            >
              <option value="">Jump to any of {sortedLots.length} lots...</option>
              {sortedLots.map((l) => (
                <option key={l.meter.cons_no} value={l.meter.cons_no}>
                  #{l.meter.rank} · {l.meter.cons_no.slice(0, 12)}.. ({(l.meter.probability * 100).toFixed(0)}% {l.meter.risk_tier})
                </option>
              ))}
            </select>
          </div>

          <div className="flex flex-wrap items-center gap-1.5 pt-1 border-t" style={{ borderColor: "var(--border-subtle)" }}>
            {(["High", "Watchlist", "Low"] as const).map((tier) => {
              const active = tierFilter[tier];
              return (
                <button
                  key={tier}
                  type="button"
                  onClick={() => setTierFilter((prev) => ({ ...prev, [tier]: !prev[tier] }))}
                  aria-pressed={active}
                  className="px-2 py-0.5 rounded-full text-[11px] font-semibold border cursor-pointer"
                  style={{
                    backgroundColor: active ? "var(--accent-soft)" : "transparent",
                    borderColor: active ? "var(--accent)" : "var(--border-strong)",
                    color: active ? "var(--accent)" : "var(--text-secondary)",
                  }}
                >
                  {tier}
                </button>
              );
            })}
          </div>
        </div>

        {/* Fullscreen Button (Top-Right when drawer closed, or shifted left of drawer) */}
        <button
          type="button"
          onClick={toggleFullscreen}
          className={`hud-glass absolute top-3 ${selectedLot ? "right-[360px]" : "right-3 md:right-[276px]"} p-2 cursor-pointer transition-all`}
          style={{ color: "var(--text-primary)" }}
          aria-label={isFullscreen ? "Exit fullscreen" : "Enter fullscreen"}
          title={isFullscreen ? "Exit fullscreen" : "Fullscreen 3D view"}
        >
          {isFullscreen ? <Minimize2 className="w-4 h-4" /> : <Maximize2 className="w-4 h-4" />}
        </button>

        {/* Bottom-Left Compact Color Legend & Navigation Hint */}
        <div
          className="hud-glass absolute bottom-3 left-3 px-3 py-2 text-[11px] space-y-1 max-w-[calc(100%-24px)]"
          style={{ color: "var(--text-secondary)" }}
        >
          <div className="flex flex-wrap items-center gap-3">
            <span className="inline-flex items-center gap-1.5">
              <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: TIER_COLORS.High }} /> High
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: TIER_COLORS.Watchlist }} /> Watchlist
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: TIER_COLORS.Low }} /> Low
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="w-3 h-1 rounded-full" style={{ backgroundColor: "#2563eb" }} /> Dispatch Route
            </span>
          </div>
          <div>
            Drag to orbit · Scroll to zoom · Keys <kbd className="font-mono-code">[ ]</kbd> step High risk ·{" "}
            <strong style={{ color: "var(--text-primary)" }}>Click any building</strong> to inspect
          </div>
        </div>

        {/* Right Floating Telemetry & SQLite Case Drawer */}
        {selectedLot ? (
          <div className="hud-glass absolute top-3 right-3 bottom-3 w-[340px] max-w-[calc(100%-24px)] p-4 flex flex-col justify-between overflow-y-auto">
            <div className="space-y-3.5">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <div className="text-[11px] font-semibold uppercase tracking-wider" style={{ color: "var(--text-muted)" }}>
                    Queue Rank #{selectedLot.meter.rank}
                  </div>
                  <div className="font-mono-code text-xs font-bold break-all mt-0.5">{selectedLot.meter.cons_no}</div>
                </div>
                <button
                  onClick={() => setSelectedId(null)}
                  className="p-1 rounded border cursor-pointer"
                  style={{ borderColor: "var(--border-strong)" }}
                  aria-label="Close telemetry drawer"
                >
                  <X className="w-3.5 h-3.5" />
                </button>
              </div>

              <div className="flex items-center justify-between panel-subtle p-3">
                <div>
                  <div className="text-[11px]" style={{ color: "var(--text-secondary)" }}>
                    Calibrated theft risk
                  </div>
                  <div className="text-2xl font-bold font-display tabular-nums">
                    {(selectedLot.meter.probability * 100).toFixed(1)}%
                  </div>
                </div>
                <RiskBadge tier={selectedLot.meter.risk_tier} />
              </div>

              <div className="grid grid-cols-2 gap-2 text-xs">
                <div className="panel-subtle p-2.5">
                  <div style={{ color: "var(--text-secondary)" }}>Mean daily kWh</div>
                  <div className="font-bold font-mono-code mt-0.5">{selectedLot.meter.lvl_mean.toFixed(2)}</div>
                </div>
                <div className="panel-subtle p-2.5">
                  <div style={{ color: "var(--text-secondary)" }}>Daily volatility</div>
                  <div className="font-bold font-mono-code mt-0.5">{selectedLot.meter.lvl_std.toFixed(2)}</div>
                </div>
                <div className="panel-subtle p-2.5">
                  <div style={{ color: "var(--text-secondary)" }}>Longest low run</div>
                  <div className="font-bold font-mono-code mt-0.5">{selectedLot.meter.drop_longest_low_run}d</div>
                </div>
                <div className="panel-subtle p-2.5">
                  <div style={{ color: "var(--text-secondary)" }}>Recovery ratio</div>
                  <div className="font-bold font-mono-code mt-0.5">{selectedLot.meter.drop_recovery_index.toFixed(2)}</div>
                </div>
              </div>

              {/* Inline SQLite Audit Workflow */}
              <div className="pt-2 border-t space-y-2" style={{ borderColor: "var(--border-subtle)" }}>
                <div className="flex items-center justify-between text-xs">
                  <span className="font-semibold">Field audit status</span>
                  {savedToast ? (
                    <span className="inline-flex items-center gap-1 text-[11px] font-medium" style={{ color: "var(--signal-low)" }}>
                      <CheckCircle2 className="w-3 h-3" /> {savedToast}
                    </span>
                  ) : null}
                </div>
                <div className="grid grid-cols-2 gap-1.5">
                  {(
                    [
                      ["queued", "Queued"],
                      ["dispatched", "Dispatched"],
                      ["confirmed_theft", "Confirmed Theft"],
                      ["false_alarm", "False Alarm"],
                    ] as const
                  ).map(([val, lbl]) => (
                    <button
                      key={val}
                      onClick={() => saveDrawerCase(val)}
                      disabled={savingCase}
                      className="px-2 py-1.5 rounded text-[11px] font-semibold border cursor-pointer disabled:opacity-50"
                      style={{
                        backgroundColor: drawerStatus === val ? "var(--accent)" : "var(--bg-surface)",
                        borderColor: drawerStatus === val ? "var(--accent)" : "var(--border-strong)",
                        color: drawerStatus === val ? "#ffffff" : "var(--text-secondary)",
                      }}
                    >
                      {lbl}
                    </button>
                  ))}
                </div>
                <div className="flex gap-1.5">
                  <input
                    type="text"
                    value={drawerNotes}
                    onChange={(e) => setDrawerNotes(e.target.value)}
                    placeholder="Field inspector note..."
                    className="flex-1 px-2.5 py-1.5 text-xs rounded border"
                    style={{
                      backgroundColor: "var(--bg-surface)",
                      borderColor: "var(--border-strong)",
                      color: "var(--text-primary)",
                    }}
                  />
                  <button
                    onClick={() => saveDrawerCase()}
                    disabled={savingCase}
                    className="px-3 py-1.5 rounded text-xs font-semibold text-white cursor-pointer"
                    style={{ backgroundColor: "var(--accent)" }}
                  >
                    Save
                  </button>
                </div>
              </div>
            </div>

            <div className="pt-3 border-t flex flex-col gap-2" style={{ borderColor: "var(--border-subtle)" }}>
              <Link
                href={`/inspector?id=${encodeURIComponent(selectedLot.meter.cons_no)}`}
                className="w-full inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-lg text-xs font-semibold text-white"
                style={{ backgroundColor: "var(--accent)" }}
              >
                <Search className="w-3.5 h-3.5" /> Open Full Forensics &amp; 3D Meter
              </Link>
              <a
                href={api.ticketUrl(selectedLot.meter.cons_no, 5.35)}
                className="w-full inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-lg text-xs font-semibold border"
                style={{ borderColor: "var(--border-strong)" }}
              >
                <FileDown className="w-3.5 h-3.5" /> Download A4 PDF Ticket
              </a>
            </div>
          </div>
        ) : (
          <div className="hud-glass hidden md:block absolute top-3 right-3 px-3.5 py-2.5 text-xs max-w-[260px]">
            <div className="font-semibold flex items-center gap-1.5 mb-0.5">
              <Eye className="w-3.5 h-3.5" style={{ color: "var(--accent)" }} /> Physical Grid Telemetry
            </div>
            <div style={{ color: "var(--text-secondary)" }}>
              Building height reflects daily kWh baseline; red bypass jumpers mark suspected meter tapping along overhead drops.
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
