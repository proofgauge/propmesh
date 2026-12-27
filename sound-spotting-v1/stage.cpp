#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <embree4/rtcore.h>
using std::sqrt;
struct V {
  float x, y, z;
  V operator+(V b) const { return {x + b.x, y + b.y, z + b.z}; }
  V operator-(V b) const { return {x - b.x, y - b.y, z - b.z}; }
  V operator*(float t) const { return {x * t, y * t, z * t}; }
  V operator*(V b) const { return {x * b.x, y * b.y, z * b.z}; }
  V cross(V b) const {
    return {y * b.z - z * b.y, z * b.x - x * b.z, x * b.y - y * b.x};
  }
  float dot(V b) const { return x * b.x + y * b.y + z * b.z; }
  V unit() const {
    return (*this) * (1.f / sqrt(std::max(1.e-14f, dot(*this))));
  }
};
struct Vert {
  V p, n, rgb, rest;
  float mode;
};
static_assert(sizeof(Vert) == 52);
struct Tri {
  int a, b, c;
};
float sat(float x) { return std::clamp(x, 0.f, 1.f); }
float lerp(float a, float b, float t) { return a + t * (b - a); }
float fade(float x) { return x * x * (3 - 2 * x); }
unsigned mix(unsigned x) {
  x ^= x >> 16;
  x *= 0x7feb352d;
  x ^= x >> 15;
  x *= 0x846ca68b;
  x ^= x >> 16;
  return x;
}
float rnd(unsigned i) { return (mix(i) >> 8) * 5.96046448e-8f; }
float noise(V p) {
  int x = floorf(p.x), y = floorf(p.y), z = floorf(p.z);
  float u = fade(p.x - x), v = fade(p.y - y), w = fade(p.z - z);
  unsigned X = 31231u, Y = 1319u, Z = 5242883u, h = x * X + y * Y + z * Z;
  auto line = [&](unsigned a) { return lerp(rnd(a), rnd(a + X), u); };
  return lerp(lerp(line(h), line(h + Y), v),
              lerp(line(h + Z), line(h + Y + Z), v), w) -
         .5f;
}
RTCRay cast(V p, V d, float length) {
  RTCRay r = {};
  r.org_x = p.x;
  r.org_y = p.y;
  r.org_z = p.z;
  r.dir_x = d.x;
  r.dir_y = d.y;
  r.dir_z = d.z;
  r.tnear = .00032f;
  r.tfar = length;
  r.mask = ~0u;
  return r;
}
bool occluded(RTCScene s, V p, V d, float l) {
  RTCRay r = cast(p, d, l);
  rtcOccluded1(s, &r);
  return r.tfar < 0;
}
V sample(RTCScene scene, const Vert *verts, const Tri *index, V o, V d,
         unsigned seed, int stage) {
  RTCRayHit h = {};
  h.ray = cast(o, d, 100);
  h.hit.geomID = RTC_INVALID_GEOMETRY_ID;
  rtcIntersect1(scene, &h);
  const V Y{0, 1, 0}, white{1, 1, 1};
  bool garden = stage == 3;
  if (h.hit.geomID == RTC_INVALID_GEOMETRY_ID)
    return garden ? V{.71f, 1.088f, 1.29f} : V{.004f, .006f, .013f};
  Tri f = index[h.hit.primID];
  auto &a = verts[f.a], &b = verts[f.b], &c = verts[f.c];
  float u = h.hit.u, v = h.hit.v, w = 1 - u - v;
  V p = o + d * h.ray.tfar, n = (a.n * w + b.n * u + c.n * v).unit();
  V local = a.rest * w + b.rest * u + c.rest * v;
  V base = a.rgb;
  int mode = (int)a.mode;
  if (n.dot(d) > 0)
    n = n * (-1);
  if (mode == 4)
    return base * 3.8f;
  float g = noise(local * 8), q = noise(local * 103),
        tooth = noise(local * 498);
  float m = .23f * g + .24f * q + .19f * tooth;
  if (mode == 1) {
    m = .26f * noise(local * V{3, 155, 95}) +
        .23f * noise(local * V{7, 342, 205}) + .12f * q + .164f * g +
        .09f * sinf(400 * local.y + 158 * local.z + 12 * g + 1.2f * q);
  } else if (mode == 2) {
    m = .32f * g + .34f * q + .19f * tooth;
    if (g + .3f * q < -.358f)
      base = base * .47f + V{.018f, .056f, .048f};
  } else if (mode == 3) {
    m = .13f * g + .09f * tooth + .035f * sinf(local.y * 928 + g * 4);
  } else if (mode == 0) {
    m += .15f * noise(local * 36) + .24f * tooth;
  }
  base = base * (1 + m);
  V L = stage == 0   ? V{-.65f, .532f, .288f}
        : stage == 1 ? V{-.88f, .878f, .63f}
        : stage == 2 ? V{-.87f, .621f, .54f}
                     : V{-.584f, .771f, .478f};
  L = L.unit();
  V key = garden       ? V{1.56f, 1.36f, .88f}
          : stage == 0 ? V{1.79f, 1.12f, .536f}
                       : V{1.83f, 1.37f, .956f};
  V fill = garden       ? V{.276f, .404f, .495f}
           : stage == 0 ? V{.122f, .184f, .244f}
                        : V{.29f, .266f, .25f};
  V start = p + n * .00041f;
  float nd = sat(L.dot(n));
  float direct = nd;
  if (nd > 0 && occluded(scene, start, L, 12))
    direct = 0;
  float ambience = .23f;
  // Cosine-weighted, fixed low-discrepancy directions for contact shadows.
  V t = n.cross(fabsf(n.y) < .9f ? Y : V{1, 0, 0}).unit(), b0 = n.cross(t);
  float phi = 6.2831853f * rnd(seed);
  for (int k = 0; k < 3; k++) {
    float a0 = phi + 2.39996f * k, rr = (k + .42f) * .3333333f;
    V R = n * sqrt(1 - rr) + (t * cosf(a0) + b0 * sinf(a0)) * sqrt(rr);
    if (!occluded(scene, start, R, k == 2 ? .093f : .304f))
      ambience += .25666667f;
  }
  float ceiling = .765f + .235f * n.y;
  V color = base * (fill * (ambience * ceiling) + key * direct);
  V r = d - n * (2 * n.dot(d));
  float exponent = mode == 2 ? 47 : mode == 3 ? 58 : mode == 1 ? 30 : 11;
  float metal = mode == 2 ? 1.f : 0.f;
  float spec = mode == 2 ? .685f : mode == 3 ? .17f : mode == 1 ? .052f : .027f;
  float sun = powf(sat(r.dot(L)), exponent) * (direct > 0 ? 1 : 0);
  float sky = powf(sat(r.dot(V{.712f, .532f, -.458f})), exponent * .32f);
  float fresnel = powf(sat(1 + d.dot(n)), 4);
  V polish = white * (1 - metal) + base * metal * 1.75f;
  color = color + polish *
                      (key * sun + V{.722f, .887f, 1.17f} * (sky * ambience)) *
                      (spec * (1 + m * .46f));
  color = color + V{.84f, .894f, 1.07f} *
                      (fresnel * ambience * (mode == 2 ? .44f : .078f));
  if (mode == 2) {
    float panel = sat(10 * (.21f - fabsf(r.x + .33f))) * sat(8 * (r.y + .18f));
    color = color + base * ((.093f + 1.43f * panel) * ambience);
  }
  if (mode == 5)
    color = color + base * (.19f * (1 + g));
  if (stage == 0) {
    V flame = V{.13f, .216f, .169f} - p;
    float len = sqrt(flame.dot(flame));
    color =
        color + base * V{1, .435f, .123f} *
                    (sat(n.dot(flame.unit())) * .093f / (.039f + len * len));
  }
  return color;
}
unsigned char channel(float x) {
  float a = std::max(0.f, x);
  // Display curve with a gentle shoulder.
  a = (a * (1.88f * a + .24f)) / (a * (1.91f * a + .77f) + .176f);
  return (unsigned char)(255 * sqrt(sat(a)) + .5f);
}
extern "C" int picture(const Vert *vertices, int n, const Tri *index, int nf,
                       const V *camera, float fov, int stage, int width,
                       int height, int aa, unsigned char *rgb) {
  static RTCDevice device = rtcNewDevice("threads=4");
  if (!device)
    return 1;
  RTCScene scene = rtcNewScene(device);
  RTCGeometry mesh = rtcNewGeometry(device, RTC_GEOMETRY_TYPE_TRIANGLE);
  rtcSetSharedGeometryBuffer(mesh, RTC_BUFFER_TYPE_VERTEX, 0, RTC_FORMAT_FLOAT3,
                             vertices, 0, sizeof(Vert), n);
  rtcSetSharedGeometryBuffer(mesh, RTC_BUFFER_TYPE_INDEX, 0, RTC_FORMAT_UINT3,
                             index, 0, sizeof(Tri), nf);
  rtcCommitGeometry(mesh);
  rtcAttachGeometry(scene, mesh);
  rtcReleaseGeometry(mesh);
  rtcCommitScene(scene);
  V o = camera[0], aim = (camera[1] - o).unit(),
    right = aim.cross({0, 1, 0}).unit(), up = right.cross(aim);
  float pitch = 2 * tanf(fov * .00872664626f) / width;
#pragma omp parallel for schedule(dynamic, 4) num_threads(4)
  for (int y = 0; y < height; y++)
    for (int x = 0; x < width; x++) {
      V color{};
      for (int j = 0; j < aa; j++) {
        float sx = aa == 1 ? .5f : (float(j) + .5f) / aa,
              sy =
                  aa == 1 ? .5f : fmodf(.0625f + sx * .618034f + j * .37f, 1.f);
        V d = (aim + right * (pitch * (x + sx - width * .5f)) +
               up * (pitch * (height * .5f - y - sy)))
                  .unit();
        color = color + sample(scene, vertices, index, o, d,
                               (y * width + x) * aa + j, stage);
      }
      float u = (x - .5f * width) / width, v = (y - .5f * height) / width;
      color = color * ((1 - .81f * (u * u + v * v)) / aa);
      auto out = rgb + 3 * (y * width + x);
      out[0] = channel(color.x);
      out[1] = channel(color.y);
      out[2] = channel(color.z);
    }
  rtcReleaseScene(scene);
  return rtcGetDeviceError(device);
}
