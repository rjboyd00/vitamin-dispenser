// Orthographic depth renderer. Each pane shares a camera, phase clock, and scale.
const palette={
  left:0x089e9a,right:0x276bc2,drive:0xe3683a,stage:0xad5aab,
  end:0x405972,cradle:0x6d8297,pocket:0xffb649,lip:0x93aab9,ramp:0xc7d5de,bank:0xb6cbd5,
  bed:0x9aafc5,bottle:0xb4d6dc,blank:0xf3bc54,guide:0xb2c5d2,body:0xb2c5d2
};
const d2r=Math.PI/180, clamp=(x,l,h)=>Math.max(l,Math.min(x,h));
const presets={
  all:    [34,28,-36,61,153,201],
  throat: [35,22,-58,76,85,91],
  step:   [35,33,-39,22,112,80],
  side:   [0,0,-35,38,123,130],
  groove: [-90,12,-54,28,58,71],
  outlet: [28,44,-12,15,95,91],
  plan:   [0,90,-34,0,123,69]
};
const pose={
  view:'all',angle:31,tilt:25,zoom:1,dx:0,dy:0,seconds:0,drum:0,
  shell:1,bottle:true,supports:true,stage:true,blanks:false
};
function view(name){
  pose.view=name;
  [pose.angle,pose.tilt]=presets[name];
  pose.dx=pose.dy=0;pose.zoom=1;
}
function offsets(m,t){
  const a=t*m.hz*2*Math.PI;
  return [m.ry*Math.sin(a),m.rz*Math.cos(a-m.beta*d2r)];
}
function coupling(m,t){
  if(m.trigger<0){
    // Illustrate an engagement spanning two rail cycles followed by three off.
    const elapsed=(t*m.hz)%5;
    return elapsed<2 ? m.lever*.5*(1-Math.cos(Math.PI*elapsed)) : 0;
  }
  if(m.trigger>0){
    const error=pose.drum-240;
    return Math.abs(error)<m.trigger ? m.lever*.5*(1+Math.cos(Math.PI*error/m.trigger)) : 0;
  }
  return m.lever;
}
function rasterParts(spec,blanks){
  const combine=spec.g.concat(blanks.p.slice(0,spec.count).map(p=>({k:'blank',p,f:blanks.f,g:0})));
  return combine.map(o=>({...o,p:new Float64Array(o.p),f:new Uint16Array(o.f),s:new Float64Array(o.p.length)}));
}
class Drawing{
  constructor(model,blanks){
    this.model=model;
    this.meshes=rasterParts(model,blanks);
  }
  resize(w,h){
    if(w===this.w&&h===this.h)return;
    this.w=w;this.h=h;
    const n=w*h;
    this.depth=new Float32Array(n);this.ids=new Uint16Array(n);
    this.normals=new Int32Array(n);this.colors=new Uint32Array(n);
    this.ghost=new Float32Array(n);this.mask=new Uint16Array(n);
  }
  project(){
    const {w,h}=this, [,,cy,cz,vw,vh]=presets[pose.view];
    const ca=Math.cos(pose.angle*d2r),sa=Math.sin(pose.angle*d2r),cb=Math.cos(pose.tilt*d2r),sb=Math.sin(pose.tilt*d2r);
    const cr=Math.cos(pose.drum*d2r),sr=Math.sin(pose.drum*d2r);
    const [dy,dz]=offsets(this.model,pose.seconds),ratio=coupling(this.model,pose.seconds);
    const scale=this.scale=Math.min(w/vw,h/vh)*pose.zoom;
    this.depth.fill(-1e5);this.ids.fill(0);this.ghost.fill(-1e5);this.mask.fill(0);
    for(let j=0;j<this.meshes.length;j++){
      const o=this.meshes[j],{k,g,p,f,s}=o;
      if((k==='body'&&pose.shell!==2||k==='guide'&&!pose.shell)||(k==='bottle'||k==='lip')&&!pose.bottle||k==='blank'&&!pose.blanks||
         (k==='bank'||k==='bed')&&!pose.supports||(k==='drive'||k==='stage')&&!pose.stage)continue;
      // The cutaway omits the near bank. Its partner and the fixed toe remain.
      if(pose.view==='groove'&&['end','pocket','cradle','ramp'].includes(k))continue;
      if(pose.view==='groove'&&k==='bank'&&p[1]>-22)continue;
      if(pose.view==='plan'&&['bottle','lip','body','guide','blank'].includes(k))continue;
      if(k==='bank'&&pose.view!=='groove'&&pose.shell!==2&&p[0]*ca>.00001)continue;
      const ghost=k==='body'||k==='guide'||k==='bottle';
      for(let i=0;i<p.length;i+=3){
        let x=p[i],y=p[i+1],z=p[i+2];
        if(g===1||g===2){y+=dy;z+=dz}
        if(g===3){y+=dy*ratio;z+=dz*ratio}
        if(g===4){const X=x*cr+z*sr;z=z*cr-x*sr;x=X}
        y-=cy;z-=cz;
        const u=x*ca+y*sa;
        s[i]=w*(.5+pose.dx)+scale*(y*ca-x*sa);
        s[i+1]=h*(.5+pose.dy)+scale*(u*sb-z*cb);
        s[i+2]=scale*(u*cb+z*sb);
      }
      for(let i=0;i<f.length;i+=3)this.triangle(s,3*f[i],3*f[i+1],3*f[i+2],j+1,palette[k],ghost);
    }
  }
  triangle(s,i,j,k,id,base,glaze){
    const ax=s[i],ay=s[i+1],az=s[i+2];
    const x=s[j]-ax,y=s[j+1]-ay,z=s[j+2]-az;
    const u=s[k]-ax,v=s[k+1]-ay,r=s[k+2]-az;
    const nz=u*y-v*x;
    if(nz<1e-6)return;
    const lx=Math.max(0,Math.ceil(Math.min(ax,s[j],s[k]))),hx=Math.min(this.w-1,Math.floor(Math.max(ax,s[j],s[k])));
    const ly=Math.max(0,Math.ceil(Math.min(ay,s[j+1],s[k+1]))),hy=Math.min(this.h-1,Math.floor(Math.max(ay,s[j+1],s[k+1])));
    if(lx>hx||ly>hy)return;
    const nx=v*z-r*y,ny=r*x-u*z;
    const inv=1/Math.sqrt(nx*nx+ny*ny+nz*nz);
    const normal=((127+127*nx*inv)<<16)|((127+127*ny*inv)<<8)|((127+127*nz*inv)|0);
    const lit=.73+.31*(-.33*nx-.76*ny+.53*nz)*inv+.16*nz*inv;
    const rgb=(Math.min(255,(base>>16)*lit)<<16)|(Math.min(255,((base>>8)&255)*lit)<<8)|(Math.min(255,(base&255)*lit)|0);
    const buf=glaze?this.ghost:this.depth,ids=glaze?this.mask:this.ids;
    for(let sy=ly;sy<=hy;sy++){
      const ry=sy-ay,first=ry*u,second=-ry*x;
      let pos=sy*this.w+lx;
      for(let sx=lx;sx<=hx;sx++,pos++){
        const rx=sx-ax,b=first-rx*v,c=second+rx*y;
        if(b<-.00001||c<-.00001||b+c>nz+.00001)continue;
        const d=az+(b*z+c*r)/nz;
        if(d<buf[pos])continue;
        buf[pos]=d;ids[pos]=id;
        if(!glaze){this.normals[pos]=normal;this.colors[pos]=rgb}
      }
    }
  }
  render(w,h,pixels){
    this.resize(w,h);
    this.project();
    const {depth,ids,normals,colors,ghost,mask}=this,dirs=[1,-1,w,-w];
    for(let p=0;p<w*h;p++){
      const id=ids[p],gid=mask[p],index=p*4;
      if(!id&&!gid){pixels[index+3]=0;continue}
      let r=245,g=249,b=251,a=255;
      if(id){
        const color=colors[p],n=normals[p];
        let shade=1;
        for(let j=0;j<4;j++){
          const q=p+dirs[j];
          if(q<0||q>=w*h)continue;
          if(ids[q]!==id){
            if(depth[p]>=depth[q]-1)shade=Math.min(shade,.74);
          }else{
            const m=normals[q];
            if(m!==n){
              const dx=(m>>16)-(n>>16),dy=((m>>8)&255)-((n>>8)&255),dz=(m&255)-(n&255);
              if(dx*dx+dy*dy+dz*dz>5700)shade=Math.min(shade,.8);
            }
          }
        }
        r=(color>>16)*shade;g=((color>>8)&255)*shade;b=(color&255)*shade;
      }
      if(gid&&ghost[p]>depth[p]){
        let edge=mask[p-1]!==gid||mask[p+1]!==gid||mask[p-w]!==gid||mask[p+w]!==gid;
        if(this.meshes[gid-1].k==='body'&&id)edge=false;
        if(!id){r=66;g=126;b=148;a=edge?126:32}
        else{
          const mix=edge?.38:.1;
          r+=(42-r)*mix;g+=(112-g)*mix;b+=(136-b)*mix;
        }
      }
      pixels[index]=r;pixels[index+1]=g;pixels[index+2]=b;pixels[index+3]=a;
    }
  }
}
