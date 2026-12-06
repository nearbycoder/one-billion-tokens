Shader "OBT/Glass"
{
    Properties
    {
            _Color("Color", Color) = (0.72, 0.90, 0.96, 0.14)
            [HDR] _Rim("Fresnel Rim", Color) = (0.55, 0.82, 0.88, 1)
    }
    SubShader
    {
        Tags { "RenderType"="Transparent" "RenderPipeline"="UniversalPipeline" "Queue"="Transparent" }
        Blend SrcAlpha OneMinusSrcAlpha
        ZWrite Off Cull Back
        Pass
        {
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex V
            #pragma fragment F
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            CBUFFER_START(UnityPerMaterial)
            half4 _Color, _Rim;
            CBUFFER_END
            struct A { float4 pos : POSITION; float3 n : NORMAL; };
            struct Vy { float4 cs : SV_POSITION; float3 ws : TEXCOORD0; float3 n : TEXCOORD1; };
            Vy V(A v) { Vy o; o.ws = TransformObjectToWorld(v.pos.xyz); o.n = TransformObjectToWorldNormal(v.n); o.cs = TransformWorldToHClip(o.ws); return o; }
            half4 F(Vy i) : SV_Target
            {
                half3 v = normalize(_WorldSpaceCameraPos - i.ws);
                half fr = pow(1.0 - saturate(abs(dot(normalize(i.n), v))), 3.2);
                return half4(lerp(_Color.rgb, _Rim.rgb, fr * 0.65), saturate(_Color.a + fr * 0.26));
            }
            ENDHLSL
        }
    }
}
