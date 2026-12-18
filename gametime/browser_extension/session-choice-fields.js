import {el, field, check, button, helpNote, t, uid} from './client.js';

const previousLimits = new WeakMap();

export function defaultChoices() {
  return {question:t('Why are you opening this?'), allocation:'shared', remember_minutes:0, options:[
    {id:uid(),label:t('For work'),limit:null,count_time:false}, {id:uid(),label:t('Just checking'),limit:null}]};
}

export function choiceFields(step, changed, redraw, scopes, {singleMember, multipleTypes}) {
  const box = el('div', {class:'stack'});
  const value = step.session_choice;
  if (!singleMember && value.options.some(o=>o.limit!==null)) box.append(field('Session allowance',value.allocation || 'shared',allocation=>{value.allocation=allocation;changed();},
    {options:[['shared','Shared allowance'],['activity','Separate allowance per member']]}));
  box.append(field('Question', value.question, text => {value.question=text;changed();}, {required:true,maxLength:180}));
  box.append(field('Do not ask again for (minutes)',value.remember_minutes || 0,n=>{value.remember_minutes=n;changed();},
    {type:'number',min:0,max:1440,step:1,required:true}));
  for (const option of value.options) {
    const row = el('div', {class:'subcard stack'}), remove = button('Remove choice', () => {
      if (value.options.length <= 2) return;
      value.options = value.options.filter(item=>item.id!==option.id);changed();redraw();
    }, 'quiet');
    row.append(el('div', {class:'row'},
      field('Choice name', option.label, text=>{option.label=text;changed();}, {required:true,maxLength:120}), value.options.length>2 ? remove : null),
      check('Unlimited openings', option.limit===null, unlimited=>{
        if(unlimited)previousLimits.set(option,option.limit);
        option.limit=unlimited?null:previousLimits.get(option)??2;
        changed();redraw();
      }));
    if (option.limit!==null) row.append(field('Daily sessions',option.limit,n=>{option.limit=n;changed();},
      {type:'number',min:1,max:10000,step:1,required:true}));
    row.append(check('Count time toward this budget',option.count_time!==false,enabled=>{
      if(enabled) delete option.count_time;
      else option.count_time=false;
      changed();
    }));
    row.append(check('Allow during focus even if blocked',option.allow_focus===true,enabled=>{
      if(enabled) option.allow_focus=true;
      else delete option.allow_focus;
      changed();
    }));
    box.append(row);
  }
  const add = button('Add choice',()=>{
    if (value.options.length>=8) return;
    value.options.push({id:uid(),label:t('New choice'),limit:null});changed();redraw();
  },'quiet');
  add.disabled=value.options.length>=8;
  box.append(add,helpNote('Shared: all members use the same count for each answer. Separate: each application or website gets the full count for each answer.',
    'For this many minutes, this device remembers your answer when you return to the same activity. Returning does not use another allowance or extend the delay. Zero asks on every return. Other restrictions still apply.',
    'The number of openings and the time budget are independent. Turn off time counting for an answer to keep it available after the minutes run out. Other restrictions still apply.',
    'On budgets shared across devices, limited answers count together after sync. Local or per-device budgets count separately. Counts reset at budget renewal. Keep the desktop app running to show opening questions on this computer.'));
  for (const scope of scopes) {
    if (!multipleTypes && step.targets?.[scope]?.enabled!==false) continue;
    box.append(check(scope==='app'?'Ask for applications':scope==='android'?'Ask for Android apps':'Ask for websites',step.targets?.[scope]?.enabled!==false,enabled=>{
      step.targets??={};(step.targets[scope]??={}).enabled=enabled;changed();redraw();
    }));
  }
  return box;
}
