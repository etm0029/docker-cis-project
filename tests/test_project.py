import json, re, zipfile
from pathlib import Path
from types import SimpleNamespace
import pytest, yaml, pandas as pd
import extractor as e
import comparator as c
import executor as x

def test_read_inputs(tmp_path,monkeypatch):
    p=tmp_path/'a.pdf'; p.write_bytes(b'%PDF-test')
    monkeypatch.setattr(e,'PdfReader',lambda _:SimpleNamespace(is_encrypted=False,pages=[SimpleNamespace(extract_text=lambda:'4.9 Use COPY (Manual)\nProfile Applicability:')]))
    assert e.read_inputs(p,p)==[{'4.9':'Use COPY'}]*2
    with pytest.raises(ValueError): e.read_inputs(tmp_path/'bad.txt',p)

def test_zero_shot(): assert '"4.9": "Use COPY"' in e.zero_shot({'4.9':'Use COPY'})
def test_few_shot(): assert 'Example output' in e.few_shot({'4.9':'Use COPY'})
def test_chain_of_thought(): assert 'step by step' in e.chain_of_thought({'4.9':'Use COPY'})
def test_extract_kdes():
    logs=[]; result=e.extract_kdes({'4.9':'Use COPY'},lambda _: '{"4.9":4}',logs)
    assert result['element4']['requirements']==['Use COPY'] and len(logs)==3

def test_save_llm_outputs(tmp_path):
    p=e.save_llm_outputs([(e.MODEL,'prompt','zero-shot','output')],tmp_path/'log.txt'); assert '*LLM Output*\noutput' in p.read_text()

def test_load_yaml(tmp_path):
    p=tmp_path/'a.yaml'; p.write_text(yaml.safe_dump({'element1':{'name':'A','requirements':['r']}})); assert c.load_yaml(p,p)==[{'A':{'r'}}]*2

def test_compare_names(tmp_path):
    p=tmp_path/'n.txt'; assert c.compare_names({'A':set()},{'B':set()},p).read_text()=='A\nB'; assert c.compare_names({}, {},p).read_text()==c.NO_NAMES

def test_compare_requirements(tmp_path):
    p=tmp_path/'r.txt'; assert c.compare_requirements({'A':{'r'}},{'A':{'s'}},p).read_text()=='A,r\nA,s\n'; assert c.compare_requirements({}, {},p).read_text()==c.NO_REQS

def test_read_differences(tmp_path):
    a=tmp_path/'a.txt'; b=tmp_path/'b.txt'; a.write_text(c.NO_NAMES); b.write_text(c.NO_REQS); assert x.read_differences(a,b)==[c.NO_NAMES,c.NO_REQS]

def test_map_rules(tmp_path):
    p=tmp_path/'rules.txt'; assert x.map_rules(c.NO_NAMES,c.NO_REQS,p).read_text()==x.NO_DIFF
    assert x.map_rules(c.NO_NAMES,'Host Configuration,Audit host',p).read_text()==x.NO_MAP
    assert x.map_rules(c.NO_NAMES,'Container Images and Build File Configuration,Ensure COPY is used instead of ADD',p).read_text()=='DL3020'

def test_run_hadolint(tmp_path,monkeypatch):
    z=tmp_path/'files.zip'; p=tmp_path/'rules.txt'; p.write_text('DL3020')
    with zipfile.ZipFile(z,'w') as f: f.writestr('sample/Dockerfile','FROM alpine\nADD a b')
    monkeypatch.setattr(x.subprocess,'run',lambda *a,**kw:SimpleNamespace(returncode=0,stdout=json.dumps([{'code':'DL3020','level':'warning'}]*2+[{'code':'DL3006','level':'warning'}]),stderr=''))
    df=x.run_hadolint(p,z); assert df.to_dict('records')==[{'FilePath':'sample/Dockerfile','DefaultSeverity':'warning','RULEID':'DL3020','COUNT':2}]

def test_write_csv(tmp_path):
    p=x.write_csv(pd.DataFrame([['Dockerfile','warning','DL3020',2]],columns=x.HEADERS),tmp_path/'out.csv'); assert list(pd.read_csv(p).columns)==x.HEADERS
