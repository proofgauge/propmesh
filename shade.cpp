#include <embree4/rtcore.h>

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>
using namespace std;
namespace {
struct V {
  float x, y, z;
  V operator+(V v) const { return {x + v.x, y + v.y, z + v.z}; }
  V operator-(V v) const { return {x - v.x, y - v.y, z - v.z}; }
  V operator*(float k) const { return {x * k, y * k, z * k}; }
  V operator*(V v) const { return {x * v.x, y * v.y, z * v.z}; }
  float dot(V v) const { return x * v.x + y * v.y + z * v.z; }
  V cross(V v) const {
    return {y * v.z - z * v.y, z * v.x - x * v.z, x * v.y - y * v.x};
  }
  float len() const { return sqrtf(dot(*this)); }
  V unit() const { return *this * (1.f / max(1e-12f, len())); }
};
struct Vertex {
  V p, n, t;
  float u, v, mat;
};
struct Face {
  int v[3];
};
struct Material {
  int offset, w, h;
  float rough, metal;
};
const V white{1, 1, 1}, up{0, 0, 1};
float sat(float a) { return clamp(a, 0.f, 1.f); }
V mix(V a, V b, float x) { return a + (b - a) * x; }
uint32_t hash32(uint32_t x) {
  x ^= x >> 16;
  x *= 0x7feb352d;
  x ^= x >> 15;
  x *= 0x846ca68b;
  x ^= x >> 16;
  return x;
}
float rnd(uint32_t x) { return (hash32(x) >> 8) * 5.9604645e-8f; }
// Textures use a single, interleaved RGB + tangent normal atlas.
struct World {
  RTCScene scene;
  const Vertex *v;
  const Face *tris;
  const Material *mat;
  const unsigned char *atlas;
  int samples;
  V texel(const Material &m, float u, float v, int channel) const {
    float x = (u - floorf(u)) * (m.w - 1), y = (v - floorf(v)) * (m.h - 1);
    int i = min(m.w - 2, (int)x), j = min(m.h - 2, (int)y);
    auto pixel = [&](int k) {
      auto p = atlas + m.offset + 6 * (i + j * m.w + k) + channel;
      return V{(float)p[0], (float)p[1], (float)p[2]};
    };
    return mix(mix(pixel(0), pixel(1), x - i),
               mix(pixel(m.w), pixel(m.w + 1), x - i), y - j) *
           (1.f / 255);
  }
  float vis(V p, V l, float dist) const {
    RTCRay r{};
    r.org_x = p.x;
    r.org_y = p.y;
    r.org_z = p.z;
    r.dir_x = l.x;
    r.dir_y = l.y;
    r.dir_z = l.z;
    r.tnear = .013f;
    r.tfar = dist;
    r.mask = 1;
    rtcOccluded1(scene, &r);
    return r.tfar < 0 ? 0.f : 1.f;
  }
  V sample(V p, V d, float seed) const {
    RTCRayHit r{};
    r.ray.org_x = p.x;
    r.ray.org_y = p.y;
    r.ray.org_z = p.z;
    r.ray.dir_x = d.x;
    r.ray.dir_y = d.y;
    r.ray.dir_z = d.z;
    r.ray.tnear = .015f;
    r.ray.tfar = 5000;
    r.ray.mask = 1;
    r.hit.geomID = RTC_INVALID_GEOMETRY_ID;
    rtcIntersect1(scene, &r);
    if (r.hit.geomID == RTC_INVALID_GEOMETRY_ID)
      return {.016, .013, .012};
    const auto &f = tris[r.hit.primID];
    auto &a = v[f.v[0]], &b = v[f.v[1]], &c = v[f.v[2]];
    float s = r.hit.u, t = r.hit.v, l = 1 - s - t;
    auto &m = mat[int(a.mat)];
    float u = a.u * l + b.u * s + c.u * t, w = a.v * l + b.v * s + c.v * t;
    V col = texel(m, u, w, 0);
    col = col * col;
    V tn = texel(m, u, w, 3) * 2 - white;
    V n = (a.n * l + b.n * s + c.n * t).unit(),
      tang = (a.t * l + b.t * s + c.t * t).unit();
    V nn = (n * tn.z + tang * tn.x + tang.cross(n) * tn.y).unit();
    if (n.dot(d) > 0) {
      n = n * (-1);
      nn = nn * (-1);
    }
    V pos = p + d * r.ray.tfar + n * .026f;
    V key = V{-1.26f, .49f, 1}.unit();
    V fill = V{.49f, -.61f, 1}.unit();
    float diffuse = 0, spec = 0, ao = 0;
    float exponent = 6 + 110 * (1 - m.rough) * (1 - m.rough);
    float phase = 6.2831853f * seed;
    for (int i = 0; i < samples; i++) {
      float f = (i + .5f) / samples, angle = phase + i * 2.3999632f;
      V xz = V{cosf(angle), sinf(angle), 0} * sqrtf(f);
      V dir = (key + xz * .295f).unit();
      float ok = vis(pos, dir, 660);
      diffuse += ok * sat(nn.dot(dir));
      spec += ok * powf(sat(nn.dot((dir - d).unit())), exponent);
      ao += vis(pos, xz + V{0, 0, sqrtf(1 - f)}, 21.f);
    }
    ao /= samples;
    spec /= samples;
    diffuse /= samples;
    V skylight = V{.313, .347, .409} * (.36f + .64f * sat(nn.dot(fill))) *
                 (.32f + .68f * ao);
    V light = V{1.26, 1.118, .935} * diffuse + skylight;
    V gleam =
        mix(white * (.012f + .057f * (1 - m.rough)), col * 2.15f, m.metal);
    return col * light * (1 - .4f * m.metal) +
           gleam * (spec + m.metal * .4f * sat(nn.z) * ao);
  }
};
float encode(float x) { return sqrtf(sat(x)); }
} // namespace
extern "C" int render(const Vertex *v, int nv, const Face *f, int nf,
                      const Material *m, const unsigned char *atlas,
                      const V *cfg, int W, int H, int aa, int samples,
                      unsigned char *rgb) {
  static auto dev = rtcNewDevice("threads=4");
  if (!dev)
    return 1;
  auto scene = rtcNewScene(dev);
  World world{scene, v, f, m, atlas, samples};
  auto g = rtcNewGeometry(dev, RTC_GEOMETRY_TYPE_TRIANGLE);
  rtcSetSharedGeometryBuffer(g, RTC_BUFFER_TYPE_VERTEX, 0, RTC_FORMAT_FLOAT3, v,
                             0, sizeof(Vertex), nv);
  rtcSetSharedGeometryBuffer(g, RTC_BUFFER_TYPE_INDEX, 0, RTC_FORMAT_UINT3, f,
                             0, sizeof(Face), nf);
  rtcCommitGeometry(g);
  rtcAttachGeometry(scene, g);
  rtcReleaseGeometry(g);
  rtcCommitScene(scene);
  if (rtcGetDeviceError(dev) != RTC_ERROR_NONE) {
    rtcReleaseScene(scene);
    return 2;
  }
#pragma omp parallel for schedule(dynamic, 4)
  for (int y = 0; y < H; y++)
    for (int x = 0; x < W; x++) {
      V c{};
      for (int j = 0; j < aa; j++)
        for (int i = 0; i < aa; i++) {
          V d = (cfg[1] + cfg[2] * (x + (i + .5f) / aa - W * .5f) +
                 cfg[3] * (H * .5f - y - (j + .5f) / aa))
                    .unit();
          c = c +
              world.sample(cfg[0], d,
                           rnd((x * aa + i) * 16759u + (y * aa + j) * 196727u));
        }
      float u = (x + .5f) / W - .5f, v = (y + .5f) / H - .5f;
      c = c * ((1.05f - .363f * u * u - .307f * v * v) / (aa * aa));
      auto o = rgb + (x + y * W) * 3;
      o[0] = 255 * encode(c.x) + .5f;
      o[1] = 255 * encode(c.y) + .5f;
      o[2] = 255 * encode(c.z) + .5f;
    }
  rtcReleaseScene(scene);
  return 0;
}
