Shader "OBT/Token"
{
    Properties
    {
        _EnvBoost("Gold Environment Glow", Range(0, 3)) = 1.0
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" }
        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "OBTPile.hlsl"
        TEXTURE2D_FLOAT(_PosePos);
        TEXTURE2D_FLOAT(_PoseRot);
        TEXTURE2D_FLOAT(_Patches);
        float4 _Band; // x = first patch in list, y = token slots per patch, z = LOD grow, w = near band
        float4 _SoloStyle; // x = tier, y = jackpot, z = seed, w = viewmodel
        float _EnvBoost;

        UNITY_INSTANCING_BUFFER_START(SoloProps)
            UNITY_DEFINE_INSTANCED_PROP(float4, _InstStyle)
        UNITY_INSTANCING_BUFFER_END(SoloProps)

        struct A { float3 pos : POSITION; float3 n : NORMAL; float2 uv : TEXCOORD0; uint iid : SV_InstanceID; UNITY_VERTEX_INPUT_INSTANCE_ID };

        float4 VMz(float4 cs)
        {
            #if defined(_SOLO_ON)
            if (_SoloStyle.w > 0.5) cs.z = cs.z * 0.12 + UNITY_NEAR_CLIP_VALUE * cs.w * 0.88;
            #endif
            return cs;
        }
        int2 Texel(uint id)
        {
            uint k = max(1u, (uint)_Band.y);
            uint pi = id / k, slot = id - pi * k, at = (uint)_Band.x + pi;
            uint tile = (uint)LOAD_TEXTURE2D_LOD(_Patches, int2(at & 63u, at >> 6), 0).r;
            return int2((tile & 31u) * 8u + (slot & 7u), (tile >> 5) * 8u + (slot >> 3));
        }
        // p, n: world; ax, az: world directions of the token's local X / Z (face plane); seed: packed style
        bool Place(A v, out float3 p, out float3 n, out float3 ax, out float3 az, out uint seed)
        {
            #if defined(_SOLO_ON)
            UNITY_SETUP_INSTANCE_ID(v);
            float4 st = UNITY_ACCESS_INSTANCED_PROP(SoloProps, _InstStyle);
            if (st.w < 0.5) st = float4(_SoloStyle.xyz, 1);
            p = TransformObjectToWorld(v.pos);
            n = TransformObjectToWorldNormal(v.n);
            ax = TransformObjectToWorldDir(float3(1, 0, 0));
            az = TransformObjectToWorldDir(float3(0, 0, 1));
            // Flying tokens carry a 0..1 highlight in the (otherwise unused) size bits
            seed = (uint)st.x | (st.y > 0.5 ? 8u : 0u) | ((uint)(saturate(st.w - 1.0) * 63.0) << 4) | (((uint)st.z & 0xfffu) << 10);
            return true;
            #else
            int2 t = Texel(v.iid);
            float4 a = LOAD_TEXTURE2D_LOD(_PosePos, t, 0);
            seed = 0u;
            p = 0; n = float3(0, 1, 0); ax = float3(1, 0, 0); az = float3(0, 0, 1);
            if (a.w < 0.0) return false;
            float4 q = LOAD_TEXTURE2D_LOD(_PoseRot, t, 0);
            seed = (uint)a.w;
            float size = (0.975 + ((seed >> 4) & 63u) / 63.0 * 0.05) * _Band.z;
            p = a.xyz + QRot(q, v.pos * size);
            n = QRot(q, v.n);
            ax = QRot(q, float3(1, 0, 0));
            az = QRot(q, float3(0, 0, 1));
            return true;
            #endif
        }
        ENDHLSL

        Pass
        {
            Name "ForwardLit" Tags { "LightMode"="UniversalForward" }
            Cull Back
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            #pragma multi_compile_instancing
            #pragma multi_compile_local _ _SOLO_ON
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile _ _ADDITIONAL_LIGHTS
            #pragma multi_compile_fragment _ _ADDITIONAL_LIGHT_SHADOWS
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fragment _ _SCREEN_SPACE_OCCLUSION
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #include "OBTLighting.hlsl"

            TEXTURE2D_FLOAT(_PileAO); SAMPLER(sampler_PileAO);
            float _OBT_NoPrefilter; // global A/B switch for the capture harness (0 = prefilter on)

            struct Vy
            {
                float4 cs : SV_POSITION;
                float3 ws : TEXCOORD0;
                float3 n  : TEXCOORD1;
                float3 ax : TEXCOORD2;
                float3 az : TEXCOORD3;
                float4 lp : TEXCOORD4; // xyz object position (m), w object normal y
                nointerpolation uint seed : TEXCOORD5;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            Vy V(A v)
            {
                Vy o = (Vy)0;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_TRANSFER_INSTANCE_ID(v, o);
                float3 p, n, ax, az;
                if (!Place(v, p, n, ax, az, o.seed))
                {
                    o.cs = float4(0, 0, 2, 1);
                    return o;
                }
                o.ws = p; o.n = n; o.ax = ax; o.az = az;
                o.lp = float4(v.pos, v.n.y);
                o.cs = VMz(TransformWorldToHClip(p));
                return o;
            }

            // Six minted alloys, one per sunken floor: base (specular tint) and recess shade
            static const half3 ALLOY[6] = {
                half3(1.00, 0.68, 0.14), // B0 arcade gold
                half3(0.96, 0.46, 0.22), // B1 rose copper
                half3(0.72, 0.76, 0.82), // B2 nickel silver
                half3(1.00, 0.78, 0.18), // B3 high-roller gold
                half3(0.30, 0.62, 1.00), // B4 cobalt
                half3(0.72, 0.52, 0.66)  // B5 prismatic (average of the holo cycle below)
            };

            static const float TR = 0.22;

            // Inigo Quilez' 5-point star SDF (p in token units, r outer radius, rf inner ratio)
            float Star(float2 p, float r, float rf)
            {
                const float2 k1 = float2(0.809016994375, -0.587785252292);
                const float2 k2 = float2(-k1.x, k1.y);
                p.x = abs(p.x);
                p -= 2.0 * max(dot(k1, p), 0.0) * k1;
                p -= 2.0 * max(dot(k2, p), 0.0) * k2;
                p.x = abs(p.x);
                p.y -= r;
                float2 ba = rf * float2(-k1.y, k1.x) - float2(0, 1);
                float h = clamp(dot(p, ba) / dot(ba, ba), 0.0, r);
                return length(p - ba * h) * sign(p.y * ba.x - p.x * ba.y);
            }

            // Face relief height in token units: embossed star + bead ring on the recessed field
            float Relief(float2 p)
            {
                float rho = length(p);
                float star = smoothstep(0.028, -0.028, Star(p, 0.44, 0.48));
                float a = atan2(p.y, p.x);
                float seg = 6.2831853 / 22.0;
                float ac = round(a / seg) * seg;
                float2 bc = 0.60 * float2(cos(ac), sin(ac));
                float bead = saturate(1.0 - dot(p - bc, p - bc) / (0.034 * 0.034));
                float ring = smoothstep(0.016, 0.0, abs(rho - 0.69));
                return (star * 1.0 + sqrt(bead) * 0.7 + ring * 0.45) * step(rho, 0.73);
            }

            half3 GoldEnv(half3 r, float blur)
            {
                // Warm stylised environment: hot lamp-lit ceiling, amber horizon, dark coin bed
                half up = r.y;
                half3 c = lerp(half3(0.45, 0.30, 0.12), half3(1.45, 1.10, 0.60), smoothstep(-0.05, 0.75, up));
                c = lerp(half3(0.12, 0.07, 0.02), c, smoothstep(-0.55, 0.05, up));
                // The lamp hotspot widens (energy-preserving) where the normal varies inside a pixel, so it can't strobe
                float e = 24.0 / (1.0 + 24.0 * blur);
                c += half3(1.8, 1.4, 0.8) * pow(saturate(dot(r, normalize(half3(0.35, 0.82, -0.45)))), e) * ((e + 2.0) / 26.0);
                return c;
            }

            half4 F(Vy i) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                uint tier = min(i.seed & 7u, 5u);
                bool jackpot = (i.seed & 8u) != 0;
                uint rs = i.seed >> 10;
                half rnd = frac(rs * 0.0137);
                half rnd2 = frac(rs * 0.0071 + 0.31);

                float3 lp = i.lp.xyz;
                float2 p = lp.xz / TR;
                float rho = length(p);
                half3 n = normalize(i.n);
                half3 ax = normalize(i.ax), az = normalize(i.az);
                float dist = distance(_WorldSpaceCameraPos, i.ws);
                float px = length(fwidth(lp.xz)) / TR; // token units per pixel
                bool face = abs(i.lp.w) > 0.55;

                half field = face ? smoothstep(0.80, 0.765, rho) : 0.0;
                half reliefMask = 0.0;
                if (face && rho < 0.75)
                {
                    float detail = saturate(1.0 - px / 0.035);
                    if (detail > 0.0)
                    {
                        const float e = 0.012;
                        float h0 = Relief(p);
                        float hx = (Relief(p + float2(e, 0)) - h0) / e;
                        float hz = (Relief(p + float2(0, e)) - h0) / e;
                        // relief is ~4 mm tall on a 22 cm radius token
                        float k = 0.018 * detail;
                        n = normalize(n - (ax * hx + az * hz) * k);
                        reliefMask = h0 * detail;
                    }
                }
                else if (!face)
                {
                    // Milled reeding around the rim, faded out before it can alias
                    float th = atan2(lp.z, lp.x);
                    float period = 6.2831853 * TR / 96.0;
                    float fade = saturate(1.0 - length(fwidth(lp.xz)) / period * 1.4);
                    half3 tang = -ax * sin(th) + az * cos(th);
                    n = normalize(n + tang * cos(th * 96.0) * 0.38 * fade);
                }

                // Distance prefilter: once a coin is only a handful of pixels wide, its own tilt, tint and gloss turn into
                // per-pixel static across the heap. Ease those small coins toward the heap's average look instead.
                half far = 0.0;
                #if !defined(_SOLO_ON)
                far = smoothstep(0.07, 0.24, px) * (1.0 - _OBT_NoPrefilter); // ~28 px wide -> ~8 px wide
                n = normalize(lerp(n, half3(0, 1, 0), far * 0.55));
                rnd = lerp(rnd, 0.5, far * 0.85);
                rnd2 = lerp(rnd2, 0.5, far * 0.85);
                #endif

                half3 base = ALLOY[tier];
                if (tier == 5u)
                {
                    // Holographic: a saturated gold -> magenta -> cyan cycle with view angle. (Pastel blends of these
                    // read as white under the key light and bleached the whole Payout Trough.) Distant coins settle to
                    // the cycle's average so they don't sparkle.
                    half3 vd = normalize(_WorldSpaceCameraPos - i.ws);
                    half ph = dot(n, vd) * 6.0 + rnd * 6.28 + i.ws.x * 0.35;
                    half3 w = saturate(0.5 + 0.5 * cos(ph + half3(0.0, 2.094, 4.189)));
                    w *= w;
                    w /= max(w.x + w.y + w.z, 1e-3);
                    half3 holo = w.x * half3(1.00, 0.66, 0.16) + w.y * half3(0.90, 0.28, 0.78) + w.z * half3(0.22, 0.70, 1.00);
                    base = lerp(holo, ALLOY[5], far * 0.8);
                }
                half3 emit = 0;
                if (jackpot)
                {
                    base = half3(1.00, 0.86, 0.30);
                    half pulse = 0.5 + 0.5 * sin(_Time.y * 4.0 + rnd * 6.28);
                    emit = half3(0.45, 0.28, 0.04) * (0.35 + 0.65 * pulse) * (1.0 - field * 0.6);
                }

                // Satin recessed field, polished rim and raised relief tops
                half3 albedo = base * lerp(0.90, 1.06, rnd) * lerp(1.0, 0.80, field * (1.0 - reliefMask));
                half smooth = lerp(0.84, 0.62, field * (1.0 - reliefMask)) * lerp(0.94, 1.04, rnd2);

                half ao = 1.0, sun = 1.0;
                #if !defined(_SOLO_ON)
                float2 huv = (i.ws.xz + 32.0) / 64.0;
                if (all(abs(huv - 0.5) < 0.5))
                {
                    half4 a = SAMPLE_TEXTURE2D_LOD(_PileAO, sampler_PileAO, huv, 0);
                    half buried = saturate((a.r - i.ws.y - 0.035) / 0.11);
                    ao = lerp(0.45, 1.0, a.g) * lerp(1.0, 0.30, buried);
                    sun = lerp(1.0, a.a, 0.85);
                }
                #endif

                half3 vdir = normalize(_WorldSpaceCameraPos - i.ws);
                half ndv = saturate(dot(n, vdir));
                half3 refl = reflect(-vdir, n);
                // Coins only a few pixels wide can't resolve a sharp highlight: treat them as satin, not mirrors
                float nvar = OBTNormalVariance(n);
                float tiny = saturate((px - 0.03) / 0.07);
                float blur = nvar * 2.0 + tiny * 0.35;
                // Hue-preserving fresnel: grazing angles brighten but stay gold instead of going white
                half3 fres = lerp(albedo, sqrt(albedo), pow(1.0 - ndv, 4.0) * (1.0 - tiny * 0.7));
                half3 env = GoldEnv(refl, blur) * fres * albedo * smooth * smooth * ao * _EnvBoost;
                // Sparse glints that catch the lamps as you look around (only on coins big enough to show them)
                half glint = pow(saturate(dot(refl, normalize(half3(0.35, 0.82, -0.45)))), 180.0) * step(0.55, rnd) * sun
                           * saturate(1.0 - nvar * 8.0) * (1.0 - tiny);
                emit += env * 0.75 + base * glint * 2.2;
                #if defined(_SOLO_ON)
                // Collected tokens light up as they fly so they read clearly against the heap
                half glow = ((i.seed >> 4) & 63u) / 63.0;
                // squared base keeps the glow a saturated gold instead of bleaching toward white
                // (kept modest: with the key light on top, more than this tonemaps the whole coin to a pale cream blob)
                emit += base * base * glow * (0.22 + 0.75 * pow(1.0 - ndv, 2.0));
                #endif

                half3 gi = half3(0.40, 0.28, 0.12) * (0.5 + 0.5 * saturate(n.y * 0.5 + 0.5)) * ao;
                return OBTShade(i.ws, i.cs, n, albedo, 0.62, smooth * 0.9, ao, emit, gi, 0.28, sun);
            }
            ENDHLSL
        }

        Pass
        {
            Name "ShadowCaster" Tags { "LightMode"="ShadowCaster" }
            ZWrite On ZTest LEqual ColorMask 0
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            #pragma multi_compile_instancing
            #pragma multi_compile_local _ _SOLO_ON
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"
            float3 _LightDirection;
            float4 V(A v) : SV_POSITION
            {
                UNITY_SETUP_INSTANCE_ID(v);
                float3 p, n, ax, az; uint s;
                if (!Place(v, p, n, ax, az, s)) return float4(0, 0, 2, 1);
                return ApplyShadowClamping(TransformWorldToHClip(ApplyShadowBias(p, n, _LightDirection)));
            }
            half4 F() : SV_Target { return 0; }
            ENDHLSL
        }

        Pass
        {
            Name "DepthOnly" Tags { "LightMode"="DepthOnly" }
            ZWrite On ColorMask R
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            #pragma multi_compile_instancing
            #pragma multi_compile_local _ _SOLO_ON
            float4 V(A v) : SV_POSITION { UNITY_SETUP_INSTANCE_ID(v); float3 p, n, ax, az; uint s; if (!Place(v, p, n, ax, az, s)) return float4(0, 0, 2, 1); return VMz(TransformWorldToHClip(p)); }
            half4 F(float4 c : SV_POSITION) : SV_Target { return c.z; }
            ENDHLSL
        }

        Pass
        {
            Name "DepthNormals" Tags { "LightMode"="DepthNormals" }
            ZWrite On
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            #pragma multi_compile_instancing
            #pragma multi_compile_local _ _SOLO_ON
            struct Vy { float4 cs : SV_POSITION; float3 n : TEXCOORD0; };
            Vy V(A v) { UNITY_SETUP_INSTANCE_ID(v); Vy o = (Vy)0; float3 p, ax, az; uint s; if (!Place(v, p, o.n, ax, az, s)) { o.cs = float4(0, 0, 2, 1); return o; } o.cs = VMz(TransformWorldToHClip(p)); return o; }
            half4 F(Vy i) : SV_Target { return half4(NormalizeNormalPerPixel(i.n), 0); }
            ENDHLSL
        }
    }
}
