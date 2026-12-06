"""Measure the source evaluator/report against Groq HTTP; never opens LiveKit."""
import ast,asyncio,json,logging,math,os,re,statistics,sys,time
from pathlib import Path
import httpx
from dotenv import load_dotenv
ROOT=Path(__file__).resolve().parents[1]; SRC=ROOT/'backend/app/interview/agent.py'
TEXT=SRC.read_text(encoding='utf-8'); load_dotenv(ROOT/'.env')
KEY=os.getenv('GROQ_API_KEY'); MODEL=os.getenv('GROQ_LLM_MODEL','openai/gpt-oss-20b')
ROLE='Customer Support Specialist'; DOMAIN='SaaS customer operations'; DIFFICULTY='Intermediate'
LAST_ERROR={"status":None,"type":None}
if not KEY: raise SystemExit('GROQ_API_KEY unavailable')
TREE=ast.parse(TEXT)
class SyncAwait(ast.NodeTransformer):
 def visit_Await(self,node): return self.visit(node.value)
def defs(names,env):
 nodes=[]
 for node in ast.walk(TREE):
  if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)) and node.name in names:
   if isinstance(node,ast.AsyncFunctionDef):
    node=ast.FunctionDef(name=node.name,args=node.args,body=node.body,decorator_list=[],returns=node.returns,type_comment=None)
    node=SyncAwait().visit(node)
   nodes.append(node)
 mod=ast.Module(body=nodes,type_ignores=[]); ast.fix_missing_locations(mod); exec(compile(mod,str(SRC),'exec'),env); return env
ENV=defs({'parse_json_object','safe_score','is_substantive_answer','derive_report_scores'}, {'json':json,'re':re})
def chat(prompt,source):
 msgs=[{'role':'system','content':'You are an expert interviewer and assessor across industries and professions. Adapt your evaluation to the role and output ONLY valid JSON matching the requested schema.'},{'role':'user','content':prompt}]
 chunks=[]
 try:
  with httpx.Client(timeout=httpx.Timeout(60,connect=15)) as c:
   with c.stream('POST','https://api.groq.com/openai/v1/chat/completions',headers={'Authorization':'Bearer '+KEY,'Content-Type':'application/json'},json={'model':MODEL,'messages':msgs,'stream':True}) as r:
    r.raise_for_status()
    for line in r.iter_lines():
     if not line.startswith('data: '): continue
     raw=line[6:]
     if raw=='[DONE]': break
     delta=json.loads(raw).get('choices',[{}])[0].get('delta',{}).get('content')
     if delta: chunks.append(delta)
 except httpx.HTTPStatusError as exc:
  LAST_ERROR.update(status=exc.response.status_code,type=type(exc).__name__); raise
 except Exception as exc:
  LAST_ERROR.update(status=None,type=type(exc).__name__); raise
 return ENV['parse_json_object'](''.join(chunks))
