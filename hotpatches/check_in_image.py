"""Run inside a built image to prove the thought_signature hotpatch round-trips.

    docker run --rm -i -w /app/backend -e WEBUI_SECRET_KEY=x --entrypoint python <image> - < hotpatches/check_in_image.py

Every line must end in True.
"""
import json
from open_webui.utils.misc import convert_output_to_messages
from open_webui.utils.tool_search import split_tool_call_batches, CALL_TOOL_NAME
sig={'google':{'thought_signature':'SIG'}}
def tcs(msgs): return [tc for m in msgs for tc in (m.get('tool_calls') or [])]
# a) single call with signature
out=[{'type':'function_call','id':'c1','call_id':'c1','name':'get_time','arguments':'{"city":"Oslo"}','status':'completed','extra_content':sig},
     {'type':'function_call_output','call_id':'c1','output':[{'type':'input_text','text':'12:00'}],'status':'completed'}]
t=tcs(convert_output_to_messages(out)); print('A single keeps sig:', t[0].get('extra_content')==sig)
# b) no signature -> no key
out2=[dict(out[0]),out[1]]; out2[0].pop('extra_content')
t=tcs(convert_output_to_messages(out2)); print('B no sig, no key:', 'extra_content' not in t[0])
# c) tool-search batch of two
call={'id':'b1','type':'function','extra_content':sig,'function':{'name':CALL_TOOL_NAME,'arguments':json.dumps({'calls':[{'tool_name':'x','params':{}},{'tool_name':'y','params':{}}]})}}
members=split_tool_call_batches([call],{CALL_TOOL_NAME:{'tool_id':f'builtin:{CALL_TOOL_NAME}'}})
print('C split copies sig to members:', all(m.get('extra_content')==sig for m in members), len(members))
out3=[]
for m in members:
    out3.append({'type':'function_call','id':m['id'],'call_id':m['id'],'name':m['function']['name'],'arguments':m['function']['arguments'],'status':'completed','provider_batch':m['provider_batch'],'extra_content':m['extra_content']})
for m in members:
    out3.append({'type':'function_call_output','call_id':m['id'],'output':[{'type':'input_text','text':'ok'}],'status':'completed'})
t=tcs(convert_output_to_messages(out3)); print('C batch replay: calls',len(t),'id',t[0]['id'],'keeps sig:',t[0].get('extra_content')==sig)
