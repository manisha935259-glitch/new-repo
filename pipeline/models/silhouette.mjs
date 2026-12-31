#!/usr/bin/env node
// NASA GLB ko decode karke point cloud nikaalta hai (Draco bhi) — framing aur lint
// ke liye asli silhouette chahiye, AABB se kaam nahi chalta (solar arrays patli plates hain).
//
//   node pipeline/models/silhouette.mjs public/models/hubble/model.glb --json
//
// Output: normalized points (model centre 0, longest side 1) — manifest.json mein
// `points` ke roop mein save hote hain, scene_geom.py unse subject bbox naapta hai.
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';

const glbPath = process.argv[2];
const asJson = process.argv.includes('--json');
const manifestIdx = process.argv.indexOf('--manifest');
const manifestPath = manifestIdx > 0 ? process.argv[manifestIdx + 1] : null;
if (!glbPath) {
  console.error('usage: silhouette.mjs <model.glb> [--json]');
  process.exit(2);
}

const buf = fs.readFileSync(glbPath);
if (buf.readUInt32LE(0) !== 0x46546c67) throw new Error('GLB magic nahi mila');
let off = 12;
let json = null;
let bin = null;
while (off < buf.length) {
  const len = buf.readUInt32LE(off);
  const type = buf.readUInt32LE(off + 4);
  const body = buf.subarray(off + 8, off + 8 + len);
  if (type === 0x4e4f534a) json = JSON.parse(body.toString('utf8'));
  if (type === 0x004e4942) bin = body;
  off += 8 + len + ((4 - (len % 4)) % 4);
}
if (!json || !bin) throw new Error('glb chunks adhoore');

// Draco decoder (npm draco3d, dev-only tool)
const draco3d = await import('draco3d');
const decoderModule = await draco3d.createDecoderModule({});

const mat4 = {
  identity: () => [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1],
  mul(a, b) {
    const o = new Array(16).fill(0);
    for (let i = 0; i < 4; i++)
      for (let j = 0; j < 4; j++)
        for (let k = 0; k < 4; k++) o[i * 4 + j] += a[i * 4 + k] * b[k * 4 + j];
    return o;
  },
  fromTRS(t, q, s) {
    const [x, y, z, w] = q || [0, 0, 0, 1];
    const [sx, sy, sz] = s || [1, 1, 1];
    const [tx, ty, tz] = t || [0, 0, 0];
    return [
      (1 - 2 * (y * y + z * z)) * sx, 2 * (x * y + z * w) * sx, 2 * (x * z - y * w) * sx, 0,
      2 * (x * y - z * w) * sy, (1 - 2 * (x * x + z * z)) * sy, 2 * (y * z + x * w) * sy, 0,
      2 * (x * z + y * w) * sz, 2 * (y * z - x * w) * sz, (1 - 2 * (x * x + y * y)) * sz, 0,
      tx, ty, tz, 1,
    ];
  },
};

const apply = (m, p) => [
  m[0] * p[0] + m[4] * p[1] + m[8] * p[2] + m[12],
  m[1] * p[0] + m[5] * p[1] + m[9] * p[2] + m[13],
  m[2] * p[0] + m[6] * p[1] + m[10] * p[2] + m[14],
];

const points = [];
const decodePrim = (prim) => {
  const ext = prim.extensions?.KHR_draco_mesh_compression;
  if (!ext) return null;
  const view = json.bufferViews[ext.bufferView];
  const data = new Uint8Array(bin.buffer, bin.byteOffset + (view.byteOffset || 0), view.byteLength);
  const dbuf = new decoderModule.DecoderBuffer();
  dbuf.Init(data, data.length);
  const decoder = new decoderModule.Decoder();
  const dmesh = new decoderModule.Mesh();
  const status = decoder.DecodeBufferToMesh(dbuf, dmesh);
  if (!status.ok()) throw new Error('draco decode: ' + status.error_msg());
  const attrId = ext.attributes.POSITION;
  const attr = decoder.GetAttributeByUniqueId(dmesh, attrId);
  const n = dmesh.num_points();
  const arr = new decoderModule.DracoFloat32Array();
  decoder.GetAttributeFloatForAllPoints(dmesh, attr, arr);
  const out = new Float32Array(n * 3);
  for (let i = 0; i < n * 3; i++) out[i] = arr.GetValue(i);
  decoderModule.destroy(arr);
  decoderModule.destroy(dmesh);
  decoderModule.destroy(decoder);
  decoderModule.destroy(dbuf);
  return out;
};

