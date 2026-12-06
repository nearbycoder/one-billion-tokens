Shader "OBT/WorldText"
{
    // Depth-tested replacement for the built-in font material (GUI/Text Shader), which ignores the depth buffer
    // under URP and so draws world signs straight through the cage, the pile and the machine.
    Properties
    {
        _MainTex("Font Texture", 2D) = "white" {}
        _Color("Tint", Color) = (1, 1, 1, 1)
    }
    SubShader
    {
        Tags { "RenderType"="Transparent" "RenderPipeline"="UniversalPipeline" "Queue"="Transparent" "IgnoreProjector"="True" }
        Blend SrcAlpha OneMinusSrcAlpha
        ZWrite Off ZTest LEqual Cull Off
        Pass
        {
            HLSLPROGRAM
            #pragma vertex V
            #pragma fragment F
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            TEXTURE2D(_MainTex); SAMPLER(sampler_MainTex);
            CBUFFER_START(UnityPerMaterial)
            float4 _MainTex_ST; half4 _Color;
            CBUFFER_END
            struct A { float4 pos : POSITION; float2 uv : TEXCOORD0; half4 c : COLOR; };
            struct Vy { float4 cs : SV_POSITION; float2 uv : TEXCOORD0; half4 c : COLOR; };
            Vy V(A v)
            {
                Vy o;
                o.cs = TransformObjectToHClip(v.pos.xyz);
                o.uv = TRANSFORM_TEX(v.uv, _MainTex);
                o.c = v.c * _Color;
                return o;
            }
            half4 F(Vy i) : SV_Target
            {
                half a = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv).a;
                return half4(i.c.rgb, i.c.a * a);
            }
            ENDHLSL
        }
    }
}
