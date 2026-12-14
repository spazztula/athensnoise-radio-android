import sys,struct,hashlib,zipfile,io,zlib,subprocess,tempfile
from pathlib import Path
from cryptography import x509
from cryptography.hazmat.primitives import serialization
from xml.etree import ElementTree as ET
p=Path(sys.argv[1]);raw=p.read_bytes();le=lambda f,buf,pos=0:struct.unpack_from('<'+f,buf,pos);uint=lambda b,o=0:le('I',b,o)[0];h16=lambda b,o=0:le('H',b,o)[0]
def nextlp(s):
 n=uint(s);assert n<=len(s)-4;return s[4:4+n],s[4+n:]
def only(s):v,r=nextlp(s);assert not r;return v
# Parse the APK signing block from the central directory and reconstruct all three digest regions.
eoff=raw.rindex(b'PK\x05\x06');e=raw[eoff:];cd=uint(e,16);assert raw[cd:cd+4]==b'PK\x01\x02' and raw[cd-16:cd]==b'APK Sig Block 42';bs=le('Q',raw,cd-24)[0];start=cd-bs-8;assert le('Q',raw,start)[0]==bs;pairlen=le('Q',raw,start+8)[0];assert start+16+pairlen==cd-24;assert uint(raw,start+16)==0x7109871a;v=raw[start+20:cd-24];sd,rest=nextlp(only(only(v)));sg,pub=nextlp(rest);pub=only(pub);sig=only(sg);assert uint(sig)==0x103;sig=only(sig[4:]);ds,rest=nextlp(sd);certs,extra=nextlp(rest);assert only(extra)==b'';dg=only(ds);assert uint(dg)==0x103;reported=only(dg[4:]);cert=x509.load_der_x509_certificate(only(certs));assert pub==cert.public_key().public_bytes(serialization.Encoding.DER,serialization.PublicFormat.SubjectPublicKeyInfo)
with tempfile.TemporaryDirectory() as td:
 tmp=Path(td);(tmp/'public.pem').write_bytes(cert.public_key().public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo));(tmp/'sig').write_bytes(sig);(tmp/'signed').write_bytes(sd);subprocess.run(['openssl','dgst','-sha256','-verify',str(tmp/'public.pem'),'-signature',str(tmp/'sig'),str(tmp/'signed')],check=True)
e=bytearray(e);struct.pack_into('<I',e,16,start);digest=[]
for region in (raw[:start],raw[cd:eoff],e):
 for off in range(0,len(region),1<<20):
  part=region[off:off+(1<<20)];digest.append(hashlib.sha256(struct.pack('<BI',165,len(part))+part).digest())
assert hashlib.sha256(struct.pack('<BI',90,len(digest))+b''.join(digest)).digest()==reported
print('v2 content digest, certificate, public key and signature verified')
def sp(data,pos):
 count,styles,flags,dataoff,_=le('5I',data,pos+8);assert flags==0 and styles==0;out=[]
 for i in range(count):
  s=pos+dataoff+uint(data,pos+28+i*4);length=h16(data,s);out.append(data[s+2:s+2+length*2].decode('utf-16le'))
 return out
