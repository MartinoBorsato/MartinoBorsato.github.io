import {NodeIO} from '@gltf-transform/core';import {ALL_EXTENSIONS} from '@gltf-transform/extensions';import draco3d from 'draco3dgltf';import fs from 'fs';
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'draco3d.decoder':await draco3d.createDecoderModule()});
const doc=await io.read('LHCb.glb');const root=doc.getRoot();
// flatten: per scene name -> triangles in world space
const out={};let tot=0;fs.mkdirSync('parts',{recursive:true});
const T=(m,p)=>[m[0]*p[0]+m[4]*p[1]+m[8]*p[2]+m[12],m[1]*p[0]+m[5]*p[1]+m[9]*p[2]+m[13],m[2]*p[0]+m[6]*p[1]+m[10]*p[2]+m[14]];
root.listScenes().forEach((s,si)=>{const pos=[],idx=[];let lo=[1e9,1e9,1e9],hi=[-1e9,-1e9,-1e9];
 s.traverse(n=>{const me=n.getMesh();if(!me)return;const w=n.getWorldMatrix();for(const pr of me.listPrimitives()){const a=pr.getAttribute('POSITION'),ix=pr.getIndices();const base=pos.length/3;const e=[0,0,0];for(let i=0;i<a.getCount();i++){a.getElement(i,e);const q=T(w,e);pos.push(...q);for(let k=0;k<3;k++){lo[k]=Math.min(lo[k],q[k]);hi[k]=Math.max(hi[k],q[k])}}
 if(ix)for(let i=0;i<ix.getCount();i++)idx.push(base+ix.getScalar(i));else for(let i=0;i<a.getCount();i++)idx.push(base+i)}});
 tot+=idx.length/3;fs.writeFileSync(`parts/${si}.pos`,Buffer.from(new Float32Array(pos).buffer));fs.writeFileSync(`parts/${si}.idx`,Buffer.from(new Uint32Array(idx).buffer));
 out[si]={name:s.getName(),tri:idx.length/3,lo:lo.map(x=>Math.round(x)),hi:hi.map(x=>Math.round(x))};console.log(si,s.getName(),idx.length/3,out[si].lo.join(','),'|',out[si].hi.join(','))});
fs.writeFileSync('parts/index.json',JSON.stringify(out));console.log('total',tot)
