import React from 'react';
import {host,useValue} from '@hermes/plugin-sdk';
const h=React.createElement;
const confirmedLabel={send_message:'Delivery confirmed',acknowledge_message:'Acknowledgement confirmed',
  update_task:'Task update confirmed',decide_task_lesson:'Lesson decision confirmed',record_skill_use:'Lesson outcome confirmed'};
function Panel({ctx}) {
  const profile=useValue(host.state.profile);
  const gateway=useValue(host.state.gateway);
  const connection=useValue(host.state.connectionId);
  const route=JSON.stringify([connection,profile,gateway]);
  // A route change owns a fresh cache, even when two gateways share a profile name.
  return h(Evidence,{ctx,route,key:route});
}
function Evidence({ctx,route}) {
  const [data,setData]=React.useState(null);
  const [error,setError]=React.useState(false);
  const [loading,setLoading]=React.useState(false);
  const active=React.useRef(false);
  const request=React.useRef(0);
  async function refresh(){
    const id=++request.current;
    const current=()=>active.current && id===request.current && route===JSON.stringify([host.state.connectionId.get(),host.state.profile.get(),host.state.gateway.get()]);
    setLoading(true);
    try{const next=await ctx.rest('/status');if(current()){setData(next);setError(false);}}
    catch{if(current())setError(true);}
    finally{if(current())setLoading(false);}
  }
  React.useEffect(()=>{active.current=true;refresh();return()=>{active.current=false;request.current++;};},[]);
  return h('section',{style:{padding:20,color:'var(--ui-text-primary)',overflowWrap:'anywhere'}},
    h('h2',null,'Dead Drop'),h('p',null,'Receipts for the selected profile. Agents can keep working with this pane closed.'),
    h('button',{onClick:refresh,disabled:loading},loading?'Checking…':'Refresh status'),
    error?h('p',{role:'alert'},'Connection unavailable. Previous evidence may be stale.'):null,
    h('p',null,data?.state || (error?'Local evidence unavailable':'Loading local evidence...')),
    data?.used_slots?h('p',null,`Used slots: messages ${data.used_slots.messages} · lesson updates ${data.used_slots.lesson_updates}`):null,
    h('p',null,'See limits and remaining slots with /dead-drop settings. Edit them in Settings → Plugins → dead-drop-hermes.'),
    h('ul',null,...(data?.recent||[]).map(row=>h('li',{key:row.key,style:{padding:'8px 0'}},
      h('strong',null,row.completed?(confirmedLabel[row.tool]||'Operation confirmed'):'Pending or unconfirmed'),
      h('div',null,`${row.tool} · ${row.attempts} attempt(s)`),
      h('code',null,row.key),row.error?h('p',null,row.error):null))),
    h('p',null,'Delivery does not prove peer execution, review, or owner approval. No message contents are shown here.'));
}
export default {id:'dead-drop-hermes',name:'Dead Drop',defaultEnabled:false,register(ctx){ctx.register({id:'exchanges',area:'panes',title:'Dead Drop',data:{placement:'right',width:'340px'},render:()=>h(Panel,{ctx})});}};