const walk = (nodeIdx, parent) => {
  const node = json.nodes[nodeIdx];
  const local = node.matrix
    ? node.matrix
    : mat4.fromTRS(node.translation, node.rotation, node.scale);
  const world = mat4.mul(parent, local);
  if (node.mesh !== undefined) {
    for (const prim of json.meshes[node.mesh].primitives) {
      const pos = decodePrim(prim);
      if (!pos) continue;
      for (let i = 0; i < pos.length; i += 3) points.push(apply(world, [pos[i], pos[i + 1], pos[i + 2]]));
    }
  }
  for (const c of node.children || []) walk(c, world);
};
const scene = json.scenes[json.scene || 0];
for (const n of scene.nodes) walk(n, mat4.identity());

if (!points.length) throw new Error('koi position nahi mili');

const min = [Infinity, Infinity, Infinity];
const max = [-Infinity, -Infinity, -Infinity];
for (const p of points)
  for (let i = 0; i < 3; i++) {
    if (p[i] < min[i]) min[i] = p[i];
    if (p[i] > max[i]) max[i] = p[i];
  }
const center = [0, 1, 2].map((i) => (min[i] + max[i]) / 2);
const size = [0, 1, 2].map((i) => max[i] - min[i]);
const longest = Math.max(...size);
const norm = points.map((p) => [0, 1, 2].map((i) => (p[i] - center[i]) / longest));

// Har axis par occupancy histogram — kaun si side patli plate hai, pata chale
const occupancy = [0, 1, 2].map((ax) => {
  const bins = 20;
  const h = new Array(bins).fill(0);
  for (const p of norm) {
    const t = Math.min(bins - 1, Math.max(0, Math.floor(((p[ax] + 0.5) * bins) | 0)));
    h[t] += 1;
  }
  return h;
});

// Downsample: har bin (x,y,z) se thode points, taaki bbox honest rahe
const stride = Math.max(1, Math.floor(norm.length / 4000));
const sample = norm.filter((_, i) => i % stride === 0).map((p) => p.map((v) => Math.round(v * 1000) / 1000));

const out = {
  file: path.basename(glbPath),
  vertices: points.length,
  raw: {min, max, size, longest},
  normalized_sample: sample.length,
  points: sample,
  occupancy,
};
if (manifestPath) {
  // manifest.json mein silhouette points likho (scene_geom.py inse subject bbox naapta hai)
  const man = JSON.parse(fs.readFileSync(manifestPath, 'utf8'));
  const target = man.models.find((m) => m.accepted) || man.models[0];
  target.silhouette = {
    vertices: out.vertices,
    raw_size: out.raw.size.map((v) => Math.round(v * 100) / 100),
    longest: Math.round(out.raw.longest * 100) / 100,
    points: out.points.filter((_, i) => i % 3 === 0),
    note: 'normalized: model centre = 0, longest side = 1 (wahi jo useNasaModel karta hai)',
  };
  fs.writeFileSync(manifestPath, JSON.stringify(man, null, 2) + '\n');
  console.log(`manifest updated: ${manifestPath} (${out.points.length} points)`);
} else if (asJson) {
  process.stdout.write(JSON.stringify(out));
} else {
  console.log('vertices', points.length, 'longest', longest.toFixed(2));
  console.log('size', size.map((v) => v.toFixed(2)).join(' x '));
  console.log('occupancy (normalized, 20 bins):');
  ['x', 'y', 'z'].forEach((ax, i) => console.log(' ', ax, occupancy[i].join(' ')));
}
