import sys,struct,zipfile
from pathlib import Path
z=zipfile.ZipFile(sys.argv[1]);b=z.read('classes.dex');u32=lambda o:struct.unpack_from('<I',b,o)[0];u16=lambda o:struct.unpack_from('<H',b,o)[0];u=lambda o:(lambda a: a)(uleb(o))
def uleb(o):
 val=0;k=0
 while True:
  x=b[o];o+=1;val|=(x&127)<<k;k+=7
  if x<128:return val,o
names=[];sn,so,tn,to,pn,po,fn,fo,mn,mo,cn,co=struct.unpack_from('<12I',b,56)
for i in range(sn):n,o=uleb(u32(so+4*i));names.append(b[o:o+n].decode())
types=[names[u32(to+i*4)] for i in range(tn)];pr=[]
for j in range(pn):
 sh,r,ps=struct.unpack_from('<III',b,po+12*j);params=[types[u16(ps+4+2*i)] for i in range(u32(ps))] if ps else [];pr.append((types[r],params))
methods=[(types[u16(mo+i*8)],names[u32(mo+i*8+4)],pr[u16(mo+i*8+2)]) for i in range(mn)];decoded=0;methodcount=0
for k in range(cn):
 o=u32(co+32*k+24);sizes=[]
 for _ in range(4):v,o=uleb(o);sizes.append(v)
 for group,num in enumerate(sizes):
  idx=0
  for _ in range(num):
   diff,o=uleb(o);idx+=diff;fl,o=uleb(o)
   if group<2:continue
   cp,o=uleb(o);regs,ins,outs,tr,debug,sz=struct.unpack_from('<4H2I',b,cp);a=struct.unpack_from('<%dH'%sz,b,cp+16);owner,name,(ret,params)=methods[idx];assert ins==sum(1+(s in ('D','J')) for s in params)+(not fl&8)
   start=set();target=[];i=0;prev=None;result=None
   while i<sz:
    start.add(i);code=a[i]&255;v=a[i]>>8;rr=[];lng=1
    if code in (2,5,8):rr=[v,a[i+1]];lng=2
    elif code in (10,11,12):assert prev in (116,117,118,119,120) and result!='V' and code==(12 if result[0] in 'L[' else 11 if result in ('D','J') else 10);rr=[v]
    elif code in (13,15,17):rr=[v]
    elif code==14:pass
    elif code in (0x14,0x18):rr=[v];lng=3 if code==0x14 else 5
    elif code in (26,28,31,34):rr=[v];lng=2;assert a[i+1]<(sn if code==26 else tn)
    elif code in (32,35):rr=[v&15,v>>4];lng=2;assert a[i+1]<tn
    elif code in (0x29,0x32,0x33,0x38,0x39):
     j=struct.unpack('<h',struct.pack('<H',a[i+1]))[0];target.append(i+j);lng=2;rr=[] if code==0x29 else [v&15,v>>4] if code in (0x32,0x33) else [v]
    elif code in (0x4b,0x95,0x96,0x97):rr=[v,a[i+1]&255,a[i+1]>>8];lng=2
    elif 0x52<=code<=0x6d:rr=[v&15,v>>4] if code<0x60 else [v];lng=2;assert a[i+1]<fn
    elif 116<=code<=120:
     _,_,(result,callee)=methods[a[i+1]];assert v==sum(1+(s in ('D','J')) for s in callee)+(code!=119) and v<=outs;rr=list(range(a[i+2],a[i+2]+v));lng=3
    else:raise ValueError((owner,name,i,code))
    assert all(0<=r<regs for r in rr);prev=code;i+=lng;decoded+=1
   assert i==sz and all(t in start for t in target)
   if tr:
    base=cp+16+sz*2+(sz%2)*2;ch=base+tr*8
    for n in range(tr):
     st,length,ha=struct.unpack_from('<IHH',b,base+8*n);assert st in start and (st+length in start or st+length==sz);count,pos=uleb(ch+ha);assert count==1;t,pos=uleb(pos);handler,pos=uleb(pos);assert handler in start and t<tn and a[handler]&255==13
   methodcount+=1
print('Verified',decoded,'instructions across',methodcount,'methods, including call signatures, register indices, branch targets and exception handlers')
