// Perspective scan conversion and analytic sky over ridgelines.
// All colour arguments here are display-referred 0..255.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>
using namespace std;
struct V {
  float x, y, z;
  V operator+(V b) const { return {x + b.x, y + b.y, z + b.z}; }
  V operator-(V b) const { return {x - b.x, y - b.y, z - b.z}; }
  V operator*(float v) const { return {x * v, y * v, z * v}; }
  float dot(V b) const { return x * b.x + y * b.y + z * b.z; }
  V cross(V b) const {
    return {y * b.z - z * b.y, z * b.x - x * b.z, x * b.y - y * b.x};
  }
  V normal() const { return *this * (1 / sqrtf(max(1e-15f, dot(*this)))); }
};
float sat(float u) { return clamp(u, 0.f, 1.f); }
float blend(float u) {
  u = sat(u);
  return (3 - 2 * u) * u * u;
}
template <class T> T ramp(T a, T b, float k) { return a + (b - a) * sat(k); }
float rand2(int x, int y) {
  uint32_t n = 0x79c17fefU * x + 0x976abc33U * y;
  n ^= n >> 17;
  n *= 0xed5ad4bbU;
  n ^= n >> 11;
  n *= 0xac4c1b51U;
  n ^= n >> 15;
  return n * (1.f / 4294967296.f);
}
float n2(float x, float y) {
  int a = floorf(x), b = floorf(y);
  float s = blend(x - a), t = blend(y - b);
  float c = rand2(a, b), d = rand2(a, b + 1);
  return (1 - t) * (c + s * (rand2(a + 1, b) - c)) +
         t * (d + s * (rand2(a + 1, b + 1) - d)) - .5f;
}
float cloud(float x, float y) {
  float p = n2(x, y) + .56f * n2(x * 2.1f + 6, y * 2.18f) +
            .30f * n2(x * 4.6f, y * 4.5f) + .16f * n2(x * 8, y * 10) +
            .1f * n2(x * 19, y * 22);
  return p;
}
struct Cel {
  V zen, haze, fog, peaks, disc, ray, key, sun;
  float rad, t, water;
  V sky(V dir, float h, int i, int j) const {
    float z = dir.z, angle = dir.x;
    float dx = angle - sun.x, dy = z - sun.z;
    float r = sqrtf(dx * dx + dy * dy);
    float w = angle * 15 - .11f * t;
    float ap = dir.y * .91f;
    float q = cloud(w * .35f, 10 * z + ap);
    float l = cloud(w * .71f, 35 * z + .98f * q + .2f * angle);
    float scud = .27f * blend(6 * (l - .16f)) + .32f * blend(4 * (q - .02f));
    V c = ramp(ramp(haze, fog, blend((z + .13f) * 5.f)), zen,
               blend((z - .01f) * 1.65f));
    c = ramp(c, peaks, scud * blend((z + .09f) * 4.8f));
    c = ramp(c, ray, .53f * expf(-4.4f * r) + max(.0f, l) * .36f);
    c = ramp(c, disc,
             (1 - .42f * blend(5 * (q + l - .19f))) * blend(600 * (rad - r)));
    for (int ix = 0; ix < 5; ix++) {
      float phase = ix * 5.37f;
      float a = angle * 2.0f + phase;
      float peak = cloud(a, ix + 3.2f) * .173f +
                   .048f * cloud(a * 7.17f, ix + 8) +
                   .008f * cloud(a * 37, ap + ix) + .0019f * n2(a * 356, ix);
      float top = (water ? .076f : .145f) - ix * (water ? .025f : .049f) +
                  peak * (water ? .49f : .82f);
      float fade = blend(540 * (top - z));
      if (fade > 0) {
        float texture = cloud(a * 18 + z * 12, 17 * z + ix);
        float close =
            (.30f + ix * .127f - .51f * sat((top - z) * 4) + texture * .092f);
        V ridge = ramp(haze, peaks, close);
        ridge = ramp(ridge, ray, expf(-6 * fabsf(dx)) * .35f);
        c = ramp(c, ridge, fade);
      }
    }
    if (water && z < 0 && h > 0) {
      float d = -h / z;
      float streak = n2(angle * d * 2.5f, d * 11.2f - 1.7f * t) +
                     .62f * n2(angle * d * 6, d * 21 + 1.6f * t) +
                     .6f * n2(12 * angle, d * 6 + 1.1f * t);
      float sm = n2(23 * angle, d * .62f + .41f * t);
      float light = blend(streak + sm * .6f + .47f);
      float g = expf(-6.f * fabsf(dx));
      V sea = ramp(peaks, fog, light * (.34f + .22f * g) + .48f * expf(12 * z));
      sea = ramp(sea, disc, blend((g + .44f * streak - .71f) * 4.3f));
      c = ramp(c, sea, blend(-z * 470));
    }
    return c;
  }
};
extern "C" void paint(int w, int h, const V *cam, const V *env, V *vert, int nv,
                      int (*tris)[3], V *color, int *tag, int count,
                      unsigned char *pix, int *ids) {
  V eye = cam[0], right = cam[1], up = cam[2], fw = cam[3];
  float lens = cam[4].x, px = cam[4].y, py = cam[4].z;
  Cel f = {env[0],   env[1],   env[2],          env[3],
           env[4],   env[5],   env[6].normal(), env[7].normal(),
           env[8].x, env[8].y, env[8].z};
  vector<float> depth(w * h, 1e6f);
  vector<V> canvas(w * h), scr(nv);
  for (int i = 0; i < nv; i++) {
    V v = vert[i] - eye;
    float z = v.dot(fw);
    scr[i] = {px + lens * v.dot(right) / z, py - lens * v.dot(up) / z, z};
  }
  for (int j = 0; j < count; j++) {
    int *k = tris[j];
    V a = scr[k[0]], b = scr[k[1]], c = scr[k[2]];
    if (min({a.z, b.z, c.z}) < .02f)
      continue;
    int x0 = max(0, int(ceilf(min({a.x, b.x, c.x})))),
        x1 = min(w - 1, int(max({a.x, b.x, c.x})));
    int y0 = max(0, int(ceilf(min({a.y, b.y, c.y})))),
        y1 = min(h - 1, int(max({a.y, b.y, c.y})));
    if (x1 < x0 || y1 < y0)
      continue;
    V ab = b - a, ac = c - a;
    float den = ab.x * ac.y - ac.x * ab.y;
    if (abs(den) < .0002f)
      continue;
    V p = vert[k[0]], n = (vert[k[1]] - p).cross(vert[k[2]] - p).normal();
    if (n.dot(fw) > 0)
      n = n * (-1);
    float light = sat(n.dot(f.key)), rim = powf(1 - fabsf(n.dot(fw)), 3.f);
    V dye = color[j];
    V ink = V{8, 13, 23} + dye * (.46f + .10f * max(0.f, n.z) +
                                  .36f * floorf(3 * light + .4f));
    ink = ramp(ink, f.ray, rim * .57f * light);
    if (tag[j] == 6)
      ink = dye;
    if (tag[j] == 7)
      ink = ramp(f.peaks, f.haze, color[j].x * .01f);
    if (tag[j] == 8)
      ink = ramp(f.peaks, f.haze, .12f + .31f * light);
    for (int y = y0; y <= y1; y++)
      for (int x = x0; x <= x1; x++) {
        float u = ((x - a.x) * ac.y - (y - a.y) * ac.x) / den,
              v = ((y - a.y) * ab.x - (x - a.x) * ab.y) / den;
        if (min(u, v) < -1e-5f || u + v > 1.00001f)
          continue;
        float d = 1 / ((1 - u - v) / a.z + u / b.z + v / c.z);
        int i = y * w + x;
        if (d >= depth[i])
          continue;
        depth[i] = d;
        canvas[i] = ink;
        ids[i] = tag[j];
      }
  }
#pragma omp parallel for num_threads(4) schedule(static)
  for (int y = 0; y < h; y++)
    for (int x = 0; x < w; x++) {
      int i = y * w + x;
      V dir = (fw * lens + right * (x - px) + up * (py - y)).normal();
      V value = ids[i] && !(f.water && eye.z + depth[i] * dir.z < 0)
                    ? canvas[i]
                    : f.sky(dir, eye.z, x, y);
      float sx = (x - .5f * w) / w, sy = (y - .5f * h) / h;
      float grain =
          (rand2(x, y) - .5f) * 12 +
          (n2(.32f * x, .36f * y) + .33f * n2(.091f * x, .061f * y)) * 8;
      value = value * (1 - .33f * (sx * sx + sy * sy)) + V{grain, grain, grain};
      pix[3 * i] = clamp(value.x, .0f, 255.f);
      pix[3 * i + 1] = clamp(value.y, .0f, 255.f);
      pix[3 * i + 2] = clamp(value.z, .0f, 255.f);
    }
}
