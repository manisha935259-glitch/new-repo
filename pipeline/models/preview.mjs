#!/usr/bin/env node
// Model ka test-render (Chrome ke bina). Batch 3B kehta hai: har model pehle render karke
// dekho — low-poly / untextured / galat object reject karo. Yahi tool wo proof deta hai.
//
//   node pipeline/models/preview.mjs public/models/hubble/model.glb \
//        --views 0,90 --out reports/design/model-test --size 640
//
// Ek chhota software rasterizer: Draco-se decode -> lookat camera -> z-buffer -> PNG.
// Texture nahi, sirf geometry + shading (isliye untextured model yahan flat dikhega).
import fs from 'node:fs';
import zlib from 'node:zlib';

const args = process.argv.slice(2);
const glbPath = args[0];
const opt = (name, def) => {
  const i = args.indexOf(`--${name}`);
  return i >= 0 ? args[i + 1] : def;
};
if (!glbPath) {
  console.error('usage: preview.mjs <model.glb> [--views 0,90] [--out prefix] [--size 640]');
  process.exit(2);
}
const views = String(opt('views', '0')).split(',').map(Number);
const outPrefix = opt('out', 'reports/design/model-test');
const S = Number(opt('size', 640));
const elev = Number(opt('elev', 18));

// ---- GLB + Draco ----
const buf = fs.readFileSync(glbPath);
let off = 12, json = null, bin = null;
while (off < buf.length) {
  const len = buf.readUInt32LE(off);
  const type = buf.readUInt32LE(off + 4);
  const body = buf.subarray(off + 8, off + 8 + len);
  if (type === 0x4e4f534a) json = JSON.parse(body.toString('utf8'));
  if (type === 0x004e4942) bin = body;
  off += 8 + len + ((4 - (len % 4)) % 4);
}
const draco3d = await import('draco3d');
const dm = await draco3d.createDecoderModule({});

const mul = (a, b) => {
  const o = new Array(16).fill(0);
  for (let i = 0; i < 4; i++)
    for (let j = 0; j < 4; j++)
      for (let k = 0; k < 4; k++) o[i * 4 + j] += a[i * 4 + k] * b[k * 4 + j];
  return o;
};
const trs = (t = [0, 0, 0], q = [0, 0, 0, 1], s = [1, 1, 1]) => {
  const [x, y, z, w] = q;
  return [
    (1 - 2 * (y * y + z * z)) * s[0], 2 * (x * y + z * w) * s[0], 2 * (x * z - y * w) * s[0], 0,
    2 * (x * y - z * w) * s[1], (1 - 2 * (x * x + z * z)) * s[1], 2 * (y * z + x * w) * s[1], 0,
    2 * (x * z + y * w) * s[2], 2 * (y * z - x * w) * s[2], (1 - 2 * (x * x + y * y)) * s[2], 0,
    t[0], t[1], t[2], 1,
  ];
};
const xf = (m, p) => [
  m[0] * p[0] + m[4] * p[1] + m[8] * p[2] + m[12],
  m[1] * p[0] + m[5] * p[1] + m[9] * p[2] + m[13],
  m[2] * p[0] + m[6] * p[1] + m[10] * p[2] + m[14],
];

