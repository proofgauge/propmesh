// CPU preview. The Python owner keeps topology and texels alive until release.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <embree4/rtcore.h>
#include <memory>
#include <omp.h>
#include <vector>
#ifdef _WIN32
#define API extern "C" __declspec(dllexport)
#else
#define API extern "C"
#endif
using namespace std;
namespace {
struct V {
  float x, y, z;
  V operator+(V b) const { return {x + b.x, y + b.y, z + b.z}; }
  V operator-(V b) const { return {x - b.x, y - b.y, z - b.z}; }
  V operator*(float s) const { return {x * s, y * s, z * s}; }
  V operator*(V b) const { return {x * b.x, y * b.y, z * b.z}; }
  float dot(V b) const { return x * b.x + y * b.y + z * b.z; }
  V unit() const { return *this * (1.f / sqrtf(max(dot(*this), 1e-20f))); }
};
float clip(float v) { return clamp(v, 0.f, 1.f); }
struct Pose {
  V p, n;
};
struct Mat {
  float a[2][3][4];
  V mul(V p, int n) const {
    const auto &r = a[n];
    return {p.x * r[0][0] + p.y * r[0][1] + p.z * r[0][2] + r[0][3],
            p.x * r[1][0] + p.y * r[1][1] + p.z * r[1][2] + r[1][3],
            p.x * r[2][0] + p.y * r[2][1] + p.z * r[2][2] + r[2][3]};
  }
};
struct Vertex {
  V p, n, col;
  float u, v, tex, part, emit, joints[4], weights[4];
};
struct Face {
  uint32_t a, b, c;
};
static_assert(sizeof(Vertex) == 22 * sizeof(float));
static_assert(sizeof(Pose) == 6 * sizeof(float));
struct Box {
  V lo{1e30f, 1e30f, 1e30f}, hi{-1e30f, -1e30f, -1e30f};
  void add(V p) {
    lo = {min(lo.x, p.x), min(lo.y, p.y), min(lo.z, p.z)};
    hi = {max(hi.x, p.x), max(hi.y, p.y), max(hi.z, p.z)};
  }
  bool hits(V p, V inv) const {
    V a = (lo - p) * inv, b = (hi - p) * inv;
    float near = max(max(min(a.x, b.x), min(a.y, b.y)), min(a.z, b.z));
    float far = min(min(max(a.x, b.x), max(a.y, b.y)), max(a.z, b.z));
    return far >= max(near, 0.f);
  }
};
V invDir(V d) { return {d.x ? 1.f / d.x : 1.e20f, d.y ? 1.f / d.y : 1.e20f, d.z ? 1.f / d.z : 1.e20f}; }
struct Mesh {
  bool moved = false;
  const Vertex *src;
  const Face *triangles;
  const float *atlas;
  vector<Pose> shape;
  vector<V> old;
  RTCGeometry geo = nullptr;
  int base, actor;
  bool ready = false;
  ~Mesh() {
    if (geo)
      rtcReleaseGeometry(geo);
  }
  void deform(const Mat *matrices, int workers) {
    int count = int(old.size());
#pragma omp parallel for num_threads(workers) schedule(static) if (count > 8000)
    for (int i = 0; i < count; ++i) {
      const auto &a = src[i];
      V p{}, n{};
      for (int b = 0; b < 4; ++b) {
        float w = a.weights[b];
        if (w <= 0)
          continue;
        const auto &m = matrices[int(a.joints[b])];
        p = p + m.mul(a.p, 0) * w;
        n = n + m.mul(a.n, 1) * w;
        if (w == 1.f)
          break;
      }
      old[i] = ready ? shape[i].p : p;
      shape[i] = {p, n.unit()};
    }
    ready = true;
    rtcUpdateGeometryBuffer(geo, RTC_BUFFER_TYPE_VERTEX, 0);
    rtcCommitGeometry(geo);
  }
  V albedo(const Vertex &a, const Vertex &b, const Vertex &c, float i, float j, float k) const {
    V col = a.col * i + b.col * j + c.col * k;
    if (a.tex < 0)
      return col;
    float x = (a.u * i + b.u * j + c.u * k) * 512 - .5f, y = (a.v * i + b.v * j + c.v * k) * 512 - .5f;
    int ix = int(floorf(x)), iy = int(floorf(y));
    float u = x - ix, v = y - iy;
    auto pixel = [&](int dx, int dy) {
      const float *rgb = atlas + 3 * ((int(a.tex) << 18) + (((iy + dy) & 511) << 9) + ((ix + dx) & 511));
      return V{rgb[0], rgb[1], rgb[2]};
    };
    return col * ((pixel(0, 0) * (1 - u) + pixel(1, 0) * u) * (1 - v) +
                  (pixel(0, 1) * (1 - u) + pixel(1, 1) * u) * v);
  }
};
struct Camera {
  V eye, forward, right, up, settings;
};
struct Light {
  V sun, sunRGB, sky, diskX, diskY, position, power, params;
};
struct Sample {
  V p;
  float z;
  uint32_t object;
  uint16_t person;
};
struct Pass {
  V direct, ambient;
  float vis;
};
struct Film {
  RTCDevice device;
  RTCScene scene;
  vector<unique_ptr<Mesh>> objects;
  vector<Pass> buffer;
  vector<Sample> saved;
  int workers;
  bool dirty = false;
  array<uint8_t, 8192> lut{};
  explicit Film(int threads) : workers(threads) {
    device = rtcNewDevice(nullptr);
    scene = rtcNewScene(device);
    rtcSetSceneFlags(scene, RTC_SCENE_FLAG_DYNAMIC);
    rtcSetSceneBuildQuality(scene, RTC_BUILD_QUALITY_LOW);
    for (int i = 0; i < 8192; i++) {
      float c = i / 8191.f;
      lut[i] = uint8_t(255.f * (c < .0031308f ? 12.92f * c : 1.055f * powf(c, 1 / 2.4f) - .055f) + .5f);
    }
  }
  ~Film() {
    objects.clear();
    rtcReleaseScene(scene);
    rtcReleaseDevice(device);
  }
  inline int encode(float x) const { return lut[int(clip(x) * 8191 + .5f)]; }
  float clear(V p, V dir, float d) const {
    RTCRay r{};
    r.org_x = p.x;
    r.org_y = p.y;
    r.org_z = p.z;
    r.dir_x = dir.x;
    r.dir_y = dir.y;
    r.dir_z = dir.z;
    r.tnear = .00042f;
    r.tfar = d;
    r.mask = 1;
    rtcOccluded1(scene, &r);
    return r.tfar < 0 ? 0.f : 1.f;
  }
};
} // namespace
API Film *create(int n) { return new Film(n); }
API void release(Film *f) { delete f; }
API int attach(Film *f, const Vertex *vertices, int nv, const Face *triangles, int nf,
               const float *atlas, int base, int actor, const Mat *m, int dynamic) {
  auto part = make_unique<Mesh>();
  part->src = vertices;
  part->triangles = triangles;
  part->atlas = atlas;
  part->base = base;
  part->actor = actor;
  // Extra position allows Embree to read a full aligned float4 at the last vertex.
  part->shape.resize(nv + 1);
  part->old.resize(nv);
  auto g = part->geo = rtcNewGeometry(f->device, RTC_GEOMETRY_TYPE_TRIANGLE);
  rtcSetGeometryBuildQuality(g, dynamic ? RTC_BUILD_QUALITY_REFIT : RTC_BUILD_QUALITY_MEDIUM);
  rtcSetSharedGeometryBuffer(g, RTC_BUFFER_TYPE_VERTEX, 0, RTC_FORMAT_FLOAT3, part->shape.data(), 0,
                             sizeof(Pose), nv);
  rtcSetSharedGeometryBuffer(g, RTC_BUFFER_TYPE_INDEX, 0, RTC_FORMAT_UINT3, triangles, 0, sizeof(Face),
                             nf);
  part->deform(m, f->workers);
  int index = int(f->objects.size());
  rtcAttachGeometryByID(f->scene, g, index);
  f->objects.push_back(move(part));
  f->dirty = true;
  return index;
}
API void update(Film *f, int id, const Mat *matrices) {
  auto &obj = *f->objects[id];
  obj.moved = matrices != nullptr;
  if (matrices) {
    obj.deform(matrices, f->workers);
    f->dirty = true;
  } else {
    for (size_t i = 0; i < obj.old.size(); ++i)
      obj.old[i] = obj.shape[i].p;
  }
}
API int commit(Film *f) {
  if (f->dirty) {
    rtcCommitScene(f->scene);
    f->dirty = false;
  }
  return int(rtcGetDeviceError(f->device));
}
API const Pose *positions(Film *f, int id) { return f->objects[id]->shape.data(); }

