"""Purpose choices for a browser visit, using the desktop's durable allowance."""
from datetime import datetime
import re
from .focus import BROWSERS,domain
from .website_identity import policy_site_blocked
from .session_choices import OpeningQuestion,allowance_activity,counts_time


def rules(runtime):
    result=[]
    for key,budget in runtime.state.budgets.items():
        if getattr(budget,"locked",""):continue
        plan=runtime.state.plans.get(key,{})
        if not any(s.get('session_choice') and s.get('targets',{}).get('site',{}).get('enabled',True) for s in plan.get('steps',())): continue
        domains=[m['value'] for m in budget.members if m['kind']=='site']
        all_sites={'kind':'category','value':'sites'} in budget.members
        if domains or all_sites:
            rule=dict(domains=domains,all=all_sites)
            if any(o.get('allow_focus') for s in plan['steps'] if s.get('targets',{}).get('site',{}).get('enabled',True)
                   for o in s.get('session_choice',{}).get('options',())):
                rule['focus']=True
            result.append(rule)
    return result


def without_focus(app):
    # Rebuild the legacy site block separately. An overlapping time limit
    # must still apply even when a work answer grants a focus exception.
    base=dict(app.focus.policy(app.settings.wellbeing_rules),active=False,mode='blocklist',allow=[],block=[],wide_block=[])
    policy=app.wellbeing.policy(base,datetime.now().astimezone(),app.restrictions.delegated_website_rules())
    return {key:policy[key] for key in ('active','mode','allow','block','wide_block','site_boundaries') if key in policy}


def request(app,data,choose=False):
    allowed={'browser','domain','visit'}|({'budget','step','choice'} if choose else set())
    if set(data)!=allowed or data.get('browser') not in BROWSERS.values(): raise ValueError('Invalid opening choice.')
    host=domain(data['domain']); token=data['visit']
    if not isinstance(token,str) or not re.fullmatch('[a-f0-9]{32}',token): raise ValueError('Invalid opening choice.')
    runtime=app.restrictions;runtime.prepare(datetime.now().astimezone());ledger=runtime.choices.ledger
    atom=('','',host);keys=runtime.matching(atom)
    base=app.wellbeing.policy(app.focus.policy(app.settings.wellbeing_rules),datetime.now().astimezone(),runtime.delegated_website_rules())
    focus_only=app.focus.restricting and app.focus.settings.site_blocked(host,app.settings.wellbeing_rules)
    blocked=policy_site_blocked(without_focus(app) if focus_only else base,host)
    if focus_only:
        questions=[step['session_choice'] for key in keys for step in runtime.state.plans[key]['steps']
                   if step.get('session_choice') and step.get('targets',{}).get('site',{}).get('enabled',True)]
        if not questions or any(not any(o.get('allow_focus') for o in q['options']) for q in questions): blocked=True
    subject='site:'+host
    covers={key for key in keys if runtime.state.action(key,subject)}
    switchable={key for key in covers if runtime.state.usage_choice_cover(key,subject)}
    if blocked or covers-switchable:
        runtime.choices.remember_web_exemptions(data['browser'],host,token,())
        return dict(accepted=False,choice=None,blocked=True)
    pending=[];selected=None;accepted=False;unmetered=set()
    for key in keys:
        budget=runtime.state.budgets[key]
        activity=allowance_activity(budget.members,atom,'site',boundaries=app.settings.budget_site_boundaries)
        visit='web:'+data['browser']+':'+host+':'+budget.day+':'+token
        for step in runtime.state.plans[key]['steps']:
            value=step.get('session_choice')
            if not value or not step.get('targets',{}).get('site',{}).get('enabled',True): continue
            lock=runtime.state.choice_lock(key,'site:'+host,value)
            q=OpeningQuestion(key,step['id'],budget.day,visit,value,activity,budget.name,lock,focus_only)
            q,answer=ledger.resolve(q,runtime.state.now)
            if answer is not None and not counts_time(value,answer):unmetered.add(key)
            if choose and key==data['budget'] and step['id']==data['step']:
                if answer is None:selected=q
                else:accepted=answer==data['choice']
            if answer is None:pending.append(q)
    if selected is not None:
        group=selected.matching(pending)
        accepted=ledger.choose_group(group,data['choice'],runtime.state.now)
        if accepted:
            from .shared_choices import shared
            if any(shared(app.settings.budget_devices.get(q.budget),app.settings) for q in group):
                app.schedule_statistics_event()
            pending=[q for q in pending if q not in group]
            unmetered.update(q.budget for q in group if not counts_time(q.value,ledger.recorded(q)))
    choice=None
    if switchable-set(unmetered) and not pending:
        runtime.choices.remember_web_exemptions(data['browser'],host,token,())
        return dict(accepted=False,choice=None,blocked=True)
    if pending:
        first=pending[0];group=first.matching(pending)
        choice=dict(budget=first.budget,step=first.step,name=' · '.join(dict.fromkeys(q.name for q in group)),
                    question=first.value['question'],allocation=first.value.get('allocation','shared'),grouped=len(group)>1,
                    options=ledger.group_options(group))
    exemptions=sorted(unmetered) if not choice else []
    runtime.choices.remember_web_exemptions(data['browser'],host,token,exemptions)
    result=dict(accepted=accepted,choice=choice,blocked=False,unmetered=exemptions)
    if focus_only and not choice:result['access']=[*exemptions,'@focus']
    return result
