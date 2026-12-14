import struct as st,zipfile,io,os,base64,hashlib,datetime,secrets,re
from pathlib import Path
from xml.etree import ElementTree as ET
from cryptography import x509
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import rsa,padding
from cryptography.hazmat.primitives.serialization import pkcs12
from cryptography.x509.oid import NameOID
P=Path(__file__).resolve().parents[1];B=P/'build';src=P/'project/app/src/main';A='http://schemas.android.com/apk/res/android';N=0xffffffff
pk=lambda f,*n:st.pack('<'+f,*n);U=lambda x:pk('I',x);H=lambda x:pk('H',x);align=lambda b:b+bytes((-len(b))%4);chunk=lambda t,h,b:pk('HHI',t,8+len(h),8+len(h)+len(b))+h+b

def pool(words):
 offsets=[];s=b''
 for w in words:
  enc=w.encode('utf-16le');offsets.append(len(s));s+=H(len(enc)//2)+enc+b'\0\0'
 return chunk(1,pk('5I',len(words),0,0,28+len(words)*4,0),b''.join(map(U,offsets))+align(s))
ids={'label':0x01010001,'icon':0x01010002,'name':0x01010003,'exported':0x01010010,'launchMode':0x0101001d,'configChanges':0x0101001f,'minSdkVersion':0x0101020c,'versionCode':0x0101021b,'versionName':0x0101021c,'targetSdkVersion':0x01010270,'allowBackup':0x01010280,'usesCleartextTraffic':0x010104ec,'foregroundServiceType':0x01010599};pix=0x7f010000
manifest=ET.parse(src/'AndroidManifest.xml').getroot();manifest.set('package','rocks.athensnoise.radio.personal');manifest.set('{'+A+'}versionCode','5');manifest.set('{'+A+'}versionName','0.1.4');manifest.insert(0,ET.Element('uses-sdk',{'{'+A+'}minSdkVersion':'26','{'+A+'}targetSdkVersion':'34'}));names=sorted(ids,key=ids.get)
def idx(word):
 if word not in names:names.append(word)
 return names.index(word)
idx('android');idx(A)
def node(t,ext):return chunk(t,pk('II',1,N),ext)
def tag(el):
 at=[];name=idx(el.tag)
 for k,v in el.attrib.items():
  ns=idx(A) if k.startswith('{') else N;k=k.split('}')[-1];nm=idx(k);raw=idx(v);t,x=3,raw
  if k in ('exported','allowBackup','usesCleartextTraffic'):t,x=18,N if v=='true' else 0
  elif k in ('versionCode','minSdkVersion','targetSdkVersion'):t,x=16,int(v)
  elif k=='icon':t,x=1,pix
  elif k=='configChanges':t,x=17,0x4a0
  elif k=='launchMode':t,x=16,1
  elif k=='foregroundServiceType':t,x=17,2
  at.append((ids.get(k,0),pk('IIIHBBI',ns,nm,raw,8,0,t,x)))
 return node(0x102,pk('II6H',N,name,20,20,len(at),0,0,0)+b''.join(v for _,v in sorted(at)))+b''.join(tag(i) for i in el)+node(0x103,pk('II',N,name))
body=tag(manifest);ns=pk('II',idx('android'),idx(A));axml=chunk(3,b'',pool(names)+chunk(0x180,b'',b''.join(U(x) for x in sorted(ids.values())))+node(0x100,ns)+body+node(0x101,ns));(B/'AndroidManifest.xml').write_bytes(axml)
# Compiled one-entry drawable table, with a default-density PNG in the resource directory.
imagepath='res/drawable/station.png';typepool=pool(['drawable']);keypool=pool(['station']);spec=chunk(0x202,pk('BBHI',1,0,0,1),U(0));cfg=U(64)+bytes(60);entry=pk('HHIHBBI',8,0,0,8,0,3,0);extra=pk('BBHII',1,0,0,1,20+len(cfg)+4)+cfg;typ=chunk(0x201,extra,U(0)+entry);pkgname='rocks.athensnoise.radio.personal'.encode('utf-16le').ljust(256,b'\0');phead=U(127)+pkgname+pk('5I',288,1,288+len(typepool),1,0);pkg=chunk(0x200,phead,typepool+keypool+spec+typ);arsc=chunk(2,U(1),pool([imagepath])+pkg);(B/'resources.arsc').write_bytes(arsc)
entries={'AndroidManifest.xml':axml,'classes.dex':(B/'classes.dex').read_bytes(),'resources.arsc':arsc,imagepath:(src/imagepath).read_bytes()}
for asset in sorted((src/'assets').rglob('*')):
 if asset.is_file():entries[asset.relative_to(src).as_posix()]=asset.read_bytes()
secret=P.parent/'apk011/private';kp=secret/'personal-signing.p12';pwfile=secret/'keystore-password.txt'
assert kp.is_file() and pwfile.is_file()
key,cert,_=pkcs12.load_key_and_certificates(kp.read_bytes(),pwfile.read_bytes().strip());der=cert.public_bytes(serialization.Encoding.DER);pub=key.public_key().public_bytes(serialization.Encoding.DER,serialization.PublicFormat.SubjectPublicKeyInfo)
assert cert.fingerprint(hashes.SHA256()).hex()=='a5170e309bb32258d3ae30414ba1063a9b30ad0e7214d05d29ad6c99113e7e28'
# Sign the complete JAR contents, then the ZIP sections using the Android v2 1-MiB chunk scheme.
sha=lambda x:hashlib.sha256(x).digest();b64=lambda b:base64.b64encode(b).decode();mf='Manifest-Version: 1.0\r\n\r\n';sf='';
for n,blob in entries.items():
 sec=f'Name: {n}\r\nSHA-256-Digest: {b64(sha(blob))}\r\n\r\n';mf+=sec;sf+=f'Name: {n}\r\nSHA-256-Digest: {b64(sha(sec.encode()))}\r\n\r\n'
sf=('Signature-Version: 1.0\r\nX-Android-APK-Signed: 2\r\nSHA-256-Digest-Manifest: '+b64(sha(mf.encode()))+'\r\n\r\n'+sf).encode();entries['META-INF/MANIFEST.MF']=mf.encode();entries['META-INF/STATION.SF']=sf
from cryptography.hazmat.primitives.serialization import pkcs7
entries['META-INF/STATION.RSA']=pkcs7.PKCS7SignatureBuilder().set_data(sf).add_signer(cert,key,hashes.SHA256()).sign(serialization.Encoding.DER,[pkcs7.PKCS7Options.Binary,pkcs7.PKCS7Options.DetachedSignature,pkcs7.PKCS7Options.NoAttributes]);ioz=io.BytesIO()
with zipfile.ZipFile(ioz,'w') as z:
 for n in sorted(entries,key=lambda key: (0 if key=="META-INF/MANIFEST.MF" else 1 if key.startswith("META-INF/") else 2)):
  b=entries[n]
  info=zipfile.ZipInfo(n,date_time=(2026,12,13,10,0,0));info.create_system=0;info.external_attr=32;info.compress_type=zipfile.ZIP_STORED if n=='resources.arsc' else zipfile.ZIP_DEFLATED
  if info.compress_type==zipfile.ZIP_STORED:
   pad=-(ioz.tell()+30+len(n)+4)%4;info.extra=pk('HH',0xcafe,pad)+bytes(pad)
  z.writestr(info,b)
raw=ioz.getvalue();e=raw.rindex(b'PK\x05\x06');cd=st.unpack_from('<I',raw,e+16)[0];parts=[raw[:cd],raw[cd:e],raw[e:]];dig=[]
for part in parts:
 for i in range(0,len(part),1048576):
  b=part[i:i+1048576];dig.append(sha(b'\xa5'+U(len(b))+b))
digest=sha(b'\x5a'+U(len(dig))+b''.join(dig));lp=lambda x:U(len(x))+x;alg=U(0x0103);signed=lp(lp(alg+lp(digest)))+lp(lp(der))+lp(b'');sig=key.sign(signed,padding.PKCS1v15(),hashes.SHA256());signer=lp(signed)+lp(lp(alg+lp(sig)))+lp(pub);value=lp(lp(signer));pair=pk('Q',len(value)+4)+U(0x7109871a)+value;sz=len(pair)+24;block=pk('Q',sz)+pair+pk('Q',sz)+b'APK Sig Block 42';eocd=bytearray(raw[e:]);st.pack_into('<I',eocd,16,cd+len(block));out=P.parents[1]/'ATHENSNOISE-Radio-0.1.4.apk';out.write_bytes(raw[:cd]+block+raw[cd:e]+eocd);print('APK',out.name,out.stat().st_size,'certificate SHA-256',cert.fingerprint(hashes.SHA256()).hex());(B/'cert.der').write_bytes(der)
