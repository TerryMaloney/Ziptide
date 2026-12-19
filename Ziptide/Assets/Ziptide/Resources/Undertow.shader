Shader "Ziptide/Undertow"
{
    Properties
    {
        _Ocean("Water",Color)=(.03,.47,.62,1)
        _Sky("Sky",Color)=(.15,.25,.65,1)
        _Surge("Closure",Range(0,1))=0
        _Notes("Foundry",Vector)=(0,0,0,0)
        _Energy("Motion",Range(0,1))=1
        _Phase("Phase",Float)=0
        _Presence("Presence",Range(0,1))=0
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Overlay+50" "RenderType"="Transparent" }
        Pass
        {
            Tags { "LightMode"="SRPDefaultUnlit" }
            Cull Off ZWrite Off ZTest Always
            Blend SrcAlpha OneMinusSrcAlpha
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile_instancing
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            CBUFFER_START(UnityPerMaterial)
                half4 _Ocean, _Sky;
                float _Surge, _Phase, _Presence, _Energy;
                float4 _Notes;
            CBUFFER_END
            struct InputTide { float3 pos:POSITION; float2 uv:TEXCOORD0; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct OutputTide
            {
                float4 pos:SV_POSITION;
                float4 field:TEXCOORD0;
                float4 stars:TEXCOORD1;
                UNITY_VERTEX_OUTPUT_STEREO
            };
            OutputTide Vert(InputTide v)
            {
                OutputTide o;
                UNITY_SETUP_INSTANCE_ID(v);
                UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO(o);
                o.pos=TransformObjectToHClip(v.pos);
                float a=v.uv.x*6.2831853;
                float r=v.uv.y;
                float p=_Phase;
                float edge=saturate(10*r)*saturate(10*(1-r));
                float wave=sin(3*a+6*r-p)*.015+sin(7*a-19*r+1.7*p)*.007;
                float d=r+edge*wave;
                o.field=float4(d,r,v.uv.x,edge);
                o.stars=float4(sin(9*a+32*r-p),cos(5*a-41*r+1.6*p),
                    sin(13*a+63*r-2*p),sin(3*a-7*r+p));
                return o;
            }
            // Thin ridges with a soft shoulder. All angular sine work is vertex-side.
            half ridge(float d,float w)
            {
                float t=abs(d)/w;
                return rcp(1+t*t);
            }
            half4 Frag(OutputTide i):SV_Target
            {
                float d=i.field.x, r=i.field.y, a=i.field.z, edge=i.field.w;
                float s=_Surge;
                float boundary=lerp(.36,-.10,s);
                float dist=d-boundary;
                float veil=smoothstep(-.045,.045,dist);
                half crest=ridge(dist,.0035)+.39*ridge(dist,.023);
                half foam=ridge(dist-.021-.006*i.stars.x,.0018);
                float plasma=.48*i.stars.x+.32*i.stars.y+.2*i.stars.z;
                float filament=abs(frac(d*23+.31*plasma+_Phase*.25)-.5);
                half silk=ridge(filament,.048)*edge;
                float dial=lerp(.225,.112,s);
                float notch=abs(frac(a*24+.09*_Phase)-.5);
                half arc=ridge(r-dial,.0019)*smoothstep(.05,.11,notch);
                half ticks=ridge(r-dial-.012,.004)*ridge(notch-.22,.043);
                half inner=ridge(r-dial+.012,.00095);
                half halo=ridge(r-dial,.027);
                half3 sea=lerp(_Ocean.rgb,_Sky.rgb,saturate(.5+.46*i.stars.w));
                half3 col=half3(.003,.009,.029)+sea*(.045+.05*plasma+.10*silk+.13*halo);
                col+=half3(.36,.94,1)*(crest+.42*foam+.19*inner+.22*arc);
                col+=half3(1,.49,.14)*(.68*arc+.85*ticks);
                col+=sea*(.09+.21*silk)*ridge(dist-.08,.1);
                // Three answering threads weave around the original aperture. No camera roll.
                float strand=r-dial-.031-.008*i.stars.w;
                half3 echo=half3(ridge(strand,.004),ridge(strand-.021,.004),ridge(strand-.042,.004));
                half signal=dot(echo,_Notes.xyz)*_Energy;
                half3 fire=lerp(half3(.10,.76,.84),half3(1,.53,.18),saturate(.5+.5*i.stars.x));
                col+=fire*signal*.78;
                // Concentric wakes converge on the existing three-note crest. Never rotate the view.
                float approach=smoothstep(.02,.82,s);
                float path=frac(3.2*r+.075*plasma+.26*_Phase+approach*.61);
                half wake=ridge(path-.5,.027)*edge*_Energy;
                half veins=ridge(abs(frac(a*48+.19*plasma)-.5),.055)*edge;
                half scatter=(wake*(.24+.65*veins)+veins*silk*.68)*(.3+.7*approach);
                col+=lerp(half3(.075,.45,.85),half3(.94,.69,.25),signal)*scatter;
                col+=half3(.18,.39,.42)*ridge(dist+.028,.016)*_Energy;
                // Three locks resolve into radial streaks as the passage opens. The
                // destination peels them back with the same surge, without camera roll.
                half hinges=ridge(abs(frac(a*3+.5)-.5),.036);
                half index=ridge(r-dial-.064,.017)*hinges;
                half stream=ridge(abs(frac(a*36+.13*plasma)-.5),.065);
                half speed=smoothstep(.34,.91,s)*edge*_Energy;
                half tail=smoothstep(.08,.82,frac(r*2.4-_Phase*.62+plasma*.34));
                half rush=speed*stream*tail;
                col+=half3(.98,.60,.19)*index*(1-s)+half3(.24,.65,.89)*rush;
                col*=lerp(.72,1,_Energy);
                float cover=saturate(veil+crest+foam+arc+ticks+inner+halo*.24+signal+scatter+index*(1-s)+rush);
                return half4(saturate(col),cover*_Presence);
            }
            ENDHLSL
        }
    }
}
