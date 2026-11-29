"""Small parser for the repository's documented slide Markdown format."""
from pathlib import Path
import re

FIELDS=['Slide content','Visual','Speaker notes','Sources','Suggested presentation time']
def read_slides(path):
    text=Path(path).read_text(encoding='utf8');matches=list(re.finditer(r'^## Slide ([A-Za-z0-9]+): (.+)$',text,re.M));slides=[]
    for i,m in enumerate(matches):
        block=text[m.end():matches[i+1].start() if i+1<len(matches) else len(text)]
        # The final review section does not belong to the last slide.
        block=block.split('\n## Team review decisions',1)[0]
        parts=re.split(r'\n\*\*('+'|'.join(FIELDS)+r')\*\*\n',block)
        values={parts[j]:parts[j+1].strip().removesuffix('---').strip() for j in range(1,len(parts),2)}
        assert set(values)==set(FIELDS),(m.group(1),values.keys())
        notes=values['Speaker notes'];delivery=''
        if notes.startswith('**Delivery focus:** '):
            delivery,notes=notes[len('**Delivery focus:** '):].split('\n\n**Reference detail:**',1)
        time=re.search(r'(\d+):(\d+)\. Presenter: ([^.]+)',values['Suggested presentation time'])
        assert time,m.group(1)
        sources=re.findall(r'^- `([^`]+)`',values['Sources'],re.M)
        visuals=re.findall(r'!\[([^\]]*)\]\(([^)]+)\)',values['Visual'])
        tables=[];lines=values['Visual'].splitlines();j=0
        while j<len(lines):
            if lines[j].startswith('|'):
                rows=[]
                while j<len(lines) and lines[j].startswith('|'):
                    row=[v.strip() for v in lines[j].strip('|').split('|')]
                    if not all(re.fullmatch(r':?-+:?',v) for v in row):rows.append(row)
                    j+=1
                tables.append(rows)
            else:j+=1
        slides.append(dict(number=m.group(1),title=m.group(2),content=values['Slide content'],visual=values['Visual'],
            notes=notes.strip(),delivery=delivery.strip(),sources=sources,seconds=int(time[1])*60+int(time[2]),
            presenter=time[3],images=[dict(alt=a,path=str((Path(path).parent/p).resolve())) for a,p in visuals],tables=tables))
    return slides

def plain(text):return re.sub(r'\*\*|`','',text)
def bullets(s):return [plain(x[2:].strip()) for x in s['content'].splitlines() if x.startswith('- ')]
