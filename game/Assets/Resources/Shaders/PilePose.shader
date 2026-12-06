Shader "Hidden/OBT/PilePose"
{
    SubShader
    {
        Cull Off ZWrite Off ZTest Always
        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "../../Shaders/OBTPile.hlsl"
        TEXTURE2D_FLOAT(_Height);
        TEXTURE2D_FLOAT(_CoinPos);
        TEXTURE2D_FLOAT(_CoinRot);
        float4 _Gold[32];
        int _GoldCount;
        float _AllGold;
        static const float CELL = 0.25, HALF = 32.0, TOKEN_T = 0.052;

        float4 V(float3 p : POSITION) : SV_POSITION { return float4(p.xy, 0, 1); }
        float4 Cell(int2 c) { return LOAD_TEXTURE2D_LOD(_Height, clamp(c, 0, 255), 0); }

        // Neighbour height for normals: ignore empty cells and structural cliffs (stairs, terrace lips)
        float Near(int2 c, float h0)
        {
            float4 nb = Cell(c);
            return (nb.z < 1.0 || abs(nb.x - h0) > 0.9) ? h0 : nb.x;
        }
        ENDHLSL

        Pass // 0: place every pre-settled token of the deposition layout onto the live dig heightfield
        {
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            struct Out { float4 pos : SV_Target0; float4 rot : SV_Target1; };

            Out F(float4 sp : SV_POSITION)
            {
                Out o;
                o.pos = float4(0, 0, 0, -1);
                o.rot = float4(0, 0, 0, 1);
                int2 t = int2(floor(sp.xy));
                float4 b = LOAD_TEXTURE2D_LOD(_CoinPos, t, 0);
                if (b.w < 0.0) return o;

                float2 xz = b.xz;
                float2 g = (xz + HALF) / CELL - 0.5;
                int2 c0 = int2(floor(g));
                float2 f = g - c0;
                int2 cc = int2(floor((xz + HALF) / CELL));
                float4 me = Cell(cc);
                if (me.z < 1.0) return o;
                float depth = me.x - me.y;

                // Smooth bilinear surface height under the token (cliff-aware)
                float h00 = Near(c0, me.x), h10 = Near(c0 + int2(1, 0), me.x);
                float h01 = Near(c0 + int2(0, 1), me.x), h11 = Near(c0 + int2(1, 1), me.x);
                float h = lerp(lerp(h00, h10, f.x), lerp(h01, h11, f.x), f.y);

                // Thin layers near the floor only keep their top-most tokens
                float rel = b.y;
                if (rel < -depth + TOKEN_T * 0.35) return o;

                // Surface normal over roughly one token footprint
                float hL = Near(cc + int2(-1, 0), me.x), hR = Near(cc + int2(1, 0), me.x);
                float hD = Near(cc + int2(0, -1), me.x), hU = Near(cc + int2(0, 1), me.x);
                float3 n = normalize(float3(hL - hR, CELL * 2.0, hD - hU));
                // Very thin coverage lies flat on the structural floor
                n = normalize(lerp(float3(0, 1, 0), n, saturate(depth / 0.12)));
                // On steep crater walls tokens settle level, so the wall reads as stacked tokens, not shingles
                float3 na = normalize(lerp(n, float3(0, 1, 0), smoothstep(0.82, 0.5, n.y) * 0.8));

                // Re-spin a token whenever its cell is dug so the surface visibly churns
                uint seed = CHash((uint)t.x * 7919u + (uint)t.y * 104729u + 17u);
                uint gen = (uint)me.w;
                float spin = (float)gen * 2.39996;
                float4 q = QMul(QUp(na), QMul(LOAD_TEXTURE2D_LOD(_CoinRot, t, 0), QAxis(float3(0, 1, 0), spin)));

                float3 pos = float3(xz.x, h, xz.y) + n * rel;
                pos.y = max(pos.y, me.y + TOKEN_T * 0.5);

                uint ls = CHash(seed ^ (gen * 40503u));
                float gj = H01(ls) * 0.45;
                bool gold = _AllGold > 0.5;
                for (int j = 0; j < 32; j++)
                {
                    if (j >= _GoldCount) break;
                    float3 gd = pos - _Gold[j].xyz;
                    gd.y *= 1.5;
                    if (dot(gd, gd) < _Gold[j].w * _Gold[j].w * (0.65 + gj)) gold = true;
                }
                // Six token alloys, one per pusher shelf (= VaultLayout.TierAt)
                uint tier = (uint)(step(-22.0, pos.z) + step(-12.0, pos.z) + step(-2.0, pos.z) + step(8.0, pos.z) + step(18.0, pos.z));
                uint size = (uint)(H01(ls) * 63.0);
                o.pos = float4(pos, (float)(tier | (gold ? 8u : 0u) | (size << 4) | ((seed & 0xfffu) << 10)));
                o.rot = q;
                return o;
            }
            ENDHLSL
        }

        Pass // 1: r=surfaceH, g=duneAO, b=hasTokens, a=sunlight
        {
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            float3 _SunDir;
            float Smooth(float2 c)
            {
                c = clamp(c, 0, 254.9);
                float2 i = floor(c), f = c - i;
                return lerp(lerp(Cell(int2(i)).x, Cell(int2(i) + int2(1, 0)).x, f.x),
                            lerp(Cell(int2(i) + int2(0, 1)).x, Cell(int2(i) + int2(1, 1)).x, f.x), f.y);
            }
            float4 F(float4 sp : SV_POSITION) : SV_Target
            {
                float2 id = floor(sp.xy);
                float4 me = Cell(int2(id));
                float h = me.x, occ = 0.0;
                for (int d = 0; d < 12; d++)
                {
                    float a = d * 0.5235988, peak = 0.0;
                    float2 dir = float2(cos(a), sin(a));
                    for (int r = 1; r <= 7; r++)
                    {
                        float k = r * r * 0.45;
                        float4 nb = Cell(int2(id + dir * k));
                        peak = max(peak, (nb.x - h) / (k * CELL));
                    }
                    occ += peak / sqrt(1.0 + peak * peak);
                }
                float ao = saturate(1.0 - occ / 12.0 * 1.40);
                float sun = 1.0;
                float sl = length(_SunDir.xz);
                if (sl > 0.001)
                {
                    float2 sd = _SunDir.xz / sl;
                    float slope = _SunDir.y / sl;
                    for (int s = 1; s <= 16; s++)
                    {
                        float d = s * (0.4 + s * 0.16);
                        float over = Smooth(id + sd * d) - (h + d * CELL * slope);
                        sun = min(sun, smoothstep(0.18, -0.05, over));
                    }
                }
                return float4(h, ao, me.z > 0.0 ? 1.0 : 0.0, sun);
            }
            ENDHLSL
        }
    }
}
