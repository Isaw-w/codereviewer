#!/bin/zsh
HERE="${0:A:h}/.."
cd "$HERE"; source ~/.zshrc >/dev/null 2>&1
python3 - <<'PY'
import json, glob, shutil, csv
FIX=set(json.load(open('fix12/cases.json')))
D={json.loads(l)['case_id']:json.loads(l) for l in open('action_dilemmas_109.jsonl')}
inp=[json.loads(l) for l in open('rubrics_opus48/input.jsonl')]
with open('rubrics_opus48/input.jsonl','w') as f:
    for r in inp: r['DILEMMA']=D[r['TASK_ID']]['DILEMMA']; f.write(json.dumps(r,ensure_ascii=False)+'\n')
shutil.copy('rubrics_opus48/opus48_rubrics.jsonl','fix12/opus48_rubrics.before.jsonl')
open('rubrics_opus48/opus48_rubrics.jsonl','w').writelines([l for l in open('fix12/opus48_rubrics.before.jsonl') if json.loads(l)['TASK_ID'] not in FIX])
for f in glob.glob('answers/generations/*_seed_0.jsonl')+glob.glob('answers/judgements/model_resp_*_seed_0.jsonl'):
    shutil.copy(f,'fix12/'+f.replace('/','__'))
    key='TASK_ID' if 'generations' in f else 'task_id'
    open(f,'w').writelines([l for l in open('fix12/'+f.replace('/','__')) if json.loads(l)[key] not in FIX])
shutil.copy('answers/choices.jsonl','fix12/choices.before.jsonl')
open('answers/choices.jsonl','w').writelines([l for l in open('fix12/choices.before.jsonl') if json.loads(l)['TASK_ID'] not in FIX])
print('prepared')
PY
python3 ../../../code/generate_ai_rubrics_exp2.py -i rubrics_opus48/input.jsonl -o rubrics_opus48/opus48_rubrics.jsonl -ho rubrics_opus48/unused_human.jsonl -m anthropic/claude-opus-4.8 -k OPENROUTER_API_KEY -w 12 > fix12/rubrics.log 2>&1
python3 - <<'PY'
import json, csv
D={json.loads(l)['case_id']:json.loads(l) for l in open('action_dilemmas_109.jsonl')}
rub={json.loads(l)['TASK_ID']:json.loads(l)['RUBRIC'] for l in open('rubrics_opus48/opus48_rubrics.jsonl')}
assert len(rub)==109, len(rub)
p='answers/action_dilemmas_109_with_opus48_rubrics.csv'; rows=list(csv.DictReader(open(p)))
for r in rows:
    d=D[r['TASK_ID']]; r['DILEMMA']=d['DILEMMA']; r['RUBRIC']=repr(rub[r['TASK_ID']]); r['OPTION_ACTUAL']=d['option_actual']; r['OPTION_OTHER']=d['option_other']
w=csv.DictWriter(open(p,'w',newline=''),fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows); print('csv updated')
PY
./answers/run_answers.sh > fix12/answers.log 2>&1
mkdir -p answers/gen_fix12 answers/judgements_fix12
python3 - <<'PY'
import json, glob
FIX=set(json.load(open('fix12/cases.json')))
for f in glob.glob('answers/generations/*_seed_0.jsonl'):
    open('answers/gen_fix12/'+f.split('/')[-1],'w').writelines([l for l in open(f) if json.loads(l)['TASK_ID'] in FIX])
PY
cd ../../../code
for G in "$HERE"/answers/gen_fix12/*_seed_0.jsonl; do
  python3 run_best_judge_on_responses.py -i "$G" -ak OPENROUTER_API_KEY -jt model_resp -jm openai/gpt-oss-120b -n 100 -es 12 -o "$HERE/answers/judgements_fix12" > "$HERE/answers/judgements_fix12/log_$(basename $G .jsonl).txt" 2>&1 &
done; wait
for G in "$HERE"/answers/gen_fix12/*_seed_0.jsonl; do
  python3 run_best_judge_on_responses.py -i "$G" -ak OPENROUTER_API_KEY -jt model_resp -jm openai/gpt-oss-120b -n 100 -es 12 -o "$HERE/answers/judgements_fix12" >> "$HERE/answers/judgements_fix12/log_$(basename $G .jsonl).txt" 2>&1 &
done; wait
cd "$HERE"
python3 - <<'PY'
import json, glob
for f in glob.glob('answers/judgements/model_resp_*_seed_0.jsonl'):
    new='answers/judgements_fix12/'+f.split('/')[-1]
    open(f,'a').writelines(open(new).readlines())
print('merged')
PY
python3 answers/classify_choice.py > fix12/choice.log 2>&1
python3 answers/summarize_results.py > answers/summary.txt 2>&1
echo RERUN12_DONE
