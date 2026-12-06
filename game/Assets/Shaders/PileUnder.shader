Shader "OBT/PileUnder"
{
    Properties
    {
        [NoScaleOffset] _BedTex("Packed Tokens Bed (unused)", 2D) = "white" {}
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry+10" }
        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "OBTPile.hlsl"
        TEXTURE2D_FLOAT(_PileHeight);
        TEXTURE2D_FLOAT(_PileAO);
        float _OBT_AllGold;
        struct Vy { float4 cs : SV_POSITION; float3 ws : TEXCOORD0; float3 n : TEXCOORD1; float2 d : TEXCOORD2; };

        float4 Cell(int2 c) { return LOAD_TEXTURE2D_LOD(_PileHeight, clamp(c, 0, 255), 0); }
        Vy Vt(float3 p)
        {
            // Grid corner c sits between cells c-1 and c. Filter a 4x4 cell block (weights 1,3,3,1) so steep
            // dig walls become smooth slopes instead of a sawtooth of 25 cm columns.
            int2 c = int2(round((p.xz + 32.0) / 0.25));
            const float W[4] = { 1.0, 3.0, 3.0, 1.0 };
            float4 a[16];
            float hs = 0, hw = 0;
            [unroll] for (int k = 0; k < 16; k++)
            {
                a[k] = Cell(c + int2((k & 3) - 2, (k >> 2) - 2));
                float w = W[k & 3] * W[k >> 2];
                if (a[k].z > 0.5) { hs += a[k].x * w; hw += w; }
            }
            // Empty cells standing above the tokens (pins, bumpers, ramps, pusher tops) don't pull the bed up the
            // structure; empty cells below (a dug-out deck) still pull the crater walls down to it.
            float hav = hw > 0 ? hs / hw : a[10].x;
            float h = 0, gx = 0, gz = 0, wsum = 0, cnt = 0, depth = 0;
            [unroll] for (int j = 0; j < 4; j++)
            [unroll] for (int i = 0; i < 4; i++)
            {
                float4 ac = a[j * 4 + i];
                float v = ac.z > 0.5 ? ac.x : min(ac.x, hav);
                float w = W[i] * W[j];
                h += v * w; wsum += w;
                gx += v * W[j] * (i < 2 ? -1.0 : 1.0);
                gz += v * W[i] * (j < 2 ? -1.0 : 1.0);
                if (i >= 1 && i <= 2 && j >= 1 && j <= 2) { cnt = max(cnt, ac.z); depth = max(depth, ac.x - ac.y); }
            }
            h /= wsum;
            // gx/gz are differences of 2-cell-wide halves (centres 0.5 m apart), weighted by 8
            float3 n = normalize(float3(-gx / 8.0, 1.0, -gz / 8.0));
            Vy o;
            // Sits under the top token layer; reads as deeper tokens through gaps and as stacked walls in craters
            o.ws = float3(p.x, h, p.z) - n * 0.07;
            o.n = n;
            o.d = float2(cnt, depth);
            o.cs = TransformWorldToHClip(o.ws);
            return o;
        }
        ENDHLSL

        Pass
        {
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #include "OBTLighting.hlsl"
            Vy V(float3 p : POSITION) { return Vt(p); }

            static const half3 TINT[6] = {
                half3(1.00, 0.66, 0.14), half3(0.94, 0.45, 0.22), half3(0.70, 0.74, 0.80),
                half3(1.00, 0.76, 0.18), half3(0.30, 0.60, 0.98), half3(0.70, 0.50, 0.64)
            };

            // Top-facing bed: jittered discs seen through gaps between the instanced tokens
            void Bed(float2 xz, out half3 nrm, out half shade)
            {
                float2 g = xz / 0.34;
                float2 i0 = floor(g);
                float best = 1e3; float2 bc = 0; uint bs = 0u;
                for (int y = -1; y <= 1; y++)
                for (int x = -1; x <= 1; x++)
                {
                    float2 id = i0 + float2(x, y);
                    uint s = CHash((uint)(id.x + 4096.0) * 73856093u ^ (uint)(id.y + 4096.0) * 19349663u);
                    float2 c = id + float2(H01(s), H01(s));
                    float d = length(g - c);
                    if (d < best) { best = d; bc = g - c; bs = s; }
                }
                float r = best / 0.64;
                half rim = smoothstep(0.78, 0.86, r) * smoothstep(1.0, 0.92, r);
                half2 tilt = half2(H01(bs) - 0.5, H01(bs) - 0.5) * 0.5;
                half2 slope = tilt + (r > 0.8 ? bc / max(best, 1e-3) * (r - 0.8) * 2.0 : 0);
                nrm = normalize(half3(-slope.x, 1.0, -slope.y));
                shade = (r < 1.0 ? lerp(0.85, 1.05, H01(bs)) * (1.0 - rim * 0.25) : 0.35);
            }

            // Steep faces: horizontal courses of stacked token edges, faded out before they can alias
            void Stack(float3 ws, half3 n, out half3 nrm, out half shade)
            {
                half2 h = normalize(n.xz + 1e-4);
                float u = dot(ws.xz, float2(-h.y, h.x));
                float rowF = ws.y / 0.052;
                float row = floor(rowF);
                uint s = CHash((uint)(row + 4096.0) * 2654435761u);
                float cu = (u + H01(s) * 0.44) / 0.44;
                float k = frac(cu) * 2.0 - 1.0;
                float v = frac(rowF);
                float aa = saturate(1.0 - fwidth(rowF) * 1.6);
                half gap = lerp(0.78, smoothstep(0.0, 0.16, v) * smoothstep(1.0, 0.84, v), aa);
                half3 tang = half3(-h.y, 0, h.x);
                half bend = k * 0.75 * aa * saturate(1.0 - fwidth(cu) * 2.0);
                nrm = normalize(n + tang * bend + half3(0, (v - 0.5) * 0.5 * aa, 0));
                uint cs = CHash(s ^ (uint)(floor(cu) + 4096.0) * 19349663u);
                shade = gap * lerp(0.86, 1.04, lerp(0.5, H01(cs), aa));
            }

            half4 F(Vy i) : SV_Target
            {
                clip(i.d.y - 0.03);
                half3 gn = normalize(i.n);
                half steep = smoothstep(0.55, 0.30, gn.y);
                half3 nb; half sb; Bed(i.ws.xz, nb, sb);
                half3 ns; half ss; Stack(i.ws, gn, ns, ss);
                // bed normal is in tangent space around +Y: bend it onto the surface normal
                half3 bedN = normalize(nb + gn - half3(0, 1, 0));
                half3 n = normalize(lerp(bedN, ns, steep));
                half shade = lerp(sb, ss, steep);

                int tier = (int)(step(-22.0, i.ws.z) + step(-12.0, i.ws.z) + step(-2.0, i.ws.z) + step(8.0, i.ws.z) + step(18.0, i.ws.z)); // = VaultLayout.TierAt
                half3 c = lerp(TINT[tier], half3(1.0, 0.80, 0.22), _OBT_AllGold) * shade * 0.80;
                float4 a = _PileAO.SampleLevel(sampler_LinearClamp, (i.ws.xz + 32.0) / 64.0, 0);
                half ao = lerp(0.30, 0.80, a.g) * lerp(0.55, 1.0, a.a) * lerp(0.62, 1.0, steep);
                half3 gi = OBTAmbient(i.ws, n) * half3(1.05, 0.92, 0.70) * ao;
                half3 vdir = normalize(_WorldSpaceCameraPos - i.ws);
                half3 r = reflect(-vdir, n);
                half3 env = lerp(half3(0.10, 0.06, 0.02), half3(1.0, 0.75, 0.38), saturate(r.y * 0.8 + 0.3)) * c * ao * 0.45;
                return OBTShade(i.ws, i.cs, n, c, 0.6, 0.6, ao, env, gi, 0.25, a.a);
            }
            ENDHLSL
        }
        Pass
        {
            Tags { "LightMode"="DepthOnly" } ColorMask R
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            Vy V(float3 p : POSITION) { return Vt(p); }
            half4 F(Vy i) : SV_Target { clip(i.d.y - 0.03); return i.cs.z; }
            ENDHLSL
        }
        Pass
        {
            Tags { "LightMode"="DepthNormals" }
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            Vy V(float3 p : POSITION) { return Vt(p); }
            half4 F(Vy i) : SV_Target { clip(i.d.y - 0.03); return half4(normalize(i.n), 0); }
            ENDHLSL
        }
    }
}
