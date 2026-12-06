Shader "OBT/Holo"
{
    Properties
    {
        [HDR] _Color("Color", Color) = (0.18, 1.0, 0.42, 0.55)
    }
    SubShader
    {
        Tags { "RenderType"="Transparent" "RenderPipeline"="UniversalPipeline" "Queue"="Transparent+10" }
        Blend SrcAlpha OneMinusSrcAlpha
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
            struct A { float4 pos : POSITION; float3 n : NORMAL; };
            struct Vy { float4 cs : SV_POSITION; float3 ws : TEXCOORD0; float3 n : TEXCOORD1; };
            Vy V(A v) { Vy o; o.ws = TransformObjectToWorld(v.pos.xyz); o.n = TransformObjectToWorldNormal(v.n); o.cs = TransformWorldToHClip(o.ws); return o; }
            half4 F(Vy i) : SV_Target
            {
                half3 v = normalize(_WorldSpaceCameraPos - i.ws);
                half fr = pow(1.0 - saturate(abs(dot(normalize(i.n), v))), 1.8);
                // Scanlines fade out once they get finer than ~2 pixels, before they can turn into moire
                float sw = i.ws.y * 42.0;
                half scan = 0.72 + 0.28 * sin(sw - _Time.y * 8.0) * saturate(1.0 - fwidth(sw) / 3.0);
                return half4(_Color.rgb * (0.9 + fr * 0.9) * scan, saturate(_Color.a * (0.55 + fr * 0.75)));
            }
            ENDHLSL
        }
    }
}
