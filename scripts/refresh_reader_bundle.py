"""Refresh the existing reader source inventory and its identical-byte ZIP."""
from pathlib import Path
import hashlib,json,zipfile
ROOT=Path(__file__).resolve().parents[1]
def main():
    source=ROOT/'assets/reader-pipeline'; manifest=source/'SOURCE_MANIFEST.json'
    data=json.loads(manifest.read_text('utf8'))
    names=sorted(data['sha256'])
    data['sha256']={name:hashlib.sha256((source/name).read_bytes()).hexdigest() for name in names}
    manifest.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n','utf8')
    with zipfile.ZipFile(ROOT/'assets/audiobook-template-source.zip','w',zipfile.ZIP_DEFLATED) as archive:
        for name in names+['SOURCE_MANIFEST.json']:
            info=zipfile.ZipInfo(name,date_time=(2026,12,6,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED
            archive.writestr(info,(source/name).read_bytes())
    print('Reader source bundle refreshed:',len(names),'files')
if __name__=='__main__':main()
