from pathlib import Path
import csv, yaml
NO_NAMES = 'NO DIFFERENCES IN REGARDS TO ELEMENT NAMES'
NO_REQS = 'NO DIFFERENCES IN REGARDS TO ELEMENT REQUIREMENTS'

def load_yaml(first,second):
    out=[]
    for file in (first,second):
        path=Path(file)
        if path.suffix.lower() not in ('.yaml','.yml') or path.stat().st_size>10_000_000: raise ValueError('Invalid YAML input')
        data=yaml.safe_load(path.read_text(encoding='utf-8'))
        if not isinstance(data,dict): raise ValueError('Expected nested dictionary')
        elements={}
        for entry in data.values():
            if not isinstance(entry,dict) or not isinstance(entry.get('name'),str) or not isinstance(entry.get('requirements'),list) or not all(isinstance(r,str) for r in entry['requirements']): raise ValueError('Invalid KDE schema')
            elements.setdefault(entry['name'],set()).update(entry['requirements'])
        out.append(elements)
    return out

def compare_names(first,second,output):
    differences=sorted(set(first)^set(second))
    Path(output).write_text('\n'.join(differences) if differences else NO_NAMES,encoding='utf-8')
    return Path(output)

def compare_requirements(first,second,output):
    rows=[(name,req) for name in sorted(set(first)|set(second)) for req in sorted(first.get(name,set())^second.get(name,set()))]
    with Path(output).open('w',encoding='utf-8',newline='') as f:
        if rows: csv.writer(f).writerows(rows)
        else: f.write(NO_REQS)
    return Path(output)
