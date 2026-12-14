import json,struct as st,hashlib,zlib,re,collections
from pathlib import Path
P=Path(__file__).resolve().parents[1]/'build';classes=json.loads((P/'ir.json').read_text());pack=lambda f,*n:st.pack('<'+f,*n);U=lambda x:pack('I',x);H=lambda x:pack('H',x);align=lambda n:(n+3)&~3

def uleb(x):
 assert x>=0;r=[]
 while x>=128:r.append((x&127)|128);x>>=7
 return bytes(r+[x])
def desc(n):return n if n.startswith('[') else 'L'+n+';'
def split(d):
 args,r=d[1:].split(')');a=tuple(re.findall(r'\[*(?:L[^;]+;|[IJZBSCFD])',args));assert ''.join(a)==args;return r,a
def short(t):return 'L' if t[0] in 'L[' else t[0]
def width(t):return 2 if t[0] in 'JD' else 1
T={'[I','Landroid/webkit/JavascriptInterface;'};S=set();F=set();M=set();Pr=set()
def field(o,n,d):F.add((desc(o),n,d));T.update([desc(o),d]);S.add(n)
def meth(o,n,d):M.add((desc(o),n,d));T.add(desc(o));S.add(n);r,a=split(d);T.add(r);T.update(a);Pr.add((r,a));S.add(''.join(short(t) for t in (r,*a)))
for ac,cl,su,ifs,fs,ms in classes:
 T.update(map(desc,[cl,su,*ifs]));
 for _,n,d,v in fs:
  field(cl,n,d)
  if isinstance(v,str):S.add(v)
 for _,n,d,ml,stk,code,tries,ann in ms:
  meth(cl,n,d)
  for _,_,_,t in tries:T.add(desc(t))
  for op,fr,*a in code:
   if op.startswith('INVOKE'):meth(*a)
   elif op in ['GETFIELD','PUTFIELD','GETSTATIC','PUTSTATIC']:field(*a)
   elif op in ['NEW','CHECKCAST','INSTANCEOF']:T.add(desc(a[0]))
   elif op=='LDC' and a[0]=='String':S.add(a[1])
   elif op=='LDC' and a[0]=='type':T.add(a[1])
S.update(T)
def indexed(items,key=None):return {v:i for i,v in enumerate(sorted(items,key=key))}
si=indexed(S);ti=indexed(T,si.get);pi=indexed(Pr,lambda p:(ti[p[0]],tuple(ti[t] for t in p[1])));fi=indexed(F,lambda f:(ti[f[0]],si[f[1]],ti[f[2]]));mi=indexed(M,lambda m:(ti[m[0]],si[m[1]],pi[split(m[2])]));classes.sort(key=lambda c:ti[desc(c[1])]);assert all(s.isascii() for s in S)
static_private={(desc(c[1]),m[1],m[2]) for c in classes for m in c[5] if m[0]&2}

