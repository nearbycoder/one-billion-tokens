#ifndef OBT_PILE_INCLUDED
#define OBT_PILE_INCLUDED
// One arcade token instance packed into integer seed (survives exact in float mantissa up to 24 bits):
// bits 0-2: tier (0..5), bit 3: jackpot gold/fever vein, bits 4-9: scale (0..63), bits 10-21: per-token random hash
float3 QRot(float4 q, float3 v) { return v + 2.0 * cross(q.xyz, cross(q.xyz, v) + q.w * v); }
float4 QMul(float4 a, float4 b) { return float4(a.w * b.xyz + b.w * a.xyz + cross(a.xyz, b.xyz), a.w * b.w - dot(a.xyz, b.xyz)); }
float4 QAxis(float3 ax, float an) { float s, c; sincos(an * 0.5, s, c); return float4(ax * s, c); }
float4 QUp(float3 n) { float3 h = normalize(n + float3(0, 1.0001, 0)); return float4(cross(float3(0, 1, 0), h), dot(float3(0, 1, 0), h)); }
uint CHash(uint x) { x ^= x >> 16; x *= 0x7feb352du; x ^= x >> 15; x *= 0x846ca68bu; x ^= x >> 16; return x; }
float H01(inout uint s) { s = CHash(s + 0x9e3779b9u); return (s & 0xffffffu) / 16777216.0; }
#endif