with zipfile.ZipFile(p) as z:
 assert z.testzip() is None;xml=z.read('AndroidManifest.xml');pos=8;parents=[]
 while pos<len(xml):
  kind,header,size=le('HHI',xml,pos);assert size>=header and size%4==0
  if kind==1:strings=sp(xml,pos)
  elif kind==0x102:
   ns,n,at,sz,num,id_,cl,sty=le('II6H',xml,pos+16);elem=ET.Element(strings[n]);
   for i in range(num):
    nspace,k,rv,length,zero,ty,val=le('IIIHBBI',xml,pos+16+at+i*sz);assert length==8;elem.set(strings[k],strings[val] if ty==3 else str(val))
   if parents:parents[-1].append(elem)
   else:root=elem
   parents.append(elem)
  elif kind==0x103:assert parents.pop().tag==strings[uint(xml,pos+20)]
  pos+=size
 assert not parents and root.get('package')=='rocks.athensnoise.radio.personal' and root.get('versionName')=='0.1.4' and root.get('versionCode')=='5' and root.find('uses-sdk').get('minSdkVersion')=='26';assert root.find('.//service').get('foregroundServiceType')=='2';assert root.find('.//activity/intent-filter/category').get('name')=='android.intent.category.LAUNCHER';assert root.find('.//application').get('icon')==str(0x7f010000)
 a=z.read('resources.arsc');glob=sp(a,12);pp=12+uint(a,16);kind,hs,sz=le('HHI',a,pp);assert kind==0x200 and uint(a,pp+8)==127;types=sp(a,pp+uint(a,pp+268));keys=sp(a,pp+uint(a,pp+276));pos=pp+hs
 while pos<pp+sz:
  kind,h,s=le('HHI',a,pos)
  if kind==0x201:
   assert types[a[pos+8]-1]=='drawable';entrypos=pos+uint(a,pos+16)+uint(a,pos+h);es,flags,k=le('HHI',a,entrypos);assert keys[k]=='station';_,_,t,ix=le('HBBI',a,entrypos+es);assert t==3 and glob[ix] in z.namelist();assert z.read(glob[ix]).startswith(b'\x89PNG')
  pos+=s
 ri=z.getinfo('resources.arsc');local=ri.header_offset+30+len(ri.filename)+len(ri.extra);assert local%4==0 and ri.compress_type==zipfile.ZIP_STORED
 print('manifest, station icon and aligned resource table verified')
 d=z.read('classes.dex');assert d[:8]==b'dex\n035\0' and uint(d,32)==len(d) and hashlib.sha1(d[32:]).digest()==d[12:32] and zlib.adler32(d[12:])&0xffffffff==uint(d,8)
 def u(o):
  v=0;s=0
  while 1:
   b=d[o];o+=1;v|=(b&127)<<s;s+=7
   if b<128:return v,o
 ns,so,nt,to,np,po,nf,fo,nm,mo,nc,co=le('12I',d,56);st=[]
 for i in range(ns):
  n,o=u(uint(d,so+4*i));s=d[o:d.index(bytes(1),o)].decode();assert n==len(s);st.append(s)
 ts=[st[uint(d,to+4*i)] for i in range(nt)];methods=[]
 for i in range(nm):
  cl,pr,n=le('HHI',d,mo+8*i);methods.append((ts[cl],st[n],pr))
 nr=0;annotations=set();expected_classes={'BuildConfig','RadioActivity','RadioEngine','RadioEngine$Bridge','RadioEngine$LocalPage','RadioEngine$Bridge$1','RadioEngine$Bridge$2','PlaybackService','PlaybackService$1','PlaybackService$2'};names=set()
 for i in range(nc):
  name,access,sup,iface,src,anno,cdo,sv=le('8I',d,co+i*32);names.add(ts[name].split('/')[-1][:-1]);sz=[]
  for j in range(4):v,cdo=u(cdo);sz.append(v)
  for g,c in enumerate(sz):
   last=0
   for j in range(c):
    delta,cdo=u(cdo);flags,cdo=u(cdo);last+=delta
    if g>=2:
     off,cdo=u(cdo);r,ins,outs,tr,debug,units=le('4H2I',d,off);assert r>=ins and units>0;assert methods[last][0]==ts[name];nr+=1;end=off+16+2*units;assert end<=len(d)
  if anno:
   ca,fc,mc,pc=le('4I',d,anno);assert fc==0 and mc==2 and pc==0 and ts[name].endswith('RadioEngine$Bridge;')
   for k in range(mc):
    mid,aset=le('II',d,anno+16+k*8);annotations.add(methods[mid][1]);assert uint(d,aset)==1
    item=uint(d,aset+4);assert d[item]==1 and ts[u(item+1)[0]]=='Landroid/webkit/JavascriptInterface;'
 assert names==expected_classes and annotations=={'update','setSystemBars'} and nr==40
 print('DEX checksum, all',nr,'methods,',nc,'app classes and WebView JS binding verified')
 print('APK SHA-256',hashlib.sha256(raw).hexdigest())
