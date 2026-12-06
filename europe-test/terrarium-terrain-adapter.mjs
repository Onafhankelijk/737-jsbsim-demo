/**
 * Real-world terrain adapter based on OpenSkyFlight's Terrarium approach.
 *
 * Compatible with the existing Three.js renderer: Three is injected by the
 * caller, so this module does not require WebGPU, TSL, or a second renderer.
 * Elevation source: AWS Terrain Tiles (Terrarium encoding).
 * Imagery source: Esri World Imagery (see attribution/terms in docs).
 */

const EARTH_CIRCUMFERENCE_M = 40075016.686;
const MAX_MERCATOR_LAT = 85.05112878;
const TILE_SIZE = 256;

export function latLonToTile(latitude, longitude, zoom) {
  if (![latitude, longitude, zoom].every(Number.isFinite) || !Number.isInteger(zoom) || zoom < 0 || zoom > 15) {
    throw new TypeError("Latitude, longitude and zoom 0..15 are required");
  }
  const lat = Math.max(-MAX_MERCATOR_LAT, Math.min(MAX_MERCATOR_LAT, latitude));
  const n = 2 ** zoom;
  return {
    x: Math.max(0, Math.min(n - 1, Math.floor(((longitude + 180) / 360) * n))),
    y: Math.max(0, Math.min(n - 1, Math.floor((1 - Math.asinh(Math.tan(lat * Math.PI / 180)) / Math.PI) * 0.5 * n)))
  };
}

export function terrariumPixelToMeters(r, g, b) {
  return r * 256 + g + b / 256 - 32768;
}

export function decodeTerrariumRGBA(rgba, width = TILE_SIZE, height = TILE_SIZE) {
  if (!rgba || rgba.length !== width * height * 4) throw new TypeError("Invalid Terrarium RGBA pixel buffer");
  const heights = new Float32Array(width * height);
  for (let i = 0; i < heights.length; i++) {
    const p = i * 4;
    heights[i] = terrariumPixelToMeters(rgba[p], rgba[p + 1], rgba[p + 2]);
  }
  return heights;
}

export function sampleHeightmap(heightmap, u, v, size = TILE_SIZE) {
  if (!heightmap || heightmap.length !== size * size || !Number.isFinite(u) || !Number.isFinite(v)) {
    throw new TypeError("A square heightmap and finite UV coordinates are required");
  }
  const x = Math.max(0, Math.min(size - 1, u * (size - 1)));
  const y = Math.max(0, Math.min(size - 1, v * (size - 1)));
  const x0 = Math.floor(x), y0 = Math.floor(y);
  const x1 = Math.min(size - 1, x0 + 1), y1 = Math.min(size - 1, y0 + 1);
  const tx = x - x0, ty = y - y0;
  const a = heightmap[y0 * size + x0] * (1 - tx) + heightmap[y0 * size + x1] * tx;
  const b = heightmap[y1 * size + x0] * (1 - tx) + heightmap[y1 * size + x1] * tx;
  return a * (1 - ty) + b * ty;
}

function tileNorth(latitude, zoom) {
  const n = 2 ** zoom;
  return Math.atan(Math.sinh(Math.PI * (1 - 2 * latitude / n))) * 180 / Math.PI;
}
function tileBounds(x, y, zoom) {
  const n = 2 ** zoom;
  const lonWest = x / n * 360 - 180;
  const lonEast = (x + 1) / n * 360 - 180;
  const latNorth = Math.atan(Math.sinh(Math.PI * (1 - 2 * y / n))) * 180 / Math.PI;
  const latSouth = Math.atan(Math.sinh(Math.PI * (1 - 2 * (y + 1) / n))) * 180 / Math.PI;
  return { lonWest, lonEast, latNorth, latSouth };
}

export class TerrariumTerrainAdapter {
  constructor({ THREE, scene, origin, zoom = 12, radius = 1, maxCache = 48, imagery = true } = {}) {
    if (!THREE?.BufferGeometry || !THREE?.Mesh || !scene?.add) throw new TypeError("Three.js and a scene are required");
    if (!origin || !Number.isFinite(origin.latitudeDeg) || !Number.isFinite(origin.longitudeDeg)) {
      throw new TypeError("A geodetic origin is required");
    }
    this.THREE = THREE;
    this.scene = scene;
    this.origin = { ...origin, altitudeM: Number.isFinite(origin.altitudeM) ? origin.altitudeM : 0 };
    this.zoom = zoom;
    this.radius = radius;
    this.maxCache = maxCache;
    this.imagery = imagery;
    this.cache = new Map();
    this.pending = new Map();
    this.meshes = new Map();
    this.centerKey = "";
    this.disposed = false;
    this.textureLoader = imagery && THREE.TextureLoader ? new THREE.TextureLoader() : null;
  }

  _key(x, y) { return `${this.zoom}/${x}/${y}`; }

  async _loadHeightmap(x, y) {
    const key = this._key(x, y);
    if (this.cache.has(key)) return this.cache.get(key);
    if (this.pending.has(key)) return this.pending.get(key);
    const promise = (async () => {
      const url = `https://s3.amazonaws.com/elevation-tiles-prod/terrarium/${this.zoom}/${x}/${y}.png`;
      const response = await fetch(url);
      if (!response.ok) throw new Error(`Terrarium tile HTTP ${response.status}: ${url}`);
      const bitmap = await createImageBitmap(await response.blob());
      const canvas = document.createElement("canvas");
      canvas.width = TILE_SIZE; canvas.height = TILE_SIZE;
      const ctx = canvas.getContext("2d", { willReadFrequently: true });
      ctx.drawImage(bitmap, 0, 0, TILE_SIZE, TILE_SIZE);
      bitmap.close?.();
      const heights = decodeTerrariumRGBA(ctx.getImageData(0, 0, TILE_SIZE, TILE_SIZE).data);
      this.cache.set(key, heights);
      while (this.cache.size > this.maxCache) this.cache.delete(this.cache.keys().next().value);
      return heights;
    })();
    this.pending.set(key, promise);
    try { return await promise; } finally { this.pending.delete(key); }
  }

