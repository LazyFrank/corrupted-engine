"""Fetch the lightweight directory as a single IPFS TAR before trying individual records."""
import json, tarfile, io
import engine as e

def collect(data):
    records={}
    with tarfile.open(fileobj=io.BytesIO(data),mode='r:') as archive:
        for member in archive:
            if member.isdir(): continue
            name=member.name.split('/')[-1]
            if not member.isfile() or not name.isdecimal() or member.size>131072:
                raise ValueError('Unexpected metadata archive entry')
            token=int(name)
            if not 1<=token<=e.COUNT or str(token) in records:
                raise ValueError('Out-of-range or duplicate token')
            records[str(token)]=e.parse_metadata(token,json.load(archive.extractfile(member)))
    if not records: raise ValueError('Empty directory')
    return records

if __name__=='__main__':
    for gateway in ['https://ipfs.io/ipfs/{path}?format=tar','https://dweb.link/ipfs/{path}?format=tar']:
        try:
            rows=collect(e.fetch(e.ROOT,[gateway],8*1024*1024))
            print('Directory entries:',len(rows))
            e.write_json('work/index.json',rows)
            break
        except Exception as error:
            print('Archive unavailable:',error)
    status=e.main(['scan','--workers','2'])
    e.main(['inventory'])
    e.main(['plan'])
    inv=e.load_json('work/inventory.json')
    print('Indexed:',inv['indexed'],'Distinct images:',inv['distinct_image_uris'])
    print('Trait value counts:',{k:len(v) for k,v in inv['trait_counts'].items()})
    for r in e.load_json('work/experiments.json')['ranked_experiments'][:10]:
        print(r['trait'],r['value'],r['exact_pairs'],r['suggested_donor'],r['suggested_controls'])
    raise SystemExit(status or int(not inv['complete']))
