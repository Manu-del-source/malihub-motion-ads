import React from 'react';
import {AbsoluteFill, Composition, Img, interpolate, registerRoot, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';

type Product={name:string; image:string; detail:string};
type Props={brand:string;accent:string;headline:string;cta:string;products:Product[];seconds:number};
const defaults:Props={brand:'Example',accent:'#146B52',headline:'Discover more.',cta:'Explore the collection',seconds:12,products:[{name:'Product',image:'product.png',detail:'Explore the details'}]};
const clamp={extrapolateLeft:'clamp',extrapolateRight:'clamp'} as const;
const Commerce:React.FC<Props>=({brand,accent,headline,cta,products,seconds})=>{
 const frame=useCurrentFrame(),{fps,width,height}=useVideoConfig(),t=frame/fps;
 const end=seconds-2.3;const active=Math.min(products.length-1,Math.max(0,Math.floor((t-2)/(end-2)*products.length)));
 const local=(t-2)-(end-2)*active/products.length;
 const enter=spring({frame:Math.max(0,local*fps),fps,config:{damping:18,stiffness:110,mass:.8}});
 const phase=t<2?'hook':t>=end?'brand':'product';const p=products[active];
 const stage=width/1080;
 return <AbsoluteFill style={{background:phase==='product'?'#E8EFEA':accent,color:phase==='product'?'#122D25':'white',fontFamily:'Arial, sans-serif',overflow:'hidden'}}>
 <div style={{position:'absolute',width:1080,height:1920,left:0,top:0,transformOrigin:'top left',transform:`scale(${stage})`}}>
 <div style={{position:'absolute',top:135,left:80,fontSize:30,letterSpacing:7,fontWeight:700}}>{brand.toUpperCase()}</div>
 {phase==='hook'&&<><div style={{position:'absolute',top:320,left:80,right:80,fontSize:112,fontWeight:750,letterSpacing:-6,transform:`translateY(${interpolate(t,[0,.7],[90,0],clamp)}px)`,opacity:interpolate(t,[0,.4],[0,1],clamp)}}>{headline}</div>
 {products.slice(0,3).map((product,i)=><div key={i} style={{position:'absolute',width:330,height:330,top:980+Math.abs(i-1)*60,left:375+(i-1)*250,borderRadius:36,background:'white',boxShadow:'0 30px 70px #0003',transform:`translateY(${interpolate(t,[.2+i*.12,1.1],[410,0],clamp)}px) rotate(${(i-1)*12}deg)`,overflow:'hidden'}}><Img src={staticFile(product.image)} style={{width:'100%',height:'100%',objectFit:'contain'}}/></div>)}</>}
 {phase==='product'&&<><div style={{position:'absolute',top:280,left:80,right:80,fontSize:74,fontWeight:750,letterSpacing:-3,opacity:enter,transform:`translateY(${60*(1-enter)}px)`}}>{p.detail}</div>
 <div style={{position:'absolute',top:535,left:105,width:870,height:870,perspective:1600}}>
 <div style={{position:'absolute',inset:0,borderRadius:52,background:'#fff',boxShadow:'0 55px 100px #16382c26',overflow:'hidden',transform:`translateX(${(1-enter)*720}px) rotateY(${(1-enter)*-28}deg) rotateZ(${(1-enter)*9}deg) scale(${.83+.17*enter})`,clipPath:`inset(0 ${Math.max(0,100*(1-enter))}% 0 0 round 52px)`}}>
 <Img src={staticFile(p.image)} style={{width:'100%',height:'100%',objectFit:'contain'}}/></div></div>
 <div style={{position:'absolute',top:1490,left:105,fontSize:45,fontWeight:650}}>{p.name}</div>
 <div style={{position:'absolute',top:1650,left:105,width:870,height:12,borderRadius:6,background:'#CDDCD4'}}><div style={{height:12,width:`${100*active/products.length+100/products.length*Math.max(0,Math.min(1,local/((end-2)/products.length)))}%`,background:accent,borderRadius:6}}/></div></>}
 {phase==='brand'&&<><div style={{position:'absolute',top:650,left:80,right:80,textAlign:'center',fontSize:135,fontWeight:750,letterSpacing:-7,transform:`scale(${spring({frame:Math.round((t-end)*fps),fps,config:{damping:16}})})`}}>{brand}</div><div style={{position:'absolute',top:940,left:110,right:110,textAlign:'center',fontSize:47,fontWeight:650,padding:40,background:'white',borderRadius:55,color:accent}}>{cta}</div></>}
 </div>
 </AbsoluteFill>
};
const Root=()=> <Composition id="CommerceMotion" component={Commerce} width={1080} height={1920} fps={30} durationInFrames={360} defaultProps={defaults} calculateMetadata={({props})=>{if(!props.products.length||props.seconds<6||props.seconds>60)throw new Error('Require products and 6–60 seconds');return {durationInFrames:Math.round(props.seconds*30)}}}/>;
registerRoot(Root);