  _local(lon, lat) {
    const lat0 = this.origin.latitudeDeg * Math.PI / 180;
    const north = (lat - this.origin.latitudeDeg) * Math.PI / 180 * 6378137;
    const east = (lon - this.origin.longitudeDeg) * Math.PI / 180 * 6378137 * Math.cos(lat0);
    return { x: east, z: -north };
  }

  async _createTile(x, y) {
    const key = this._key(x, y);
    const heights = await this._loadHeightmap(x, y);
    if (this.disposed || this.meshes.has(key)) return;
    const { lonWest, lonEast, latNorth, latSouth } = tileBounds(x, y, this.zoom);
    const segments = 64;
    const positions = [], uvs = [], indices = [];
    for (let iy = 0; iy <= segments; iy++) {
      const v = iy / segments;
      const lat = latNorth + (latSouth - latNorth) * v;
      for (let ix = 0; ix <= segments; ix++) {
        const u = ix / segments;
        const lon = lonWest + (lonEast - lonWest) * u;
        const local = this._local(lon, lat);
        positions.push(local.x, sampleHeightmap(heights, u, v) - this.origin.altitudeM, local.z);
        uvs.push(u, 1 - v);
      }
    }
    for (let iy = 0; iy < segments; iy++) for (let ix = 0; ix < segments; ix++) {
      const a = iy * (segments + 1) + ix, b = a + 1, c = a + segments + 1, d = c + 1;
      indices.push(a, c, b, b, c, d);
    }
    const geometry = new this.THREE.BufferGeometry();
    geometry.setAttribute("position", new this.THREE.Float32BufferAttribute(positions, 3));
    geometry.setAttribute("uv", new this.THREE.Float32BufferAttribute(uvs, 2));
    geometry.setIndex(indices);
    geometry.computeVertexNormals();
    const material = new this.THREE.MeshStandardMaterial({ color: 0x879078, roughness: 1 });
    const mesh = new this.THREE.Mesh(geometry, material);
    mesh.frustumCulled = true;
    mesh.receiveShadow = true;
    mesh.userData.terrariumTile = key;
    if (this.textureLoader) {
      const url = `https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/${this.zoom}/${y}/${x}`;
      this.textureLoader.load(url, texture => {
        if (this.disposed || !this.meshes.has(key)) { texture.dispose(); return; }
        texture.colorSpace = this.THREE.SRGBColorSpace || undefined;
        texture.anisotropy = 4;
        material.map = texture;
        material.color.set(0xffffff);
        material.needsUpdate = true;
      }, undefined, () => {});
    }
    this.meshes.set(key, mesh);
    this.scene.add(mesh);
  }

  async update(latitudeDeg, longitudeDeg) {
    if (this.disposed) return;
    const center = latLonToTile(latitudeDeg, longitudeDeg, this.zoom);
    const key = this._key(center.x, center.y);
    if (key === this.centerKey) return;
    this.centerKey = key;
    const wanted = new Set();
    const n = 2 ** this.zoom;
    const tasks = [];
    for (let dy = -this.radius; dy <= this.radius; dy++) for (let dx = -this.radius; dx <= this.radius; dx++) {
      const x = center.x + dx, y = center.y + dy;
      if (x < 0 || x >= n || y < 0 || y >= n) continue;
      const tileKey = this._key(x, y);
      wanted.add(tileKey);
      if (!this.meshes.has(tileKey)) tasks.push(this._createTile(x, y).catch(error => {
        this.lastError = error;
      }));
    }
    await Promise.all(tasks);
    for (const [tileKey, mesh] of this.meshes) {
      if (!wanted.has(tileKey)) {
        this.scene.remove(mesh);
        mesh.geometry.dispose();
        if (mesh.material.map) mesh.material.map.dispose();
        mesh.material.dispose();
        this.meshes.delete(tileKey);
      }
    }
  }

  /** Return ground elevation in metres ASL, or null until its tile is cached. */
  getElevation(latitudeDeg, longitudeDeg) {
    const tile = latLonToTile(latitudeDeg, longitudeDeg, this.zoom);
    const heights = this.cache.get(this._key(tile.x, tile.y));
    if (!heights) return null;
    const n = 2 ** this.zoom;
    const fx = ((longitudeDeg + 180) / 360 * n) - tile.x;
    const latRad = latitudeDeg * Math.PI / 180;
    const fy = (1 - Math.asinh(Math.tan(latRad)) / Math.PI) * 0.5 * n - tile.y;
    return sampleHeightmap(heights, fx, fy);
  }

  dispose() {
    this.disposed = true;
    for (const mesh of this.meshes.values()) {
      this.scene.remove(mesh);
      mesh.geometry.dispose();
      if (mesh.material.map) mesh.material.map.dispose();
      mesh.material.dispose();
    }
    this.meshes.clear();
    this.cache.clear();
    this.pending.clear();
  }
}

export const TERRAIN_ATTRIBUTION = "Elevation: AWS Terrain Tiles (Terrarium) · Imagery: Esri World Imagery";