const verts = [];
const tris = [];
const walk = (ni, parent) => {
  const node = json.nodes[ni];
  const world = mul(parent, node.matrix || trs(node.translation, node.rotation, node.scale));
  if (node.mesh !== undefined) {
    for (const prim of json.meshes[node.mesh].primitives) {
      const ext = prim.extensions?.KHR_draco_mesh_compression;
      if (!ext) continue;
      const view = json.bufferViews[ext.bufferView];
      const data = new Uint8Array(bin.buffer, bin.byteOffset + (view.byteOffset || 0), view.byteLength);
      const db = new dm.DecoderBuffer();
      db.Init(data, data.length);
      const dec = new dm.Decoder();
      const mesh = new dm.Mesh();
      if (!dec.DecodeBufferToMesh(db, mesh).ok()) throw new Error('draco decode fail');
      const attr = dec.GetAttributeByUniqueId(mesh, ext.attributes.POSITION);
      const n = mesh.num_points();
      const arr = new dm.DracoFloat32Array();
      dec.GetAttributeFloatForAllPoints(mesh, attr, arr);
      const base = verts.length;
      for (let i = 0; i < n; i++) {
        verts.push(xf(world, [arr.GetValue(i * 3), arr.GetValue(i * 3 + 1), arr.GetValue(i * 3 + 2)]));
      }
      const fa = new dm.DracoInt32Array();
      for (let f = 0; f < mesh.num_faces(); f++) {
        dec.GetFaceFromMesh(mesh, f, fa);
        tris.push([base + fa.GetValue(0), base + fa.GetValue(1), base + fa.GetValue(2)]);
      }
      dm.destroy(fa);
      dm.destroy(arr);
      dm.destroy(mesh);
      dm.destroy(dec);
      dm.destroy(db);
    }
  }
  for (const c of node.children || []) walk(c, world);
};
for (const n of json.scenes[json.scene || 0].nodes) walk(n, [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]);

// centre + scale (longest side = 1)
const mn = [Infinity, Infinity, Infinity], mx = [-Infinity, -Infinity, -Infinity];
for (const v of verts) for (let i = 0; i < 3; i++) { mn[i] = Math.min(mn[i], v[i]); mx[i] = Math.max(mx[i], v[i]); }
const c = [0, 1, 2].map((i) => (mn[i] + mx[i]) / 2);
const longest = Math.max(...[0, 1, 2].map((i) => mx[i] - mn[i]));
const base = verts.map((v) => [0, 1, 2].map((i) => (v[i] - c[i]) / longest));

// ---- PNG writer ----
const crcTable = new Int32Array(256).map((_, n) => {
  let x = n;
  for (let k = 0; k < 8; k++) x = x & 1 ? 0xedb88320 ^ (x >>> 1) : x >>> 1;
  return x;
});
const crc = (b) => {
  let x = ~0;
  for (const v of b) x = crcTable[(x ^ v) & 0xff] ^ (x >>> 8);
  return ~x >>> 0;
};
const chunk = (t, d) => {
  const l = Buffer.alloc(4);
  l.writeUInt32BE(d.length);
  const tt = Buffer.from(t);
  const cc = Buffer.alloc(4);
  cc.writeUInt32BE(crc(Buffer.concat([tt, d])));
  return Buffer.concat([l, tt, d, cc]);
};
const png = (w, h, rgb) => {
  const raw = Buffer.alloc((w * 3 + 1) * h);
  for (let y = 0; y < h; y++) Buffer.from(rgb.subarray(y * w * 3, (y + 1) * w * 3)).copy(raw, y * (w * 3 + 1) + 1);
  const ihdr = Buffer.alloc(13);
  ihdr.writeUInt32BE(w, 0);
  ihdr.writeUInt32BE(h, 4);
  ihdr[8] = 8;
  ihdr[9] = 2;
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk('IHDR', ihdr),
    chunk('IDAT', zlib.deflateSync(raw, {level: 9})), chunk('IEND', Buffer.alloc(0))]);
};

const norm = (v) => {
  const l = Math.hypot(...v) || 1;
  return v.map((x) => x / l);
};
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];

