Shader "Ziptide/FlightGauge"
{
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" }
        Pass
        {
            Tags { "LightMode"="SRPDefaultUnlit" }
            Cull Off
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile_instancing
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            struct InputDataGauge
            {
                float3 pos : POSITION;
                half4 tint : COLOR;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };
            struct GaugeOut
            {
                float4 pos : SV_POSITION;
                half4 tint : TEXCOORD0;
                UNITY_VERTEX_OUTPUT_STEREO
            };
            GaugeOut Vert(InputDataGauge v)
            {
                GaugeOut o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                o.pos=TransformObjectToHClip(v.pos);
                o.tint=v.tint;
                return o;
            }
            half4 Frag(GaugeOut i) : SV_Target { return i.tint; }
            ENDHLSL
        }
    }
}
