from pathlib import Path
import sys
root=Path(sys.argv[1]); p=root/'app/src/main/python/shoe_engine.py'; s=p.read_text(); start=s.index('def read_source(b):'); end=s.index('\ndef chunk(',start)
reader='''def read_source(b):
    import warnings
    require(len(b)>=0x90 and b[:4]==MAGIC and u32(b,0x10)==2,'Expected a two-texture NBA 2K14 PC shoe IFF')
    h=u32(b,4); require(0x90<=h<=4096 and h<=len(b),'Invalid PC shoe header size')
    entries=h-40
    marker=struct.pack('<II',0xbb05a9c1,0xbb05a9c1)
    d=b.find(marker,0x20,entries)
    require(d>=0 and d+64<=entries and b[d+32:d+40]==struct.pack('<II',0x411536d5,0x411536d5),'Unsupported PC texture section descriptors (use 2K14 as source)')
    msize,mp,mlen=u32(b,d+12),u32(b,d+20),u32(b,d+24)
    dsize,dp,dlen=u32(b,d+44),u32(b,d+52),u32(b,d+56)
    require(msize==480 and mp==h and mlen>0 and dp==mp+mlen and dlen>0 and dp+dlen<=len(b) and 0<dsize<=128*1024*1024,'Invalid PC texture section bounds')
    def section(pos,stored,expected,recover=False):
        data=b[pos:pos+stored]
        if data[:4]!=b'ZLIB':
            require(stored==expected,'Uncompressed section length mismatch');return data
        require(stored>=22 and struct.unpack_from('>II',data,4)==(expected,stored),'Invalid compressed PC section header')
        try:
            z=zlib.decompressobj(); raw=z.decompress(data[16:],expected+1)
            require(z.eof and not z.unused_data and not z.unconsumed_tail and len(raw)==expected,'Compressed PC section length mismatch')
            return raw
        except (ValueError,zlib.error):
            require(recover and b'EDITED WITH RED MC' in b[:h],'Corrupt compressed PC section (checksum or length)')
            cmf,flg=data[16:18]; require(cmf&15==8 and ((cmf<<8)|flg)%31==0 and not flg&32,'Invalid RED MC zlib wrapper')
            z=zlib.decompressobj(-15);raw=z.decompress(data[18:],expected+1)
            require(z.eof and not z.unconsumed_tail and len(z.unused_data)==4 and 0<=expected-len(raw)<=16,'RED MC recovery failed; texture data incomplete')
            warnings.warn('RED MC source checksum/length mismatch: recovered complete top-level textures; inspect output in-game.',RuntimeWarning)
            return raw
    meta=section(mp,mlen,msize); data=section(dp,dlen,dsize,True)
    images={}; ranges=[]
    for i in range(2):
        ent=entries+i*20; rec=u32(b,ent+12); pos=u32(b,ent+16); name=u32(b,ent)
        require(name in (NORMAL,COLOR) and name not in images and rec+240<=len(meta) and u32(meta,rec)==name and meta[rec+8:rec+12]==b'DXT5','Unsupported PC texture record (expected DXT5 color and normal)')
        w,h=struct.unpack_from('<HH',meta,rec+0x68)
        require(4<=w<=4096 and 4<=h<=4096,'Invalid source dimensions')
        n=((w+3)//4)*((h+3)//4)*16
        require(pos+n<=len(data) and all(pos+n<=a or pos>=e for a,e in ranges),'Truncated or overlapping source texture')
        ranges.append((pos,pos+n));images[name]=bc3(data[pos:pos+n],w,h)
        print(f'Source {name:08x}: DXT5 {w}x{h}, data offset {pos:#x}')
    require(set(images)=={NORMAL,COLOR},'Missing color or normal texture');return images
'''
p.write_text(s[:start]+reader+s[end:]);p=root/'app/src/main/python/bridge.py';s=p.read_text().replace('from pathlib import Path','from pathlib import Path\nimport warnings').replace('    result = convert(src.read_bytes(), dst.read_bytes(), "rg", str(mode))','    with warnings.catch_warnings(record=True) as notices:\n        warnings.simplefilter("always", RuntimeWarning)\n        result = convert(src.read_bytes(), dst.read_bytes(), "rg", str(mode))').replace('    return len(result)','    return " | ".join(str(n.message) for n in notices)');p.write_text(s)
p=root/'app/src/main/java/com/rjd2k/shoeconverter/MainActivity.java';s=p.read_text().replace('Shoe Converter V2",28','Shoe Converter V2.1",28').replace('button(l,"Add pair to batch",this::add);','button(l,"Add pair to batch (optional)",this::add);').replace('queueText=text(l,"Queue: 0",14,FG);','button(l,"Convert selected shoe",()->start(true));text(l,"BATCH CONVERSION (OPTIONAL)",14,0xff63d8b0);queueText=text(l,"Queue: 0",14,FG);').replace('button(l,"Convert queued shoes",this::start);','button(l,"Convert queued shoes",()->start(false));')
s=s.replace('private void start(){if(busy)return;if(queue.isEmpty()||output==null){status.setText("Add at least one pair and choose an output folder.");return;}','private void start(boolean single){if(busy)return;if(output==null){status.setText("Choose an output folder first.");return;}if(single&&(source==null||target==null)){status.setText("Select both source and target IFF files first.");return;}if(!single&&queue.isEmpty()){status.setText("Add at least one pair to batch first.");return;}if(single&&source.equals(target)){status.setText("Source and target must be different files.");return;}')
s=s.replace('ArrayList<Job> jobs=new ArrayList<>(queue);Uri folder=output;','ArrayList<Job> jobs=single?new ArrayList<>():new ArrayList<>(queue);if(single)jobs.add(new Job(source,target,name(target),mode.getSelectedItemPosition()==0?"non-mirrored":"mirrored-full"));Uri folder=output;')
s=s.replace('Python.getInstance().getModule("bridge").callAttr("run",s.getAbsolutePath(),t.getAbsolutePath(),o.getAbsolutePath(),j.mode);export','String notice=Python.getInstance().getModule("bridge").callAttr("run",s.getAbsolutePath(),t.getAbsolutePath(),o.getAbsolutePath(),j.mode).toString();export').replace('log.append("PASS ").append(j.name).append("\\n");','log.append("PASS ").append(j.name).append("\\n");if(!notice.isEmpty())log.append("NOTE: ").append(notice).append("\\n");')
p.write_text(s);p=root/'app/build.gradle';p.write_text(p.read_text().replace('versionCode 2','versionCode 3').replace("versionName '2.0-test1'","versionName '2.1-test1'"))