const report = [];
views.forEach((azDeg) => {
  const rgb = new Uint8Array(S * S * 3).fill(0);
  const zbuf = new Float32Array(S * S).fill(Infinity);
  const az = (azDeg * Math.PI) / 180;
  const el = (elev * Math.PI) / 180;
  const dist = 2.6;
  const eye = [Math.cos(az) * Math.cos(el) * dist, Math.sin(el) * dist, Math.sin(az) * Math.cos(el) * dist];
  const f = norm([-eye[0], -eye[1], -eye[2]]);
  const r = norm(cross(f, [0, 1, 0]));
  const u = cross(r, f);
  const fov = (30 * Math.PI) / 180;
  const tan = Math.tan(fov / 2);
  const light = norm([0.5, 0.75, 0.4]);
  let sx0 = Infinity, sx1 = -Infinity, sy0 = Infinity, sy1 = -Infinity;
  const proj = (p) => {
    const d = [p[0] - eye[0], p[1] - eye[1], p[2] - eye[2]];
    const z = dot(f, d);
    if (z <= 0.05) return null;
    const x = dot(r, d) / (z * tan);
    const y = dot(u, d) / (z * tan);
    return {x: (x * 0.5 + 0.5) * S, y: (0.5 - y * 0.5 * (1 / 1)) * S, z};
  };
  const sp = base.map(proj);
  for (const p of sp) {
    if (!p) continue;
    sx0 = Math.min(sx0, p.x); sx1 = Math.max(sx1, p.x);
    sy0 = Math.min(sy0, p.y); sy1 = Math.max(sy1, p.y);
  }
  for (const t of tris) {
    const a = sp[t[0]], b = sp[t[1]], cc = sp[t[2]];
    if (!a || !b || !cc) continue;
    const e1 = [base[t[1]][0] - base[t[0]][0], base[t[1]][1] - base[t[0]][1], base[t[1]][2] - base[t[0]][2]];
    const e2 = [base[t[2]][0] - base[t[0]][0], base[t[2]][1] - base[t[0]][1], base[t[2]][2] - base[t[0]][2]];
    let nrm = norm(cross(e1, e2));
    if (dot(nrm, [eye[0] - base[t[0]][0], eye[1] - base[t[0]][1], eye[2] - base[t[0]][2]]) < 0) nrm = nrm.map((v) => -v);
    const lam = Math.abs(dot(nrm, light));
    const shade = Math.min(1, 0.16 + 0.9 * lam);
    const col = [Math.round(232 * shade), Math.round(236 * shade), Math.round(242 * shade)];
    const minx = Math.max(0, Math.floor(Math.min(a.x, b.x, cc.x)));
    const maxx = Math.min(S - 1, Math.ceil(Math.max(a.x, b.x, cc.x)));
    const miny = Math.max(0, Math.floor(Math.min(a.y, b.y, cc.y)));
    const maxy = Math.min(S - 1, Math.ceil(Math.max(a.y, b.y, cc.y)));
    const area = (b.x - a.x) * (cc.y - a.y) - (cc.x - a.x) * (b.y - a.y);
    if (Math.abs(area) < 1e-9) continue;
    for (let y = miny; y <= maxy; y++) {
      for (let x = minx; x <= maxx; x++) {
        const w0 = ((b.x - x) * (cc.y - y) - (cc.x - x) * (b.y - y)) / area;
        const w1 = ((cc.x - x) * (a.y - y) - (a.x - x) * (cc.y - y)) / area;
        const w2 = 1 - w0 - w1;
        if (w0 < 0 || w1 < 0 || w2 < 0) continue;
        const z = w0 * a.z + w1 * b.z + w2 * cc.z;
        const i = y * S + x;
        if (z < zbuf[i]) {
          zbuf[i] = z;
          rgb[i * 3] = col[0];
          rgb[i * 3 + 1] = col[1];
          rgb[i * 3 + 2] = col[2];
        }
      }
    }
  }
  const file = `${outPrefix}-az${String(azDeg).padStart(3, '0')}.png`;
  fs.writeFileSync(file, png(S, S, rgb));
  const w = sx1 - sx0, h = sy1 - sy0;
  report.push({view: `${azDeg}deg`, file, widthFrac: +(w / S).toFixed(3), heightFrac: +(h / S).toFixed(3),
    aspect: +(w / h).toFixed(2), px: {x0: Math.round(sx0), x1: Math.round(sx1), y0: Math.round(sy0), y1: Math.round(sy1)}});
});
console.log(JSON.stringify({model: glbPath, triangles: tris.length, vertices: verts.length, views: report}, null, 2));
