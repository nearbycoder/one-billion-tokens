Shader "OBT/Particle"
{
    Properties
    {
        [HDR] _Color("Color", Color) = (1, 0.85, 0.35, 1)
    }
    SubShader
    {
        Tags { "RenderType"="Transparent" "RenderPipeline"="UniversalPipeline" "Queue"="Transparent+30" }
        Blend SrcAlpha One
        ZWrite Off Cull Off
        Pass
        {
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            CBUFFER_START(UnityPerMaterial)
            half4 _Color;
            CBUFFER_END
            struct A { float4 pos : POSITION; float2 uv : TEXCOORD0; float4 c : COLOR; };
            struct Vy { float4 cs : SV_POSITION; float2 uv : TEXCOORD0; half4 c : COLOR; };
            Vy V(A v) { Vy o; o.cs = TransformObjectToHClip(v.pos.xyz); o.uv = v.uv; o.c = v.c; return o; }
            half4 F(Vy i) : SV_Target
            {
                float2 p = i.uv * 2.0 - 1.0;
                half r = saturate(1.0 - dot(p, p));
                half4 col = _Color * i.c;
                return half4(col.rgb * (0.7 + r), saturate(r * r * col.a));
            }
            ENDHLSL
        }
    }
}
