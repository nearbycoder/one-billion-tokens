Shader "OBT/Prop"
{
    Properties
    {
        [MainColor] _Color("Color", Color) = (1,1,1,1)
        [NoScaleOffset] _MainTex("Albedo Map", 2D) = "white" {}
        _UseTex("Albedo Mode (0=Flat, 1=UV, 2=Triplanar)", Float) = 0
        _TexTile("Albedo Triplanar Tiling (1/m)", Float) = 0.35
        _Metallic("Metallic", Range(0,1)) = 0
        _Smooth("Smoothness", Range(0,1)) = 0.5
        [HDR] _Emission("Emission", Color) = (0,0,0,0)
        [NoScaleOffset] _Bump("Detail Normal", 2D) = "bump" {}
        _BumpAmt("Normal Strength", Float) = 0.45
        _Tile("Detail Tiling (1/m)", Float) = 1.0
        _Grunge("Grunge", Range(0,1)) = 0.48
        _Wear("Edge Wear", Range(0,1)) = 0.35
        _WearColor("Wear Color", Color) = (0.56,0.52,0.46,1)
        _Vary("Per-part Variation", Range(0,1)) = 0.08
        _Room("Room lighting", Range(0,1)) = 1
        _Local("Object-space detail", Range(0,1)) = 0
        _Flash("Flash", Range(0,1)) = 0
        _EmitSize("Emitter Size (m, 0 = off)", Float) = 0
        _VM("Viewmodel", Float) = 0
        [Enum(UnityEngine.Rendering.CullMode)] _Cull("Cull", Float) = 2
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" "Queue"="Geometry" }
        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        CBUFFER_START(UnityPerMaterial)
        half4 _Color, _Emission, _WearColor;
        float _UseTex, _TexTile, _Metallic, _Smooth, _BumpAmt, _Tile, _Grunge, _Wear, _Vary, _Room, _Local, _Flash, _Cull, _VM, _EmitSize;
        CBUFFER_END
        struct A { float4 pos : POSITION; float3 n : NORMAL; float2 uv : TEXCOORD0; float4 c : COLOR; UNITY_VERTEX_INPUT_INSTANCE_ID };
        float4 Squash(float4 cs) { if (_VM > 0.5) cs.z = cs.z * 0.12 + UNITY_NEAR_CLIP_VALUE * cs.w * 0.88; return cs; }
        ENDHLSL

        Pass
        {
            Name "ForwardLit" Tags { "LightMode"="UniversalForward" }
            Cull [_Cull]
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            #pragma multi_compile_instancing
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS_CASCADE
            #pragma multi_compile _ _ADDITIONAL_LIGHTS
            #pragma multi_compile_fragment _ _ADDITIONAL_LIGHT_SHADOWS
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fragment _ _SCREEN_SPACE_OCCLUSION
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_BLENDING
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_BOX_PROJECTION
            #pragma multi_compile_fragment _ _REFLECTION_PROBE_ATLAS
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #include "OBTLighting.hlsl"

            TEXTURE2D(_MainTex);    SAMPLER(sampler_MainTex);
            TEXTURE2D(_Bump);       SAMPLER(sampler_Bump);
            TEXTURE2D(_OBT_Grunge); SAMPLER(sampler_OBT_Grunge);
            TEXTURE2D_FLOAT(_PileAO); SAMPLER(sampler_PileAO);

            struct Vy
            {
                float4 cs : SV_POSITION;
                float3 ws : TEXCOORD0;
                float3 n  : TEXCOORD1;
                float4 c  : COLOR;
                float3 lp : TEXCOORD2;
                float3 ln : TEXCOORD3;
                float2 uv : TEXCOORD4;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            Vy V(A v)
            {
                Vy o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_TRANSFER_INSTANCE_ID(v, o);
                o.ws = TransformObjectToWorld(v.pos.xyz);
                o.n = TransformObjectToWorldNormal(v.n);
                o.c = v.c;
                float3 s = float3(length(UNITY_MATRIX_M._m00_m10_m20),
                                  length(UNITY_MATRIX_M._m01_m11_m21),
                                  length(UNITY_MATRIX_M._m02_m12_m22));
                o.lp = v.pos.xyz * s;
                o.ln = v.n;
                o.uv = v.uv;
                o.cs = Squash(TransformWorldToHClip(o.ws));
                return o;
            }

            half4 F(Vy i, bool ff : SV_IsFrontFace) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                half3 n = normalize(i.n) * (ff ? 1.0 : -1.0);
                bool loc = _Local > 0.5;
                float3 p = (loc ? i.lp : i.ws) * _Tile;
                half3 tn = loc ? normalize(i.ln) : n;
                half3 w = pow(abs(tn), 5.0);
                w /= max(1e-5, w.x + w.y + w.z);
                half4 g = SAMPLE_TEXTURE2D(_OBT_Grunge, sampler_OBT_Grunge, p.zy * 0.31) * w.x
                        + SAMPLE_TEXTURE2D(_OBT_Grunge, sampler_OBT_Grunge, p.xz * 0.31) * w.y
                        + SAMPLE_TEXTURE2D(_OBT_Grunge, sampler_OBT_Grunge, p.xy * 0.31) * w.z;

                if (_BumpAmt > 0.0)
                {
                    float2 ux = p.zy + i.c.b * 3.7, uy = p.xz + i.c.b * 1.3, uz = p.xy + i.c.b * 2.1;
                    half3 bx = UnpackNormalScale(SAMPLE_TEXTURE2D(_Bump, sampler_Bump, ux), _BumpAmt);
                    half3 by = UnpackNormalScale(SAMPLE_TEXTURE2D(_Bump, sampler_Bump, uy), _BumpAmt);
                    half3 bz = UnpackNormalScale(SAMPLE_TEXTURE2D(_Bump, sampler_Bump, uz), _BumpAmt);
                    half3 d = half3(0, bx.y, bx.x) * w.x + half3(by.x, 0, by.y) * w.y + half3(bz.x, bz.y, 0) * w.z;
                    if (loc) d = TransformObjectToWorldDir(d, false);
                    n = normalize(n + d);
                }

                half vao = i.c.r;
                half wear = saturate(i.c.g * 1.4 - 0.08) * _Wear;
                half3 texCol = half3(1, 1, 1);
                if (_UseTex > 1.5)
                {
                    float3 tp = (loc ? i.lp : i.ws) * _TexTile;
                    texCol = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, tp.zy).rgb * w.x
                           + SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, tp.xz).rgb * w.y
                           + SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, tp.xy).rgb * w.z;
                }
                else if (_UseTex > 0.5)
                {
                    texCol = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv).rgb;
                }
                half3 baseCol = texCol * _Color.rgb;
                half3 c = baseCol * (1.0 + (i.c.b - 0.5) * _Vary * 2.0)
                        * lerp(1.0, lerp(0.56, 1.14, g.r) * lerp(0.90, 1.06, g.g), _Grunge)
                        * lerp(1.0, g.a, _Grunge * 0.78);
                half wm = saturate(wear * smoothstep(0.25, 0.75, g.r * 0.6 + g.g * 0.5 + wear * 0.25));
                c = lerp(c, _WearColor.rgb, wm * 0.52);
                half sm = saturate(_Smooth * lerp(1.0, lerp(0.70, 1.06, g.g) * (1.0 - g.b * 0.36), _Grunge));

                half big = 1.0;
                half3 gi = OBTAmbient(i.ws, n);
                if (_Room > 0.5)
                {
                    // Subtle warm golden token bounce light onto grimy nearby basement walls!
                    float2 huv = (i.ws.xz + n.xz * 0.35 + 32.0) / 64.0;
                    float inside = all(abs(huv - 0.5) < 0.498) ? 1.0 : 0.0;
                    half4 a = SAMPLE_TEXTURE2D_LOD(_PileAO, sampler_PileAO, saturate(huv), 0);
                    float above = i.ws.y - a.r;
                    half near = exp(-max(0.0, above) * 0.45) * a.b * (inside > 0.0 ? 1.0 : saturate(1.0 + (i.ws.z + 32.0) * 0.25));
                    gi += half3(0.22, 0.14, 0.03) * near * (1.0 - n.y * 0.55);
                    big = lerp(1.0, smoothstep(-0.12, 0.75, above), 0.68 * a.b * inside * saturate(1.0 - abs(n.y)));
                }

                half ao = vao * big;
                gi *= (0.56 + 0.44 * ao);
                half3 emit = _UseTex > 0.5 ? baseCol * _Emission.rgb : _Emission.rgb;
                if (_EmitSize > 0.0)
                {
                    // Chase bulbs and lamps are a few cm across: at the far end of the machine they drop under a pixel
                    // and twinkle in and out of coverage as the view moves, each one flashing the bloom. Ease their glow
                    // down to ~30% as they shrink below ~3 px (roughly what their averaged coverage would show).
                    float mpp = distance(_WorldSpaceCameraPos, i.ws) * 2.0 / (UNITY_MATRIX_P._m11 * _ScaledScreenParams.y);
                    emit *= lerp(0.3, 1.0, saturate((_EmitSize / max(mpp, 1e-5) - 1.0) * 0.5));
                }
                half4 o = OBTShade(i.ws, i.cs, n, c, saturate(_Metallic), sm, ao, emit, gi, 0.0);
                o.rgb = lerp(o.rgb, half3(1, 1, 1), _Flash);
                return o;
            }
            ENDHLSL
        }

        Pass
        {
            Name "ShadowCaster" Tags { "LightMode"="ShadowCaster" }
            ZWrite On ZTest LEqual ColorMask 0 Cull [_Cull]
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            #pragma multi_compile_instancing
            #pragma multi_compile_vertex _ _CASTING_PUNCTUAL_LIGHT_SHADOW
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Shadows.hlsl"
            float3 _LightDirection, _LightPosition;
            float4 V(A v) : SV_POSITION
            {
                UNITY_SETUP_INSTANCE_ID(v);
                float3 p = TransformObjectToWorld(v.pos.xyz), n = TransformObjectToWorldNormal(v.n);
                #if _CASTING_PUNCTUAL_LIGHT_SHADOW
                float3 l = normalize(_LightPosition - p);
                #else
                float3 l = _LightDirection;
                #endif
                return ApplyShadowClamping(TransformWorldToHClip(ApplyShadowBias(p, n, l)));
            }
            half4 F() : SV_Target { return 0; }
            ENDHLSL
        }
        Pass
        {
            Name "DepthOnly" Tags { "LightMode"="DepthOnly" } ColorMask R Cull [_Cull]
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            #pragma multi_compile_instancing
            float4 V(A v) : SV_POSITION { UNITY_SETUP_INSTANCE_ID(v); return Squash(TransformWorldToHClip(v.pos.xyz)); }
            half4 F(float4 c : SV_POSITION) : SV_Target { return c.z; }
            ENDHLSL
        }
        Pass
        {
            Name "DepthNormals" Tags { "LightMode"="DepthNormals" } Cull [_Cull]
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            #pragma multi_compile_instancing
            struct Vy { float4 cs : SV_POSITION; float3 n : TEXCOORD0; };
            Vy V(A v) { Vy o; UNITY_SETUP_INSTANCE_ID(v); o.n = TransformObjectToWorldNormal(v.n); o.cs = Squash(TransformWorldToHClip(v.pos.xyz)); return o; }
            half4 F(Vy i) : SV_Target { return half4(NormalizeNormalPerPixel(i.n), 0); }
            ENDHLSL
        }
    }
}
