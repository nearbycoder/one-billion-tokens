Shader "OBT/Beam"
{
    Properties
    {
        [HDR] _Color("Color", Color) = (0.3, 0.95, 1.0, 1)
        _Speed("Scroll Speed", Float) = 3.5
        _Alpha("Alpha", Range(0, 2)) = 0.85
    }
    SubShader
    {
        Tags { "RenderType"="Transparent" "RenderPipeline"="UniversalPipeline" "Queue"="Transparent+20" }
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
            half4 _Color; float _Speed, _Alpha;
            CBUFFER_END
            struct A { float4 pos : POSITION; float2 uv : TEXCOORD0; float4 c : COLOR; };
            struct Vy { float4 cs : SV_POSITION; float2 uv : TEXCOORD0; half4 c : COLOR; };
            Vy V(A v) { Vy o; o.cs = TransformObjectToHClip(v.pos.xyz); o.uv = v.uv; o.c = v.c; return o; }
            half4 F(Vy i) : SV_Target
            {
                half core = 1.0 - abs(i.uv.y * 2.0 - 1.0);
                core = pow(saturate(core), 1.6);
                half pulse = 0.65 + 0.35 * sin(i.uv.x * 18.0 - _Time.y * _Speed * 5.0);
                half edgeFade = smoothstep(0.0, 0.08, i.uv.x) * smoothstep(1.0, 0.92, i.uv.x);
                half4 col = _Color * i.c;
                return half4(col.rgb * (0.8 + 0.8 * core), saturate(core * pulse * edgeFade * _Alpha * col.a));
            }
            ENDHLSL
        }
    }
}
