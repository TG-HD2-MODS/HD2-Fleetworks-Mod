// Room light without lamps, written by fill.py: the whole part of u says which material lies under the sheet, v how much
// light its face gets.
#include "hellforge_shader_transparent.hlsli"

static const float3 kTint[11] = {
    float3(1.129, 0.975, 0.865), // art
    float3(1.031, 0.997, 0.934), // deck
    float3(1.014, 1.001, 0.953), // deck_white
    float3(1.265, 0.971, 0.507), // deck_yellow
    float3(1.134, 0.974, 0.866), // gear
    float3(1.037, 0.997, 0.924), // machinery
    float3(1.168, 0.938, 1.121), // soft
    float3(1.011, 1.001, 0.959), // steel
    float3(1.036, 0.999, 0.906), // wall_dark
    float3(1.032, 1.000, 0.910), // wall_light
    float3(1.283, 0.966, 0.506), // wall_yellow
};

Out main(In i)
{
    float2 uv = hf_uv(i);
    uint kind = min((uint)max(uv.x, 0.0), 10u);
    return hf_transparent(i, kTint[kind] * max(uv.y, 0.0) * 0.4, hf_opacity());
}
