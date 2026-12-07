import * as THREE from "three";

export interface PbrTextureSet {
  map: THREE.CanvasTexture;
  bumpMap?: THREE.CanvasTexture;
  roughnessMap?: THREE.CanvasTexture;
  emissiveMap?: THREE.CanvasTexture;
  textures: THREE.Texture[];
}

function makeCanvas(w: number, h: number): [HTMLCanvasElement, CanvasRenderingContext2D] {
  const canvas = document.createElement("canvas");
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext("2d");
  if (!ctx) throw new Error("2D canvas context unavailable");
  return [canvas, ctx];
}

function configureTexture(
  canvas: HTMLCanvasElement,
  {
    color = true,
    repeatX = 1,
    repeatY = 1,
    anisotropy = 8,
  }: { color?: boolean; repeatX?: number; repeatY?: number; anisotropy?: number } = {}
): THREE.CanvasTexture {
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = color ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(repeatX, repeatY);
  tex.anisotropy = anisotropy;
  tex.needsUpdate = true;
  return tex;
}

/** Deterministic PRNG so architectural facades & asphalt never flicker across renders. */
function mulberry32(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function createAsphaltTextures(repeatX = 1, repeatY = 8, anisotropy = 8): PbrTextureSet {
  const size = 512;
  const [diffCanvas, dCtx] = makeCanvas(size, size);
  const [bumpCanvas, bCtx] = makeCanvas(size, size);
  const rand = mulberry32(1042);

  dCtx.fillStyle = "#2b3038";
  dCtx.fillRect(0, 0, size, size);
  bCtx.fillStyle = "#808080";
  bCtx.fillRect(0, 0, size, size);

  // Fine mineral aggregate stone grain
  for (let i = 0; i < 18000; i++) {
    const x = rand() * size;
    const y = rand() * size;
    const v = 34 + Math.floor(rand() * 34);
    const sz = rand() < 0.8 ? 1.5 : 2.5;
    dCtx.fillStyle = `rgb(${v}, ${v + 3}, ${v + 7})`;
    dCtx.fillRect(x, y, sz, sz);

    const bv = 100 + Math.floor(rand() * 70);
    bCtx.fillStyle = `rgb(${bv},${bv},${bv})`;
    bCtx.fillRect(x, y, sz, sz);
  }

  // Subtle tire wear polish strips
  const gradL = dCtx.createLinearGradient(size * 0.2, 0, size * 0.42, 0);
  gradL.addColorStop(0, "rgba(18,22,28,0)");
  gradL.addColorStop(0.5, "rgba(18,22,28,0.22)");
  gradL.addColorStop(1, "rgba(18,22,28,0)");
  dCtx.fillStyle = gradL;
  dCtx.fillRect(0, 0, size, size);

  const gradR = dCtx.createLinearGradient(size * 0.58, 0, size * 0.8, 0);
  gradR.addColorStop(0, "rgba(18,22,28,0)");
  gradR.addColorStop(0.5, "rgba(18,22,28,0.22)");
  gradR.addColorStop(1, "rgba(18,22,28,0)");
  dCtx.fillStyle = gradR;
  dCtx.fillRect(0, 0, size, size);

  // Subtle weathered road markings
  dCtx.fillStyle = "rgba(226, 232, 240, 0.72)";
  dCtx.fillRect(10, 0, 7, size);
  dCtx.fillRect(size - 17, 0, 7, size);
  for (let y = 24; y < size; y += 128) {
    dCtx.fillRect(size / 2 - 5, y, 10, 68);
  }

  const map = configureTexture(diffCanvas, { color: true, repeatX, repeatY, anisotropy });
  const bumpMap = configureTexture(bumpCanvas, { color: false, repeatX, repeatY, anisotropy });
  return { map, bumpMap, textures: [map, bumpMap] };
}

export function createConcreteTextures(repeatX = 12, repeatY = 12, anisotropy = 8): PbrTextureSet {
  const size = 512;
  const [diffCanvas, dCtx] = makeCanvas(size, size);
  const [bumpCanvas, bCtx] = makeCanvas(size, size);
  const rand = mulberry32(2042);

  dCtx.fillStyle = "#cfd4dc";
  dCtx.fillRect(0, 0, size, size);
  bCtx.fillStyle = "#888888";
  bCtx.fillRect(0, 0, size, size);

  for (let i = 0; i < 12000; i++) {
    const x = rand() * size;
    const y = rand() * size;
    const tone = 192 + Math.floor(rand() * 28);
    dCtx.fillStyle = `rgb(${tone},${tone + 2},${tone + 5})`;
    dCtx.fillRect(x, y, 2, 2);

    const bTone = 115 + Math.floor(rand() * 35);
    bCtx.fillStyle = `rgb(${bTone},${bTone},${bTone})`;
    bCtx.fillRect(x, y, 2, 2);
  }

  // Expansion joint grid lines
  dCtx.strokeStyle = "rgba(100, 116, 139, 0.35)";
  dCtx.lineWidth = 3;
  bCtx.strokeStyle = "#484848";
  bCtx.lineWidth = 4;
  for (let p = 0; p <= size; p += 128) {
    dCtx.beginPath();
    dCtx.moveTo(p, 0);
    dCtx.lineTo(p, size);
    dCtx.stroke();
    dCtx.beginPath();
    dCtx.moveTo(0, p);
    dCtx.lineTo(size, p);
    dCtx.stroke();

    bCtx.beginPath();
    bCtx.moveTo(p, 0);
    bCtx.lineTo(p, size);
    bCtx.stroke();
    bCtx.beginPath();
    bCtx.moveTo(0, p);
    bCtx.lineTo(size, p);
    bCtx.stroke();
  }

  const map = configureTexture(diffCanvas, { color: true, repeatX, repeatY, anisotropy });
  const bumpMap = configureTexture(bumpCanvas, { color: false, repeatX, repeatY, anisotropy });
  return { map, bumpMap, textures: [map, bumpMap] };
}

const STUCCO_PALETTES = [
  { wall: "#e5ded2", trim: "#c7bdb0", windowBase: "#1e293b", windowTint: "#334155" },
  { wall: "#d9cfc0", trim: "#b7ab98", windowBase: "#1c2636", windowTint: "#2e3d52" },
  { wall: "#d1d6de", trim: "#aeb6c2", windowBase: "#1b2434", windowTint: "#34465f" },
];

export function createFacadeTextures(paletteIdx: 0 | 1 | 2, isNight: boolean, anisotropy = 8): PbrTextureSet {
  const size = 512;
  const [diffCanvas, dCtx] = makeCanvas(size, size);
  const [roughCanvas, rCtx] = makeCanvas(size, size);
  const [emisCanvas, eCtx] = makeCanvas(size, size);
  const palette = STUCCO_PALETTES[paletteIdx];
  const rand = mulberry32(3000 + paletteIdx * 101);

  // Stucco plaster wall (high roughness ~0.90)
  dCtx.fillStyle = palette.wall;
  dCtx.fillRect(0, 0, size, size);
  rCtx.fillStyle = "rgb(230,230,230)";
  rCtx.fillRect(0, 0, size, size);
  eCtx.fillStyle = "#000000";
  eCtx.fillRect(0, 0, size, size);

  for (let i = 0; i < 6500; i++) {
    const x = rand() * size;
    const y = rand() * size;
    dCtx.fillStyle = rand() < 0.5 ? "rgba(0,0,0,0.025)" : "rgba(255,255,255,0.03)";
    dCtx.fillRect(x, y, 2, 2);
  }

  const rows = 4;
  const cols = 4;
  const cellW = size / cols;
  const cellH = size / rows;

  for (let r = 0; r < rows; r++) {
    // Architectural floor belt band
    dCtx.fillStyle = palette.trim;
    dCtx.fillRect(0, r * cellH, size, 8);

    for (let c = 0; c < cols; c++) {
      const wx = c * cellW + 24;
      const wy = r * cellH + 22;
      const ww = cellW - 48;
      const wh = cellH - 42;

      // Shadowed window reveal frame
      dCtx.fillStyle = palette.trim;
      dCtx.fillRect(wx - 4, wy - 4, ww + 8, wh + 10);

      // Glass pane (glossy roughness ~0.14)
      const wGrad = dCtx.createLinearGradient(wx, wy, wx, wy + wh);
      wGrad.addColorStop(0, palette.windowTint);
      wGrad.addColorStop(1, palette.windowBase);
      dCtx.fillStyle = wGrad;
      dCtx.fillRect(wx, wy, ww, wh);

      rCtx.fillStyle = "rgb(36,36,36)";
      rCtx.fillRect(wx, wy, ww, wh);

      // Mullion divider bar
      dCtx.fillStyle = "#64748b";
      dCtx.fillRect(wx + ww / 2 - 1.5, wy, 3, wh);
      rCtx.fillStyle = "rgb(140,140,140)";
      rCtx.fillRect(wx + ww / 2 - 1.5, wy, 3, wh);

      // Warm lit apartment windows during night shift
      if (isNight && rand() < 0.42) {
        const warm = rand() < 0.5 ? "#f6c97a" : "#fde3a7";
        eCtx.fillStyle = warm;
        eCtx.fillRect(wx + 2, wy + 2, ww / 2 - 3, wh - 4);
        eCtx.fillRect(wx + ww / 2 + 2, wy + 2, ww / 2 - 3, wh - 4);
      }
    }
  }

  const map = configureTexture(diffCanvas, { color: true, repeatX: 1, repeatY: 1, anisotropy });
  const roughnessMap = configureTexture(roughCanvas, { color: false, repeatX: 1, repeatY: 1, anisotropy });
  const emissiveMap = configureTexture(emisCanvas, { color: true, repeatX: 1, repeatY: 1, anisotropy });
  return {
    map,
    roughnessMap,
    emissiveMap,
    textures: [map, roughnessMap, emissiveMap],
  };
}

export function createMeterLcdTexture(params: {
  consNo: string;
  meanKwh: number | null;
  probPct: number | null;
  riskTier: string;
  tamperDate: string | null;
}): THREE.CanvasTexture {
  const w = 640;
  const h = 360;
  const [canvas, ctx] = makeCanvas(w, h);

  // Transflective industrial backlit LCD slate-green background
  const bg = ctx.createLinearGradient(0, 0, 0, h);
  bg.addColorStop(0, "#cddbc2");
  bg.addColorStop(1, "#b4c6a8");
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, w, h);

  // Subtle LCD grid dot texture
  ctx.strokeStyle = "rgba(15, 23, 42, 0.14)";
  ctx.lineWidth = 4;
  ctx.strokeRect(12, 12, w - 24, h - 24);

  // Header strip
  ctx.fillStyle = "#142218";
  ctx.font = "600 22px monospace";
  ctx.fillText("IEC-62053 DIGITAL METER", 30, 52);

  ctx.textAlign = "right";
  ctx.font = "700 22px monospace";
  ctx.fillText(params.riskTier.toUpperCase(), w - 30, 52);
  ctx.textAlign = "left";

  ctx.fillStyle = "rgba(20, 34, 24, 0.25)";
  ctx.fillRect(28, 68, w - 56, 2);

  // Big kWh readout
  const kwhStr = params.meanKwh !== null ? params.meanKwh.toFixed(2) : "0.00";
  ctx.fillStyle = "#0e1a12";
  ctx.font = "700 84px monospace";
  ctx.fillText(kwhStr, 30, 165);

  ctx.font = "600 28px monospace";
  ctx.fillText("kWh/d", 345, 165);

  // Risk & meter ID row
  ctx.font = "600 26px monospace";
  const pText = params.probPct !== null ? `P(THEFT): ${params.probPct.toFixed(1)}%` : "P(THEFT): N/A";
  ctx.fillText(pText, 30, 224);

  ctx.font = "500 21px monospace";
  ctx.fillStyle = "#24382a";
  ctx.fillText(`ID: ${params.consNo.slice(0, 20)}`, 30, 266);

  const onsetText = params.tamperDate ? `TAMPER ONSET: ${params.tamperDate}` : "SEAL CIRCUIT: CONTINUITY OK";
  ctx.fillStyle = params.tamperDate || params.riskTier === "High" ? "#8b1d1d" : "#1d3d29";
  ctx.font = "700 21px monospace";
  ctx.fillText(onsetText, 30, 314);

  // Bar gauge at bottom right
  const barX = 430;
  const barY = 200;
  const barW = 176;
  const barH = 22;
  ctx.strokeStyle = "#142218";
  ctx.lineWidth = 3;
  ctx.strokeRect(barX, barY, barW, barH);
  const fillFrac = params.probPct !== null ? Math.min(1, Math.max(0.03, params.probPct / 100)) : 0.05;
  ctx.fillStyle = params.riskTier === "High" ? "#991b1b" : params.riskTier === "Watchlist" ? "#92400e" : "#14532d";
  ctx.fillRect(barX + 4, barY + 4, (barW - 8) * fillFrac, barH - 8);

  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  tex.needsUpdate = true;
  return tex;
}

export function disposeTextures(textures: THREE.Texture[]): void {
  for (const t of textures) {
    t.dispose();
  }
}
