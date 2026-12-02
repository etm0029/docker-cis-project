import argparse, hashlib
from pathlib import Path
import yaml
from extractor import read_inputs,extract_kdes,save_llm_outputs,CATEGORIES
from comparator import load_yaml,compare_names,compare_requirements
from executor import read_differences,map_rules,run_hadolint,write_csv

def main():
    parser=argparse.ArgumentParser(description='CIS Docker benchmark change analyzer')
    parser.add_argument('first'); parser.add_argument('second'); parser.add_argument('dataset',nargs='?')
    parser.add_argument('--out',default='outputs'); parser.add_argument('--hadolint',default='hadolint')
    parser.add_argument('--baseline',action='store_true',help='Diagnostic section-based extraction only; NOT Gemma output')
    args=parser.parse_args(); out=Path(args.out); out.mkdir(parents=True,exist_ok=True)
    if args.baseline: out=out/'baseline'; out.mkdir(exist_ok=True)
    documents=read_inputs(args.first,args.second); cache={}; logs=[]; paths=[]
    for index,(filename,rows) in enumerate(zip((args.first,args.second),documents),1):
        digest=hashlib.sha256(Path(filename).read_bytes()).hexdigest()
        if digest not in cache:
            if args.baseline:
                cache[digest]={f'element{i}':{'name':c,'requirements':sorted(set(t for k,t in rows.items() if int(k.split('.')[0])==i))} for i,c in enumerate(CATEGORIES,1)}
            else: cache[digest]=extract_kdes(rows,logs=logs)
        path=out/f'{index}-{Path(filename).stem}-kdes.yaml'; path.write_text(yaml.safe_dump(cache[digest],sort_keys=False,allow_unicode=True)); paths.append(path)
    if not args.baseline: save_llm_outputs(logs,out/'llm-output.txt')
    a,b=load_yaml(*paths)
    names=compare_names(a,b,out/'element-names.txt'); reqs=compare_requirements(a,b,out/'element-requirements.txt')
    mapping=map_rules(*read_differences(names,reqs),out/'hadolint-rules.txt')
    if args.dataset: write_csv(run_hadolint(mapping,args.dataset,args.hadolint),out/'scan-results.csv')
    else: print('Dataset omitted: skipping actual Hadolint scan and CSV.')
    print(f'Outputs: {out}')
if __name__=='__main__': main()
