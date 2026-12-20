Shader "Ziptide/MossPanorama"
{
    Properties { _BaseMap("Dusk",2D)="black"{} }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Geometry+501" }
        Pass
        {
            Cull Front ZWrite Off ZTest LEqual
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);
            struct Attributes {float3 pos:POSITION; UNITY_VERTEX_INPUT_INSTANCE_ID};
            struct V {float4 pos:SV_POSITION; float3 dir:TEXCOORD0; UNITY_VERTEX_OUTPUT_STEREO};
            V vert(Attributes a)
            {
                V o;
                UNITY_SETUP_INSTANCE_ID(a);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                o.dir=TransformObjectToWorldDir(a.pos);
                o.pos=TransformObjectToHClip(a.pos);
                #if UNITY_REVERSED_Z
                o.pos.z=0.00001*o.pos.w;
                #else
                o.pos.z=0.99999*o.pos.w;
                #endif
                return o;
            }
            half4 frag(V i):SV_Target
            {
                // One painted giant at the same bearing as the orbital approach.
                float3 d=normalize(i.dir);
                float u=atan2(dot(d.xz,float2(.859,-.511)),dot(d.xz,float2(.511,.859)));
                float h=asin(clamp(d.y,-1,1));
                float2 uv=float2(.544+u*.42,.173+h*.77);
                half3 paint=SAMPLE_TEXTURE2D(_BaseMap,sampler_BaseMap,clamp(uv,.01,.99)).rgb;
                // Continue the left cloud bank behind the viewer; exclude skyline and lower right stamp.
                float back=.155+.107*sin(3*u+.55*h);
                half3 clouds=SAMPLE_TEXTURE2D(_BaseMap,sampler_BaseMap,float2(back,clamp(.23+h*.63,.215,.97))).rgb;
                float panel=smoothstep(.018,.147,uv.x)*(1-smoothstep(.82,.917,uv.x));
                half3 sky=lerp(clouds,paint,panel);
                sky=lerp(half3(.044,.069,.05),sky,smoothstep(.17,.235,uv.y));
                sky=lerp(sky,half3(.022,.049,.047),smoothstep(.80,1.06,uv.y));
                return half4(sky,1);
            }
            ENDHLSL
        }
    }
}