metric_logger=logging.getLogger('metrics'); metric_logger.disabled=True
evalenv={'logger':metric_logger,'request_json':chat,'domain':DOMAIN,'role':ROLE,'difficulty':DIFFICULTY,'asyncio':asyncio,'httpx':httpx}
evnode=next(n for n in ast.walk(TREE) if isinstance(n,ast.AsyncFunctionDef) and n.name=='evaluate_answer')
evnode=SyncAwait().visit(ast.FunctionDef(name=evnode.name,args=evnode.args,body=evnode.body,decorator_list=[],returns=evnode.returns,type_comment=None))
ast.fix_missing_locations(evnode); exec(compile(ast.Module(body=[evnode],type_ignores=[]),str(SRC),'exec'),evalenv); evaluate=evalenv['evaluate_answer']
Q=['How would you calm a frustrated customer?','How do you prioritize urgent support requests?','How do you investigate an unreproducible bug?','What belongs in an engineering escalation?','How do you explain a product limitation?']
A=['I would acknowledge impact, listen, summarize, set an update time, investigate, and document actions without promising an unverified fix.','I rank by customer impact, number affected, security or data risk, and service target, while updating those waiting.','I collect timestamps, device details, account context, steps, and logs, compare a working case, test one variable, and record evidence.','I include customer impact, expected and actual behavior, reproduction steps, timestamps, logs, completed troubleshooting, and requested action.','I explain current support, why the limitation applies, and workarounds, without claiming an unconfirmed delivery date.']
S=[A[i%5] for i in range(20)]; S[-1]='I would investigate, document the outcome, and update the customer. '*170
def row(i,q,a,e): return {'question_number':i+1,'question':q,'candidate_answer':a,'answer':a,'is_substantive_answer':True,'evaluation':e,'score':e.get('score',0),'communication_score':e.get('communication_score',0)}
def final_prompt(rs):
 return f'''Generate a final interview report based on the following candidate evaluations. Assess fit for the specified role and domain; do not assume this is a technology role:
Domain: {DOMAIN}
Role: {ROLE}
Difficulty: {DIFFICULTY}

Evaluations:
{json.dumps(rs,indent=2)}

Provide a JSON response matching this schema exactly:
- strengths (list of strings)
- weaknesses (list of strings)
- final_feedback (string summarizing performance)

Do not provide numeric scores or a hiring recommendation. Those are calculated
deterministically from the recorded answer evaluations.
'''
lat=[]; errors=[]; longcase=None
for i,a in enumerate(S):
 t=time.perf_counter_ns()
 try:
  e=evaluate(Q[i%5],a)
  if e.get('status')=='evaluation_failed':
   errors.append({'sample':i+1,'error':f"HTTP {LAST_ERROR['status']}" if LAST_ERROR['status'] else LAST_ERROR['type']})
  else:
   lat.append((time.perf_counter_ns()-t)/1e6)
  if i==19: longcase={'characters':len(a),'returned_score':'score' in e}
 except Exception as ex:
  errors.append({'sample':i+1,'error':type(ex).__name__})
  if i==19: longcase={'characters':len(a),'error':type(ex).__name__}
 finally:
  if i < len(S)-1: time.sleep(2)
if errors:
 print(json.dumps({'live_metrics':'NOT MEASURABLE','reason':'one or more evaluations failed; ending live run before dependent metrics','latency_ms':{'attempted':len(lat)+len(errors),'successful':len(lat),'failed':len(errors),'p50':statistics.median(lat) if lat else None,'p95_nearest_rank':sorted(lat)[math.ceil(.95*len(lat))-1] if lat else None,'max':max(lat) if lat else None},'errors':errors,'delay_between_calls_seconds':2,'temperature':'omitted in source; provider default','long_answer_case':longcase,'caveats':['Only successful calls included in latency distribution.','No LiveKit room/audio or persistence call.','The measurement transport is synchronous HTTPX; production uses the LiveKit Groq plugin.']},indent=2)); sys.exit(2)
runs=[]
for rep in range(5):
 rs=[]
 for i,a in enumerate(A): rs.append(row(i,Q[i],a,evaluate(Q[i],a)))
 runs.append(ENV['derive_report_scores'](rs))
totals={}
for n in (3,5,7,10):
 rs=[]; start=time.perf_counter_ns()
 for i in range(n):
  q,a=Q[i%5],A[i%5]; rs.append(row(i,q,a,evaluate(q,a)))
 nt=time.perf_counter_ns(); chat(final_prompt(rs),'FINAL_REPORT')
 totals[str(n)]={'answer_evaluation_plus_report_ms':(time.perf_counter_ns()-start)/1e6,'final_narrative_ms':(time.perf_counter_ns()-nt)/1e6}
sd={k:statistics.pstdev(x[k] for x in runs) for k in ('overall_score','technical_score','communication_score')}
print(json.dumps({'model':MODEL,'temperature':'omitted in source; provider default','latency_ms':{'attempted':20,'successful':len(lat),'failed':len(errors),'p50':statistics.median(lat) if lat else None,'p95_nearest_rank':sorted(lat)[math.ceil(.95*len(lat))-1] if lat else None,'max':max(lat) if lat else None},'evaluation_errors':errors,'consistency':{'transcripts':5,'repeats_each':5,'population_stddev':sd,'runs':runs},'interview_report_ms':totals,'long_answer_case':longcase,'internal_test_set':{'sample_answers':20},'caveats':['Source evaluator AST body and prompt used; async await adapted to synchronous harness.','Synchronous streaming Groq HTTP transport, same model and messages; SDK/plugin transport differs.','No LiveKit room/audio, report-save API, or persistence call.','Harness per-call HTTP timeout is 60 seconds; source has no per-answer timeout; final report source timeout is 15 seconds.']},indent=2))
