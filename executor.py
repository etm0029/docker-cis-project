from pathlib import Path
import csv, json, re, subprocess, tempfile, zipfile
import pandas as pd
from comparator import NO_NAMES,NO_REQS
NO_DIFF='NO DIFFERENCES FOUND'
NO_MAP='NO MAPPING FOUND'
HEADERS=['FilePath','DefaultSeverity','RULEID','COUNT']
# Conservative partial mappings to documented Dockerfile rules, not full CIS compliance.
MAPPINGS=[(r'user for the container|non.root user in (?:the )?dockerfile',{'DL3002'}), (r'unnecessary packages|additional packages',{'DL3015'}), (r'update instructions.*alone',{'DL3009','DL3019'}), (r'copy.*instead of add',{'DL3020'}), (r'healthcheck instructions',{'DL3012'} )]

def read_differences(names,requirements):
    values=[]
    for p in (names,requirements):
        p=Path(p)
        if p.suffix.lower()!='.txt' or p.stat().st_size>10_000_000: raise ValueError('Invalid text file')
        values.append(p.read_text(encoding='utf-8').strip())
    return values

def map_rules(names,requirements,output):
    rules=set()
    if names==NO_NAMES and requirements==NO_REQS: result=NO_DIFF
    else:
        if requirements!=NO_REQS:
            for row in csv.reader(requirements.splitlines()):
                if len(row)!=2: raise ValueError('Expected NAME,REQU')
                if row[0]!='Container Images and Build File Configuration': continue
                for pattern,codes in MAPPINGS:
                    if re.search(pattern,row[1],re.I): rules.update(codes)
        result='\n'.join(sorted(rules)) if rules else NO_MAP
    Path(output).write_text(result,encoding='utf-8')
    return Path(output)

def run_hadolint(mapping, dataset, executable='hadolint'):
    text=Path(mapping).read_text().strip()
    selected=None if text in (NO_DIFF,NO_MAP) else set(text.splitlines())
    if selected is not None and (not selected or any(not re.fullmatch(r'(DL|SC)\d{4}',x) for x in selected)): raise ValueError('Invalid rule IDs')
    findings=[]; scanned=0
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(dataset) as archive:
        # Read members directly; never extract untrusted paths to disk.
        if sum(x.file_size for x in archive.infolist())>200_000_000: raise ValueError('Dataset too large')
        config=Path(tmp)/'hadolint.yaml'; config.write_text('{}')
        for info in archive.infolist():
            if info.is_dir() or '__MACOSX' in Path(info.filename).parts: continue
            name=Path(info.filename).name.lower()
            if not (name.startswith('dockerfile') or name.endswith(('.dockerfile','.txt'))): continue
            content=archive.read(info).decode('utf-8')
            if name.endswith('.txt') and not re.search(r'^\s*FROM\s+',content,re.I|re.M): continue
            scanned+=1
            # Hadolint has no allowlist option. Filter the JSON findings to requested rules.
            proc=subprocess.run([executable,'--config',str(config),'--no-fail','--disable-ignore-pragma','--format','json','-'],input=content,text=True,capture_output=True,timeout=60)
            if proc.returncode: raise RuntimeError(proc.stderr or f'Hadolint failed: {info.filename}')
            for issue in json.loads(proc.stdout):
                if selected is None or issue['code'] in selected:
                    findings.append((info.filename,issue['level'],issue['code']))
    if not scanned: raise ValueError('No Dockerfiles found in archive')
    df=pd.DataFrame(findings,columns=HEADERS[:3])
    return df.groupby(HEADERS[:3],as_index=False).size().rename(columns={'size':'COUNT'})[HEADERS]

def write_csv(frame,output):
    frame[HEADERS].to_csv(output,index=False)
    return Path(output)
