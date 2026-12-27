// Stereo additive orchestra. No recorded samples. All times in seconds.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <vector>
using namespace std;
namespace {
constexpr int sr = 48000, N = 2048;
constexpr float tau = 6.28318530718f;
constexpr double turn = 4294967296.0;
inline float sq(float x) { return x * x; }
inline float smooth(float x) {
  x = clamp(x, 0.f, 1.f);
  return x * x * (3.f - 2.f * x);
}
struct Noise {
  uint32_t s;
  float next() {
    s ^= s << 13;
    s ^= s >> 17;
    s ^= s << 5;
    return (s >> 8) * 1.192092896e-7f - 1;
  }
  float uniform() { return .5f * next() + .5f; }
};
struct Note {
  int offset, gate, kind;
  float key, volume, pan, accent;
  uint32_t seed;
};
struct Stereo {
  float l, r;
};
Stereo balance(float v, float p) {
  float a = (clamp(p, -1.f, 1.f) + 1) * tau * .0625f;
  return {cosf(a) * v, sinf(a) * v};
}
using Table = array<float, N + 1>;
Table sine = []() {
  Table t{};
  for (int i = 0; i < N; i++)
    t[i] = sinf(tau * i / N);
  t[N] = t.front();
  return t;
}();
inline float read(const Table &f, uint32_t phase) {
  int i = phase >> 21;
  float k = (phase & 2097151) * 4.76837158e-7f;
  return f[i] + (f[i + 1] - f[i]) * k;
}
uint32_t increment(float f) { return uint32_t(turn * f / sr); }
float resonance(float f, float centre, float width) {
  float d = (f - centre) / width;
  return 1 / (1 + d * d);
}
// One complete period, normalized by the sum of squared partial amplitudes. Formants are fixed in Hz.
void synth_table(Table &a, Table &b, int kind, float f, Noise &rand, bool plain) {
  float shift = 1 + rand.next() * .043f, energy = 0;
  int top = min(49, int(13700 / f));
  for (int j = 1; j <= top; j++) {
    float hz = j * f * shift, amp = 0;
    switch (kind) {
    case 0:
    case 1: {
      float u = kind == 0 ? hz : hz * 1.24f;
      float body = .51f + 1.18f * resonance(u, 435, 129) + .81f * resonance(u, 677, 121) +
                   .64f * resonance(u, 1100, 230) + 1.15f * resonance(u, 2570, 512);
      amp = body * powf(j, kind ? .99f * -1 : -.91f) * (.73f + .27f * cosf(1.57f + .89f * j)) /
            (1 + sq(hz / 4900));
      if (j == 1)
        amp += .24f;
      break;
    }
    case 3: {
      float formant = 1.22f * resonance(hz, 737, 107) + .72f * resonance(hz, 1192, 132) +
                      .49f * resonance(hz, 2720, 211) + .17f * resonance(hz, 3374, 187);
      amp = (.064f + formant) * powf(j, -.52f) / (1 + sq(hz / 4810));
      if (j == 1)
        amp += .19f;
      break;
    }
    case 4: {
      float air = 1 + .69f * resonance(hz, 1810, 430);
      amp = air *
            (j == 1 ? 1.f : (j == 2 ? .147f : (j == 3 ? .069f : .068f * powf(.587f, j - 4))));
      break;
    }
    }
    amp *= .91f + .16f * rand.uniform();
    if (plain)
      amp = (j == 1 ? 1.f : (j == 2 ? .29f : .0f));
    energy += sq(amp);
    int phase = int(rand.uniform() * N);
    float soft = 1 / (1 + .92f * sq(hz / (kind == 3 ? 1700 : 1250)));
    for (int i = 0; i < N; i++) {
      float h = amp * sine[(i * j + phase) & (N - 1)];
      a[i] += h * soft;
      b[i] += h * (1 - soft);
    }
  }
  float gain = 1 / sqrtf(max(energy, .00001f));
  for (int i = 0; i < N; i++) {
    a[i] *= gain;
    b[i] *= gain;
  }
  a[N] = a[0];
  b[N] = b[0];
}
void sustain(Stereo *out, int total, Note ev, float hz, bool plain) {
  int count = plain ? 1 : (ev.kind == 3 ? 7 : (ev.kind == 0 ? 4 : ev.kind == 1 ? 3 : 1));
  Noise r{ev.seed};
  float duration = ev.gate / float(sr);
  float attack = ev.kind == 3 ? .36f : (ev.kind == 4 ? .068f : ev.kind == 1 ? .25f : .178f);
  attack = min(duration * .39f, attack * (.75f + .49f * r.uniform()) * ev.accent);
  float release = min(duration * .68f, .219f + .81f * attack);
  if (plain) {
    attack = .023f;
    release = .049f;
  }
  for (int player = 0; player < count; player++) {
    Table a{}, b{};
    float width = ev.kind == 3 ? .41f : .24f;
    float chair = (player + .5f) * 2 / count - 1.f;
    float f = hz * (1 + (plain ? 0 : (.0047f * chair + .00186f * r.next())));
    int offset = max(0, ev.offset + int((plain ? 0 : sr * .041f) * r.uniform()));
    Stereo gain = balance(ev.volume / sqrtf(count), ev.pan + width * chair);
    float attack_inv = 1 / (attack * (.88f + .25f * r.uniform()) * sr);
    float tail = 1 / (release * sr);
    synth_table(a, b, ev.kind, f, r, plain);
    uint32_t base = increment(f), ph = uint32_t(r.uniform() * 4294967040.f);
    uint32_t rate = increment(4.73f + r.next() * .52f + .58f * r.uniform());
    uint32_t vibrato = uint32_t(r.uniform() * 4294967040.f);
    float amount = plain ? 0
                         : (ev.kind == 4   ? .00254f
                            : ev.kind == 3 ? .00512f
                                           : .00403f) *
                               (.58f + .55f * r.uniform());
    float breath = ev.kind == 4 ? .122f : (ev.kind == 3 ? .027f : .041f);
    float bow = ev.kind == 4 ? .028f : .012f;
    int n = min(total - offset, ev.gate + int(.93f * release * sr));
    float low = 0, wide = 0, slide = (plain ? 0.f : (r.next() * .0057f - .0047f)),
          roll = r.next(), target = r.next();
    int period = sr / 6 + int(r.next() * 840);
    float phase = r.uniform() * tau;
    for (int i = 0; i < n; i++) {
      if (i % period == 0) {
        roll = target;
        target = r.next();
      }
      float motion = roll + (target - roll) * smooth((i % period) / float(period));
      float vib = read(sine, vibrato);
      float swell = smooth(i * attack_inv) * smooth((n - i - 1) * tail);
      float onset = smooth(i * attack_inv * .6f);
      float deviation = plain ? 0 : amount * onset * vib + .00172f * motion + slide;
      slide *= .99927f;
      ph += uint32_t(double(base) * (1 + deviation));
      vibrato += uint32_t(double(rate) * (1 + .036f * motion));
      float pressure = .75f + .25f * sinf(phase + 3.7f * i / n) + .136f * motion;
      float high = read(b, ph);
      float tone = read(a, ph) + high * (plain ? 1 : (.28f + .5f * pressure + .105f * onset));
      float white = r.next();
      low += .063f * (white - low);
      wide += .475f * (white - wide);
      float edge = (wide - low) * (breath + bow * (1 - onset)) * (.91f + .32f * high);
      float v =
          swell * (plain ? tone : (tone * (.761f + .26f * pressure + vib * .043f) + edge));
      out[offset + i].l += gain.l * v;
      out[offset + i].r += gain.r * v;
    }
  }
}
// Stiff string with two lengths of decay and partial cancellation at the finger.
void pluck(Stereo *out, int total, Note ev, float hz, bool plain) {
  int n = min(total - ev.offset, ev.gate + sr * 2);
  if (n <= 0)
    return;
  Noise rand{ev.seed};
  auto gain = balance(ev.volume, ev.pan);
  float point = .139f + .148f * rand.uniform();
  float decay = (1.41f + rand.uniform() * .44f) * powf(300.f / hz, .38f);
  float stiffness = .000032f + .000089f * rand.uniform();
  vector<float> x(n, 0);
  for (int j = 1; j <= min(16, int(14200 / hz)); j++) {
    float f = hz * j * sqrtf(1 + stiffness * (j * j - 1));
    float amp = powf(j, -1.38f) * sinf(tau * .5f * point * j) / sinf(.5f * tau * point);
    if (plain) {
      if (j > 2)
        break;
      amp = 1.f / j;
    }
    float damp = expf(-(1 + (.165f * j + .014f * j * j)) / (sr * decay));
    uint32_t phase = uint32_t(rand.uniform() * 4294967040.f), step = increment(f);
    for (int i = 0; i < n && abs(amp) > .00003f; i++) {
      x[i] += amp * (read(sine, phase) +
                     .203f * read(sine, phase + uint32_t(uint64_t(i) * (step / 741))));
      phase += step;
      amp *= damp;
    }
  }
  float ring = 0;
  for (int i = 0; i < n; i++) {
    ring += .13f * (rand.next() - ring);
    float v = (x[i] + .17f * ring * max(0.f, 1 - i / 1960.f)) * smooth(i / (sr * .006f)) *
              smooth((n - i - 1) / float(sr * .42f));
    out[i + ev.offset].l += v * gain.l;
    out[i + ev.offset].r += v * gain.r;
  }
}
void drum(Stereo *out, int total, Note ev, float hz) {
  Noise rand{ev.seed};
  auto gain = balance(ev.volume, ev.pan);
  int n = min(total - ev.offset, 2 * sr);
  uint32_t ph[5] = {};
  float mode[] = {1, 1.591f, 2.098f, 2.347f, 3.21f};
  float amp[] = {1, .52f, .31f, .174f, .163f};
  float drift = .57f, hand = 1, noise = 0;
  for (int i = 0; i < n; i++) {
    float tone = 0;
    for (int j = 0; j < 5; j++) {
      ph[j] += increment(hz * mode[j] * (1 + drift));
      tone += amp[j] * read(sine, ph[j]);
      amp[j] *= 1 - (2.89f + j * 2.34f) / sr;
    }
    noise += .088f * (rand.next() - noise);
    float v = (tone + hand * noise * .79f) * smooth(i / 610.f) * smooth((n - i - 1) / 7563.f);
    drift *= .99936f;
    hand *= .99915f;
    out[ev.offset + i].l += gain.l * v;
    out[ev.offset + i].r += gain.r * v;
  }
}
struct Chamber {
  const array<int, 8> delay{2333, 2671, 3079, 3559, 3911, 4337, 4817, 5501};
  vector<float> buffers[8];
  float damp[8]{}, loss[8]{};
  Chamber(float rt) {
    for (int i = 0; i < 8; i++) {
      buffers[i].resize(delay[i]);
      loss[i] = powf(10, -3 * delay[i] / (sr * rt));
    }
  }
  void process(Stereo *out, int n, float amount) {
    int index[8] = {};
    float slow_l = 0, slow_r = 0;
    for (int j = 0; j < n; j++) {
      float sum = 0, l = 0, r = 0;
      for (int i = 0; i < 8; i++) {
        float a = buffers[i][index[i]];
        damp[i] += .57f * (a - damp[i]);
        sum += damp[i];
        l += a * ((i & 2) ? 1 : -1);
        r += a * ((i & 4) ? 1 : -1);
      }
      float in[2] = {out[j].l, out[j].r};
      for (int i = 0; i < 8; i++) {
        buffers[i][index[i]] = (damp[i] - .25f * sum) * loss[i] +
                               in[i & 1] * ((i == 0 || i == 3 || i == 4) ? -.46f : .46f);
        if (++index[i] == delay[i])
          index[i] = 0;
      }
      slow_l += .004f * (in[0] + amount * l - slow_l);
      slow_r += .004f * (in[1] + amount * r - slow_r);
      out[j].l = in[0] + amount * l - slow_l;
      out[j].r = in[1] + amount * r - slow_r;
    }
  }
};
} // namespace
extern "C" int perform(Stereo *out, int n, const Note *events, int m, float rt, float wet,
                       int plain) {
  for (int i = 0; i < m; i++) {
    Note ev = events[i];
    if (ev.offset < 0 || ev.offset >= n || ev.gate <= 0 || ev.kind < 0 || ev.kind > 5 ||
        !(ev.key >= 22 && ev.key <= 96))
      return 1;
    float hz = 440 * exp2f((ev.key - 69) / 12);
    if (ev.kind == 2)
      pluck(out, n, ev, hz, plain);
    else if (ev.kind == 5)
      drum(out, n, ev, hz);
    else
      sustain(out, n, ev, hz, plain);
  }
  Chamber(rt).process(out, n, wet);
  return 0;
}