def compilemethod(cl,m):
 acc,name,ds,nlocal,nstack,ir,tries,ann=m
 inputs=(([desc(cl)] if not acc&8 else [])+list(split(ds)[1]));ins=sum(map(width,inputs));L=3;B=L+nlocal;end=B+nstack;regs=end+ins;front=[];labels={};fix=[];maxout=0
 def op(*args):front.extend(args)
 def mov(k,d,s):op((0x08 if k[0] in 'AL[' else 0x05 if k[0] in 'JD' else 0x02)|(d<<8),s)
 ofs=0
 for t in inputs:mov(t,L+ofs,end+ofs);ofs+=width(t)
 def const(v,k):op(0x14|v<<8,k&65535,(k>>16)&65535)
 handlers={tr[2] for tr in tries}
 for i,(insn,stack,*v) in enumerate(ir):
  labels[i]=len(front);sp=B+sum(map(width,stack));top=sp-1;last=stack[-1:] or 'I'
  if i in handlers:op(0x0d|B<<8)
  if insn in ['LABEL','POP']:continue
  if insn in ('ALOAD','ILOAD'):mov(insn[0],sp,L+v[0]);continue
  if insn in ('ASTORE','ISTORE'):mov(insn[0],L+v[0],top);continue
  if insn=='DUP':mov(last,sp,sp-width(last));continue
  if insn in ('IAND','IOR','IXOR'):
   bitop={'IAND':0x95,'IOR':0x96,'IXOR':0x97}[insn]
   op(bitop | (sp-2)<<8, (sp-2) | (top<<8));continue
  if insn=='ICONST_M1':const(sp,-1);continue
  if insn=='SIPUSH':const(sp,v[0]);continue
  if insn.startswith('ICONST_'):const(sp,int(insn[7:]));continue
  if insn in ('ACONST_NULL','BIPUSH','FCONST_1'):const(sp,0 if insn=='ACONST_NULL' else 0x3f800000 if insn=='FCONST_1' else v[0]);continue
  if insn=='LDC':
   kind,val=v
   if kind=='String':op(0x1a|sp<<8,si[val])
   elif kind=='type':op(0x1c|sp<<8,ti[val])
   elif kind=='Long':
    z=val&0xffffffffffffffff;op(0x18|sp<<8,*[(z>>(16*j))&65535 for j in range(4)])
   elif kind=='Integer':const(sp,val)
   else:raise ValueError(v)
   continue
  if insn in ('NEW','CHECKCAST'):op((0x22 if insn=='NEW' else 0x1f)|((sp if insn=='NEW' else top)<<8),ti[desc(v[0])]);continue
  if insn=='INSTANCEOF':mov('A',1,top);op(0x20|1<<12,ti[desc(v[0])]);mov('I',top,0);continue
  if insn=='NEWARRAY':assert v==[10];mov('I',1,top);op(0x23|1<<12,ti['[I']);mov('A',top,0);continue
  if insn=='IASTORE':op(0x4b|top<<8,(sp-3)|((sp-2)<<8));continue
  if insn in ('GETFIELD','PUTFIELD','GETSTATIC','PUTSTATIC'):
   o,n,t=v;idx=fi[desc(o),n,t];delta={'J':1,'D':1,'L':2,'[':2,'Z':3,'B':4,'C':5,'S':6}.get(t[0],0)
   if insn=='GETSTATIC':op((0x60+delta)|sp<<8,idx)
   elif insn=='PUTSTATIC':op((0x67+delta)|(sp-width(t))<<8,idx)
   elif insn=='GETFIELD':mov('A',1,top);op((0x52+delta)|(1<<12),idx);mov(t,top,0)
   else:mov('A',2,sp-width(t)-1);mov(t,0,sp-width(t));op((0x59+delta)|(2<<12),idx)
   continue
  if insn.startswith('INVOKE'):
   o,n,d=v;key=(desc(o),n,d);ret,args=split(d);argc=sum(map(width,args))+(insn!='INVOKESTATIC');maxout=max(maxout,argc);start=sp-argc
   call={'INVOKESTATIC':0x77,'INVOKEVIRTUAL':0x74,'INVOKEINTERFACE':0x78,'INVOKESPECIAL':0x76 if n=='<init>' or key in static_private else 0x75}[insn];op(call|argc<<8,mi[key],start if argc else 0)
   if ret!='V':op((0x0c if ret[0] in 'L[' else 0x0b if width(ret)==2 else 0x0a)|start<<8)
   continue
  if insn=='GOTO':fix.append((len(front),v[0],1));op(0x29,0);continue
  if insn in ('IFEQ','IFNE','IFNONNULL','IFNULL'):fix.append((len(front),v[0],1));op((0x38 if insn in ('IFEQ','IFNULL') else 0x39)|top<<8,0);continue
  if insn in ('IF_ACMPEQ','IF_ACMPNE'):mov('A',0,sp-2);mov('A',1,top);fix.append((len(front),v[0],1));op((0x32 if insn=='IF_ACMPEQ' else 0x33)|1<<12,0);continue
  if insn in ('RETURN','ARETURN','IRETURN'):op(0x0e if insn=='RETURN' else (0x11 if insn=='ARETURN' else 0x0f)|top<<8);continue
  raise ValueError(insn)
 for off,dst,pos in fix:
  diff=labels[dst]-off;assert diff and -32768<=diff<=32767;front[off+pos]=diff&65535
 b=pack('4H2I',regs,ins,maxout,len(tries),0,len(front))+pack('H'*len(front),*front)
 if tries:
  if len(front)&1:b+=H(0)
  chains=uleb(len(tries));tb=b''
  for a,e,h,t in tries:
   tb+=pack('IHH',labels[a],labels[e]-labels[a],len(chains));chains+=b'\x01'+uleb(ti[desc(t)])+uleb(labels[h]);
  b+=tb+chains
 return b

sizes=[(1,si,4),(2,ti,4),(3,pi,12),(4,fi,8),(5,mi,8),(6,classes,32)];sections={0:(1,0)};base=112
for ty,items,sz in sizes:sections[ty]=(len(items),base);base+=len(items)*sz
buf=bytearray(base);mapdata={};
def add(typ,b,alignment=1):
 while len(buf)%alignment:buf.append(0)
 off=len(buf);buf.extend(b)
 if typ not in sections:sections[typ]=(1,off)
 else:sections[typ]=(sections[typ][0]+1,sections[typ][1])
 return off
