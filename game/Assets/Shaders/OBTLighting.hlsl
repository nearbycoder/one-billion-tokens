#ifndef OBT_LIGHTING_INCLUDED
#define OBT_LIGHTING_INCLUDED
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

half3 _OBT_Sky, _OBT_Equator, _OBT_Ground;
float4 _OBT_Fog;
half4 _OBT_FogColor;

half3 OBTAmbient(float3 p, half3 n)
{
    half up = n.y * .5 + .5;
    half3 c = up > .5 ? lerp(_OBT_Equator, _OBT_Sky, (up - .5) * 2) : lerp(_OBT_Ground, _OBT_Equator, up * 2);
    // Subtle subterranean depth mood shift: deeper floors gain a rich cool-arcade shadow fill
    half depthT = saturate(-p.y / 28.0);
    half3 deepTint = lerp(half3(1.0, 1.0, 1.0), half3(0.74, 0.80, 0.94), depthT);
    return c * deepTint * lerp(1.0, 0.78, depthT);
}

half3 OBTFog(half3 c, float3 p)
{
    float d = distance(p, _WorldSpaceCameraPos);
    float f = 1.0 - exp(-max(0.0, d - _OBT_Fog.x) * _OBT_Fog.y);
    // Slightly warm-tinted deep vault haze
    half depthBoost = saturate(-p.y / 32.0) * 0.25;
    return lerp(c, _OBT_FogColor.rgb, saturate(f * (_OBT_FogColor.a + depthBoost)));
}

// Filmic highlight roll-off for bright metallic arcade tokens so brass/gold glows warmly instead of clipping flat yellow
half3 OBTRollOff(half3 c, half amount)
{
    half peak = max(c.r, max(c.g, c.b));
    half t = saturate((peak - 0.65) / (peak + 1.5)) * amount;
    c = lerp(c, half3(1.0, 0.84, 0.56) * peak, t * 0.65);
    return c * lerp(1.0, 1.0 / (1.0 + max(0.0, peak - 0.95) * 0.85), amount * 0.75);
}

// Screen-space normal variance: how much the shading normal turns across one pixel (0 on flat, well-resolved surfaces)
float OBTNormalVariance(float3 n)
{
    float3 dx = ddx(n), dy = ddy(n);
    return dot(dx, dx) + dot(dy, dy);
}

// Specular anti-aliasing (Kaplanyan & Hoffman / Tokuyoshi): widen the highlight lobe by the normal variance inside the
// pixel, so polished coins, reeded rims and chrome stop sparkling and flashing white as they move or the camera turns.
half OBTSpecAA(half smooth, float variance)
{
    float r = 1.0 - smooth;
    float a2 = r * r * r * r;                       // GGX alpha squared (alpha = perceptual roughness squared)
    a2 = saturate(a2 + min(variance, 0.18));
    return (half)(1.0 - sqrt(sqrt(a2)));
}

half4 OBTShade(float3 posWS, float4 posCS, half3 n, half3 albedo, half metallic, half smooth, half ao, half3 emission, half3 gi, half wrap, half sun = 1.0)
{
    smooth = OBTSpecAA(smooth, OBTNormalVariance(normalize(n)));
    InputData i = (InputData)0;
    i.positionWS = posWS;
    i.positionCS = posCS;
    i.normalWS = normalize(n);
    i.viewDirectionWS = GetWorldSpaceNormalizeViewDir(posWS);
    i.shadowCoord = TransformWorldToShadowCoord(posWS);
    i.normalizedScreenSpaceUV = GetNormalizedScreenSpaceUV(posCS);
    i.shadowMask = half4(1, 1, 1, 1);
    i.bakedGI = gi;

    SurfaceData s = (SurfaceData)0;
    s.albedo = albedo;
    s.metallic = metallic;
    s.smoothness = smooth;
    s.occlusion = ao;
    s.emission = emission;
    s.alpha = 1.0;
    s.normalTS = half3(0, 0, 1);

    half4 c = UniversalFragmentPBR(i, s);
    if (sun != 1.0)
    {
        Light ml = GetMainLight(i.shadowCoord);
        c.rgb += albedo * lerp(1.0, 0.35, metallic) * ml.color * saturate(dot(i.normalWS, ml.direction)) * ml.shadowAttenuation * (sun - 1.0) * 0.9;
    }
    if (wrap > 0.0)
    {
        Light l = GetMainLight(i.shadowCoord);
        half w = saturate((dot(i.normalWS, l.direction) + wrap) / (1.0 + wrap)) - saturate(dot(i.normalWS, l.direction));
        c.rgb += albedo * l.color * max(0.0, w) * 0.45 * l.shadowAttenuation;
    }
    c.rgb = OBTRollOff(c.rgb, metallic);
    c.rgb = OBTFog(c.rgb, posWS);
    return c;
}
#endif
