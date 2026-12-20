import struct, zlib, numpy as np
class Node:
    __slots__=('name','props','children')
    def __init__(s,n,p,c): s.name=n; s.props=p; s.children=c
    def find(s,n): return [c for c in s.children if c.name==n]
    def get(s,n):
        r=s.find(n); return r[0] if r else None
def parse(path):
    d=open(path,'rb').read()
    assert d[:21]==b'Kaydara FBX Binary  \x00'
    ver=struct.unpack_from('<I',d,23)[0]
    big = ver>=7500
    def rd(o):
        if big: end,np_,pl=struct.unpack_from('<QQQ',d,o); o+=24
        else: end,np_,pl=struct.unpack_from('<III',d,o); o+=12
        nl=d[o]; o+=1
        if end==0: return None,o
        name=d[o:o+nl].decode(); o+=nl
        props=[]
        for _ in range(np_):
            t=chr(d[o]); o+=1
            if t=='Y': props.append(struct.unpack_from('<h',d,o)[0]); o+=2
            elif t=='C': props.append(bool(d[o])); o+=1
            elif t=='I': props.append(struct.unpack_from('<i',d,o)[0]); o+=4
            elif t=='F': props.append(struct.unpack_from('<f',d,o)[0]); o+=4
            elif t=='D': props.append(struct.unpack_from('<d',d,o)[0]); o+=8
            elif t=='L': props.append(struct.unpack_from('<q',d,o)[0]); o+=8
            elif t in 'fdlib':
                n,enc,cl=struct.unpack_from('<III',d,o); o+=12
                raw=d[o:o+cl]; o+=cl
                if enc: raw=zlib.decompress(raw)
                dt={'f':'<f4','d':'<f8','l':'<i8','i':'<i4','b':'u1'}[t]
                props.append(np.frombuffer(raw,dt,n))
            elif t in 'SR':
                n=struct.unpack_from('<I',d,o)[0]; o+=4
                v=d[o:o+n]; o+=n
                props.append(v.decode('utf8','replace') if t=='S' else v)
        ch=[]
        while o<end:
            c,o=rd(o)
            if c is None: break
            ch.append(c)
        return Node(name,props,ch),end
    o=27; top=[]
    while o<len(d):
        n,o=rd(o)
        if n is None: break
        top.append(n)
    return Node('root',[],top)