def put(ty,i,sz,b):p=sections[ty][1]+i*sz;assert len(b)==sz;buf[p:p+sz]=b
for v,i in si.items():put(1,i,4,U(add(0x2002,uleb(len(v))+v.encode()+b'\0')))
for v,i in ti.items():put(2,i,4,U(si[v]))
lists={p[1] for p in pi}|{tuple(map(desc,c[3])) for c in classes};lo={():0}
for a in sorted(lists):
 if a:lo[a]=add(0x1001,U(len(a))+b''.join(H(ti[t]) for t in a),4)
for (r,a),i in pi.items():put(3,i,12,pack('3I',si[''.join(short(t) for t in (r,*a))],ti[r],lo[a]))
for (o,n,d),i in fi.items():put(4,i,8,pack('HHI',ti[o],ti[d],si[n]))
for (o,n,d),i in mi.items():put(5,i,8,pack('HHI',ti[o],pi[split(d)],si[n]))
codeoff={}
for _,cl,_,_,fs,ms in classes:
 for m in ms:codeoff[(cl,m[1],m[2])]=add(0x2001,compilemethod(cl,m),4)
anno=add(0x2004,b'\x01'+uleb(ti['Landroid/webkit/JavascriptInterface;'])+b'\0');aset=add(0x1003,U(1)+U(anno),4);dirs={}
for _,cl,_,_,_,ms in classes:
 annot=sorted(mi[desc(cl),m[1],m[2]] for m in ms if m[7]);dirs[cl]=add(0x2006,pack('4I',0,0,len(annot),0)+b''.join(pack('2I',i,aset) for i in annot),4) if annot else 0
sv={}
def enc(v,d):
 if d=="Z":return bytes([0x1f | (int(bool(v))<<5)])
 if v is None:
  if d[0] in 'L[':return b'\x1e'
  if d=='Z':return b'\x1f'
  v=0
 if isinstance(v,str):x=si[v];sz=max(1,(x.bit_length()+7)//8);return bytes([0x17+(sz-1)*32])+x.to_bytes(sz,'little')
 return b'\x64'+pack('i',v)
for _,cl,_,_,fs,ms in classes:
 vals=sorted((fi[desc(cl),n,d],d,v) for acc,n,d,v in fs if acc&8)
 while vals and vals[-1][2] is None:vals.pop()
 sv[cl]=add(0x2005,uleb(len(vals))+b''.join(enc(v,d) for _,d,v in vals)) if vals else 0
for j,(acc,cl,sup,ifs,fs,ms) in enumerate(classes):
 fieldg=[[],[]];methodg=[[],[]]
 for a,n,d,v in fs:fieldg[0 if a&8 else 1].append((fi[desc(cl),n,d],a))
 for m in ms:
  a,n,d=m[:3];ctor=n in ('<init>','<clinit>');a|=0x10000 if ctor else 0;methodg[0 if ctor or a&10 else 1].append((mi[desc(cl),n,d],a,codeoff[cl,n,d]))
 groups=fieldg+methodg;b=b''.join(uleb(len(g)) for g in groups)
 for g in groups:
  prev=0
  for ix,*rest in sorted(g):b+=uleb(ix-prev)+b''.join(uleb(v) for v in rest);prev=ix
 co=add(0x2000,b);put(6,j,32,pack('8I',ti[desc(cl)],acc&~0x20,ti[desc(sup)],lo[tuple(map(desc,ifs))],0xffffffff,dirs[cl],co,sv[cl]))
while len(buf)%4:buf.append(0)
mp=len(buf);sections[0x1000]=(1,mp);buf.extend(U(len(sections))+b''.join(pack('HHII',ty,0,n,off) for ty,(n,off) in sorted(sections.items(),key=lambda z:z[1][1])))
h=pack('20I',len(buf),112,0x12345678,0,0,mp,*[x for ty,_,_ in sizes for x in sections[ty]],len(buf)-base,base);buf[:112]=b'dex\n035\0'+bytes(24)+h;buf[12:32]=hashlib.sha1(buf[32:]).digest();buf[8:12]=U(zlib.adler32(buf[12:])&0xffffffff);(P/'classes.dex').write_bytes(buf);print('DEX',len(buf),'bytes,',len(mi),'method references,',len(codeoff),'methods')