API void draw(Film *f, const Camera *cams, const Light *light, int w, int h, unsigned char *image,
              float *depth, uint32_t *object, uint16_t *person, float *motion, float *sunMask,
              int reuse) {
  const auto &cam = cams[0], &prev = cams[1];
  const auto &key = *light;
  float scale = cam.settings.x;
  f->buffer.resize(size_t(w) * h);
  bool soft = key.params.x > 0;
  const V directions[4] = {(key.sun + key.diskX).unit(), (key.sun - key.diskY).unit(),
                           (key.sun + key.diskY).unit(), (key.sun - key.diskX).unit()};
  f->saved.resize(size_t(w) * h);
  V invKey[4];
  for (int k = 0; k < 4; k++)
    invKey[k] = invDir(directions[k]);
  int xmin = w, ymin = h, xmax = -1, ymax = -1;
  Box changed;
  bool moved = false;
  // Include both the old and the new volumes, so newly uncovered areas are traced too.
  if (reuse) {
    for (auto &ptr : f->objects) {
      auto &obj = *ptr;
      if (!obj.moved)
        continue;
      moved = true;
      for (size_t i = 0; i < obj.old.size(); ++i) {
        changed.add(obj.old[i]);
        changed.add(obj.shape[i].p);
      }
    }
    if (moved) {
      V pad{.005f, .005f, .005f};
      changed.lo = changed.lo - pad;
      changed.hi = changed.hi + pad;
      for (int k = 0; k < 8; k++) {
        V p = V{k & 1 ? changed.lo.x : changed.hi.x, k & 2 ? changed.lo.y : changed.hi.y,
                k & 4 ? changed.lo.z : changed.hi.z} -
              cam.eye;
        float z = p.dot(cam.forward);
        if (z <= 0) {
          reuse = 0;
          break;
        }
        int x = int(clamp(w * .5f + scale * p.dot(cam.right) / z, -100000.f, 100000.f));
        int y = int(clamp(h * .5f - scale * p.dot(cam.up) / z, -100000.f, 100000.f));
        xmin = min(xmin, x - 2);
        ymin = min(ymin, y - 2);
        xmax = max(xmax, x + 2);
        ymax = max(ymax, y + 2);
      }
    }
  }
#pragma omp parallel for num_threads(f->workers) schedule(dynamic, 4)
  for (int y = 0; y < h; ++y) {
    V vertical = cam.forward * scale + cam.up * (h * .5f - y - .5f);
    RTCIntersectArguments args;
    rtcInitIntersectArguments(&args);
    args.flags = RTC_RAY_QUERY_FLAG_COHERENT;
    RTCOccludedArguments occ;
    rtcInitOccludedArguments(&occ);
    occ.flags = RTC_RAY_QUERY_FLAG_COHERENT;
    for (int x0 = 0; x0 < w; x0 += 8) {
      if (reuse && (!moved || x0 > xmax || x0 + 7 < xmin || y < ymin || y > ymax)) {
        bool trace = false;
        if (moved)
          for (int x = x0; x < x0 + 8 && x < w; x++) {
            const auto &old = f->saved[y * w + x];
            if (!old.object)
              continue;
            if (changed.hits(old.p, invKey[(x & 1) + 2 * (y & 1)]) ||
                (key.params.y > 0 && changed.hits(old.p, invDir(key.position - old.p)))) {
              trace = true;
              break;
            }
          }
        if (!trace) {
          for (int x = x0; x < x0 + 8 && x < w; x++) {
            int idx = y * w + x;
            auto &old = f->saved[idx];
            depth[idx] = old.z;
            object[idx] = old.object;
            person[idx] = old.person;
            motion[idx * 2] = motion[idx * 2 + 1] = 0;
          }
          continue;
        }
      }
      alignas(32) int mask[8], lit[8];
      RTCRayHit8 rh{};
      RTCRay8 shadow{};
      V dirs[8];
      for (int k = 0; k < 8; k++) {
        int x = x0 + k;
        mask[k] = x < w ? -1 : 0;
        lit[k] = 0;
        V d = dirs[k] = (vertical + cam.right * (x + .5f - w * .5f)).unit();
        rh.ray.org_x[k] = cam.eye.x;
        rh.ray.org_y[k] = cam.eye.y;
        rh.ray.org_z[k] = cam.eye.z;
        rh.ray.dir_x[k] = d.x;
        rh.ray.dir_y[k] = d.y;
        rh.ray.dir_z[k] = d.z;
        rh.ray.tnear[k] = cam.settings.y;
        rh.ray.tfar[k] = cam.settings.z;
        rh.ray.mask[k] = 1;
        rh.hit.geomID[k] = RTC_INVALID_GEOMETRY_ID;
      }
      rtcIntersect8(mask, f->scene, &rh, &args);
      for (int k = 0; k < 8 && x0 + k < w; k++) {
        int x = x0 + k, idx = y * w + x;
        V d = dirs[k];
        if (rh.hit.geomID[k] == RTC_INVALID_GEOMETRY_ID) {
          f->buffer[idx] = {{}, key.sky * (1.13f + .47f * clip(1.f - d.z)), 0};
          f->saved[idx] = {};
          depth[idx] = 0;
          object[idx] = 0;
          person[idx] = 0;
          motion[idx * 2] = motion[idx * 2 + 1] = 0;
          continue;
        }
        const auto &mesh = *f->objects[rh.hit.geomID[k]];
        auto tri = mesh.triangles[rh.hit.primID[k]];
        auto &a = mesh.src[tri.a], &b = mesh.src[tri.b], &c = mesh.src[tri.c];
        float u = rh.hit.u[k], v = rh.hit.v[k], t = 1.f - u - v;
        V n = (mesh.shape[tri.a].n * t + mesh.shape[tri.b].n * u + mesh.shape[tri.c].n * v).unit();
        if (n.dot(d) > 0)
          n = n * (-1);
        V col = mesh.albedo(a, b, c, t, u, v);
        V geo = V{rh.hit.Ng_x[k], rh.hit.Ng_y[k], rh.hit.Ng_z[k]}.unit();
        if (geo.dot(d) > 0)
          geo = geo * (-1);
        V p = cam.eye + d * rh.ray.tfar[k] + geo * .00068f;
        float nd = clip(n.dot(key.sun));
        V l = soft ? directions[(x & 1) + 2 * (y & 1)] : key.sun;
        lit[k] = nd > 0 ? -1 : 0;
        shadow.org_x[k] = p.x;
        shadow.org_y[k] = p.y;
        shadow.org_z[k] = p.z;
        shadow.dir_x[k] = l.x;
        shadow.dir_y[k] = l.y;
        shadow.dir_z[k] = l.z;
        shadow.tnear[k] = .00042f;
        shadow.tfar[k] = cam.settings.z;
        shadow.mask[k] = 1;
        V fill = key.sky + V{a.emit, a.emit, a.emit};
        if (key.params.y > 0) {
          V lamp = key.position - p;
          float d2 = max(.001f, lamp.dot(lamp)), dist = sqrtf(d2);
          lamp = lamp * (1.f / dist);
          float energy = clip(lamp.dot(n)) / d2;
          if (energy > .001f && f->clear(p, lamp, dist - .002f) > 0)
            fill = fill + key.power * energy;
        }
        f->buffer[idx] = {col * key.sunRGB * nd, col * fill, 0};
        depth[idx] = rh.ray.tfar[k] * d.dot(cam.forward);
        object[idx] = mesh.base + uint32_t(a.part);
        person[idx] = uint16_t(mesh.actor);
        f->saved[idx] = {p, depth[idx], object[idx], person[idx]};
        if (reuse && !mesh.moved) {
          motion[idx * 2] = motion[idx * 2 + 1] = 0;
          continue;
        }
        V old = mesh.old[tri.a] * t + mesh.old[tri.b] * u + mesh.old[tri.c] * v - prev.eye;
        float before = old.dot(prev.forward);
        float zoom = prev.settings.x / max(.0001f, before);
        motion[idx * 2] = before > 0 ? x + .5f - w * .5f - old.dot(prev.right) * zoom : 0;
        motion[idx * 2 + 1] = before > 0 ? y + .5f - h * .5f + old.dot(prev.up) * zoom : 0;
      }
      rtcOccluded8(lit, f->scene, &shadow, &occ);
      for (int k = 0; k < 8 && x0 + k < w; k++)
        f->buffer[y * w + x0 + k].vis = lit[k] && shadow.tfar[k] > 0 ? 1.f : 0.f;
    }
  }
  for (auto &ptr : f->objects)
    ptr->moved = false;
// Gather visibility estimates only from nearby parts of the same receiver.
// Normals, detail colour and the final RGB image are never spatially filtered.
#pragma omp parallel for num_threads(f->workers) schedule(static)
  for (int y = 0; y < h; ++y)
    for (int x = 0; x < w; ++x) {
      int i = y * w + x;
      float z = depth[i];
      auto &m = f->buffer[i];
      float vis = m.vis, ao = 1.f;
      if (z > 0 && soft && x > 0 && x + 1 < w && y > 0 && y + 1 < h) {
        float epsilon = .005f + 3.21f * z / scale;
        float count = 2;
        vis += m.vis;
        for (int k : {1, -1, w, -w, w - 1, w + 1, 1 - w, -1 - w}) {
          if (fabsf(depth[i + k] - z) < epsilon && object[i] == object[i + k]) {
            vis += f->buffer[i + k].vis;
            count++;
          }
        }
        vis /= count;
      }
      if (z > 0 && key.params.z > 0) {
        int radius = clamp(int(.052f * scale / z), 2, 32);
        if (x >= radius && x + radius < w && y >= radius && y + radius < h) {
          float occ = 0;
          for (int s : {radius, radius * w, radius * (w + 1), radius * (w - 1)}) {
            float a = z - depth[i - s], b = z - depth[i + s];
            float t = max(a, b);
            if (t > .006f && t < .177f && min(a, b) > -.19f)
              occ += clip((a + b - .002f) * 31.f) * clip(1.f - t * 4.7f);
          }
          ao = 1 - clip(occ * .25f) * key.params.z;
        }
      }
      sunMask[i] = vis;
      V rgb = m.direct * vis + m.ambient * ao;
      image[i * 3] = f->encode(rgb.x);
      image[i * 3 + 1] = f->encode(rgb.y);
      image[i * 3 + 2] = f->encode(rgb.z);
    }
}
