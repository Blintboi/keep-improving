import "./sites.js";
import {
  api,
  el,
  button,
  card,
  check,
  field,
  note,
  helpNote,
  t,
  icon,
  clone,
  uid,
  timeText,
  minutes,
  modal,
  confirmAction,
} from "./client.js";
import {
  rulesPanel,
  protectedDisplay,
  updatesPanel,
  iconUpload,
} from "./library-ui.js";
import { activityImage } from "./activity-images.js";
import { choiceFields, defaultChoices } from './session-choice-fields.js';
const grid = (...items) => el("div", { class: "grid" }, items);
const number = (name, obj, key, min, max, scale = 1) =>
  field(name, obj[key] / scale, (v) => (obj[key] = v * scale), {
    type: "number",
    min,
    max,
    required: true,
    step: 1,
  });
function weekdays(value, changed) {
  return el(
    "div",
    { class: "stack" },
    el("h3", {}, t("Active days")),
    el(
      "div",
      { class: "days" },
      ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].map((name, day) =>
        check(name, value.includes(day), (enabled) => {
          if (enabled) value.push(day);
          else value.splice(value.indexOf(day), 1);
          value.sort();
          changed();
        }),
      ),
    ),
  );
}

function deviceScope(ctx, rule, budget, changed) {
  const data = ctx.state.device_scopes;
  if (!data) return note("Devices");
  const selections = (data.devices || []).map(d => [{mode: "device", device: d.id}, d.name]);
  if (data.connection) {
    selections.push([{mode: "all"}, t("All linked devices")]);
    for (const [id, group] of Object.entries(data.groups || {}))
      if (group.connection === data.connection) selections.push([{mode: "group", group: id}, group.name]);
  }
  const key = s => s.mode + ":" + (s.device || s.group || "");
  const current = rule.devices || {mode: "device", device: data.local};
  if (!selections.some(([s]) => key(s) === key(current))) selections.push([current, t("Unavailable device or group")]);
  return el("div", {class: "stack"},
    field("Devices", key(current), value => {
      rule.devices = clone(selections.find(([s]) => key(s) === value)[0]);
      if (data.connection) rule.devices.connection = data.connection;
      if (budget) rule.devices.accounting = "shared";
      changed();
    }, {options: selections.map(([s, name]) => [key(s), name])}),
    helpNote(budget ? "Selected devices share one allowance. Offline totals use the last synchronization." : "This notification appears on the selected devices."));
}

const includesAllGames = members =>
  members.some(m => m.kind === "category" && m.value === "games");

export function effectiveMembers(members) {
  return includesAllGames(members) ? members.filter(m => m.kind !== "game") : members;
}

// Drafts keep the individual choices so removing All games restores them.
function budgetForSave(draft) {
  const budget = clone(draft);
  if (budget.members) budget.members = effectiveMembers(budget.members);
  for (const condition of budget.unlock?.conditions || []) {
    if (condition.kind === "time") condition.members = effectiveMembers(condition.members);
  }
  return budget;
}

export function budgetEditor(ctx, source) {
  ctx.edit(
    source.name || "Shared budget",
    "budget:" + source.key,
    clone(source),
    (body, b, redraw, changed) => {
      const basic = card(
        el(
          "div",
          { class: "row spread" },
          el(
            "h2",
            {},
            t(b.kind === "computer" ? "Computer-use period" : "Shared budget"),
          ),
          check("Enabled", b.enabled, (v) => {
            b.enabled = v;
            if (b.kind === "computer") b.values.bedtime_enabled = v;
          }),
        ),
        field("Budget name", b.name, (v) => (b.name = v), {
          maxLength: 80,
          required: true,
        }),
      );
      if (b.kind === "computer")
        basic.append(
          grid(
            field(
              "Reminder",
              timeText(b.values.bedtime_warning_minute),
              (v) => (b.values.bedtime_warning_minute = minutes(v)),
              { type: "time", required: true },
            ),
            field(
              "Bedtime",
              timeText(b.values.bedtime_minute),
              (v) => (b.values.bedtime_minute = minutes(v)),
              { type: "time", required: true },
            ),
            field(
              "Resume",
              timeText(b.values.bedtime_resume_minute),
              (v) => (b.values.bedtime_resume_minute = minutes(v)),
              { type: "time", required: true },
            ),
          ),
          el(
            "div",
            { class: "stack" },
            check(
              "Bedtime reminder",
              b.values.bedtime_warning_enabled,
              (v) => (b.values.bedtime_warning_enabled = v),
            ),
            check(
              "Enforce bedtime",
              b.values.bedtime_minimize,
              (v) => (b.values.bedtime_minimize = v),
            ),
            check(
              "Include bedtime in remaining time",
              b.values.bedtime_caps_budget,
              (v) => (b.values.bedtime_caps_budget = v),
            ),
          ),
        );
      else {
        const members = el("div", { class: "list" });
        const allGames = includesAllGames(b.members);
        for (const [i, m] of b.members.entries()) {
          if (allGames && m.kind === "game") continue;
          const name =
            m.kind === "category"
              ? t(
                  {
                    games: "All games",
                    apps: "All applications",
                    sites: "All websites",
                  }[m.value],
                )
              : m.kind === "game"
                ? ctx.state.games.find((g) => g.id === m.value)?.name || t("Removed game")
                : m.value;
          members.append(
            el(
              "div",
              { class: "item" },
              activityImage(m, name),
              el("span", { class: "grow" }, name),
              b.kind === "group"
                ? button(
                    "Remove",
                    () => {
                      b.members.splice(i, 1);
                      changed();
                      redraw();
                    },
                    "quiet",
                  )
                : null,
            ),
          );
        }
        basic.append(
          el("div", { class: "separator" }),
          el(
            "div",
            { class: "row spread" },
            el("h3", {}, t("Members")),
            b.kind === "group"
              ? button(
                  "Add member",
                  () =>
                    pickMember(ctx, (m) => {
                      if (
                        !b.members.some(
                          (old) => old.kind === m.kind && old.value === m.value,
                        )
                      )
                        b.members.push(m);
                      changed();
                      redraw();
                    }, b.members),
                  "quiet",
                )
              : null,
          ),
          members,
        );
      }
      basic.append(
        el("div", { class: "separator" }),
        weekdays(b.days, changed),
      );
      if (b.kind !== "computer") basic.append(deviceScope(ctx, b, true, changed));
      body.append(basic);
      if (b.kind !== "computer")
        body.append(
          unlockEditor(ctx, b, redraw, changed),
          actionsEditor(ctx, b, redraw, changed),
          card(
            check("Use a daily minute limit", b.usage, (v) => {
              b.usage = v;
              changed();
              redraw();
            }),
            b.usage ? number("Daily limit (minutes)", b, "seconds", 0, 1440, 60) : null,
          ),
          card(
            el("h2", {}, t("Countdown appearance")),
            check("Show countdown", b.overlay, (v) => {
              b.overlay = v;
              if (b.kind === "game") (b.appearance ??= {}).overlay_enabled = v;
            }),
            el(
              "details",
              {},
              el("summary", {}, t("Countdown appearance")),
              appearanceFields(
                b.appearance ?? (b.appearance = {}),
                ctx.state.settings,
                false,
              ),
            ),
          ),
        );
    },
    "budget.save",
    budgetForSave,
  );
}

function unlockEditor(ctx,b,redraw,changed) {
  const box=card(el('h3',{},t('Unlock conditions')));
  box.classList.add("stack","unlock-conditions");
  const items=b.unlock?.conditions || [];
  const refresh=()=>{changed();redraw();};
  function add(kind,members=[]) {
    b.unlock ??= {mode:'all',conditions:[]};
    b.unlock.conditions.push({id:uid(),kind,amount:kind==='rounds'?1:25,members:clone(members)});
    refresh();
  }
  if(items.length>1) box.append(field('Unlock when',b.unlock.mode,v=>{
    b.unlock.mode=v;changed();
  },{options:[['all','All conditions'],['any','Any condition']]}));
  for (const [i,c] of items.entries()) {
    const timed=c.kind==='time';
    const row=el('div',{class:'stack unlock-row'},
      el('div',{class:'row spread'},
        number(timed?'Total minutes':'Completed Pomodoros',c,'amount',1,timed?1440:100),
        button('Remove',()=>{
          items.splice(i,1);
          if(!items.length)b.unlock=null;
          refresh();
        },'quiet')));
    if(timed) {
      const allGames = includesAllGames(c.members);
      for(const [j,m] of c.members.entries()) {
        if (allGames && m.kind === "game") continue;
        const name=m.kind==='game'?ctx.state.games.find(g=>g.id===m.value)?.name || t('Removed game'):m.kind==='category'?
          t({apps:'All applications',games:'All games',sites:'All websites'}[m.value]):m.value;
        row.append(el('div',{class:'item'},el('span',{class:'grow'},name || m.value),
          c.members.length>1?button('Remove',()=>{c.members.splice(j,1);c.id=uid();refresh();},'quiet'):null));
      }
      row.append(button('Add member',()=>pickMember(ctx,m=>{
        if(!c.members.some(old=>old.kind===m.kind && old.value===m.value)) {
          c.members.push(m);c.id=uid();refresh();
        }
      },c.members),'quiet'));
    }
    box.append(row);
  }
  if(items.length<8) {
    const groups=ctx.state.budgets.filter(g=>g.key!==b.key && g.members?.length);
    box.append(el('div',{class:'row'},
      button('Add Pomodoro condition',()=>add('rounds')),
      button('Add time condition',()=>pickMember(ctx,m=>add('time',[m])))));
    if(groups.length)box.append(field('Copy members from another budget…','',key=>{
      const group=groups.find(g=>g.key===key);
      if(group)add('time',group.members);
    },{options:[['','—'],...groups.map(g=>[g.key,g.name])]}));
  }
  if(items.length){
    const steps=b.plan?.steps || [];
    const options=[['','Once per budget day'],['break','Before first use and after each break starts']];
    const names=[];
    for(const step of steps) for(const option of step.session_choice?.options || []){
      options.push(['choice:'+step.id+':'+option.id,t('Before each selection')+' · '+option.label]);
      names.push(option);
    }
    const value=b.unlock.repeat || '';
    if(!options.some(([key])=>key===value))delete b.unlock.repeat;
    if(!b.unlock.repeat?.startsWith('choice:'))delete b.unlock.consumption;
    const repeat=field('Require completion',b.unlock.repeat || '',key=>{
      if(key)b.unlock.repeat=key;else delete b.unlock.repeat;
      refresh();
    },{options});
    const select=repeat.querySelector('select');
    select.addEventListener('focus',()=>names.forEach((o,i)=>select.options[i+2].textContent=t('Before each selection')+' · '+o.label));
    box.append(repeat);
    if(b.unlock.repeat?.startsWith('choice:'))box.append(field('Use each unlock',b.unlock.consumption || '',key=>{
      if(key)b.unlock.consumption=key;else delete b.unlock.consumption;
      changed();
    },{options:[['','Follow the session allowance'],['activity','Once per member'],['shared','Once for the whole budget']]}));
    box.append(note(b.unlock.repeat==='break'
      ? steps.some(s=>s.kind==='break'&&!s.session_choice)
        ? 'Complete the conditions again from the start of each break. Wait for the break to end too.'
        : 'Add a break under actions to repeat the conditions.'
      : b.unlock.repeat ? 'Only the selected answer uses an unlock.'
        : names.length ? 'Access stays open until this budget renews. Other limits still apply.'
          : 'Add an opening choice under actions to require completion for just one answer.'));
  }
  return box;
}

// Editor-only values must never become part of a saved rule or a shared plan.
const timingDrafts = new WeakMap();
function actionsEditor(ctx, b, redraw, changed) {
  const members = b.members || [];
  const types = new Set(members.map(m => m.kind === 'category' ? (m.value === 'sites' ? 'site' : 'app')
    : ['game','app'].includes(m.kind) ? 'app' : m.kind));
  if (b.kind === 'shared' || b.kind === 'game') types.add('app');
  const scopes = ['app','site','android'].filter(scope=>types.has(scope));
  const multipleTypes = types.size>1;
  const singleMember = b.kind === 'game' || (b.kind !== 'shared' && members.length===1 && members[0].kind!=='category');
  function addAction(kind) {
    b.plan??={...clone(ctx.state.default_plan),legacy:true,legacy_warning:true};
    if(b.plan.steps.length>=20)return;
    const step=clone(ctx.state.default_step);
    step.id=uid();
    if(kind==='choice') {
      // The interoperable question record is ignored by session counters.
      Object.assign(step,{kind:'cover',time_mode:'sessions',offset:1,session_choice:defaultChoices()});
      b.plan.steps.push(step);changed();redraw();return;
    }
    step.kind=kind==='restrict'?'cover':kind;
    step.sound=kind==='notify';step.popup=kind==='notify';
    step.targets=kind==='restrict'?{app:{enabled:true,mode:'cover'},site:{enabled:true,mode:'cover'}}:
      {app:{enabled:true},site:{enabled:true}};
    if(kind==='break')Object.assign(step,{time_mode:'usage',offset:1800,break_mode:'cover',break_minutes:5});
    else if(!b.usage)Object.assign(step,{time_mode:'usage',offset:b.seconds>0?b.seconds:3600});
    b.plan.steps.push(step);changed();redraw();
  }
  const needsConsent = step => {
    if (step.session_choice || step.kind === 'notify') return false;
    const cases = step.targets ? ['app','site'].filter(scope=>step.targets[scope]?.enabled!==false) : [null];
    return cases.some(scope=>{
      const options = step.targets?.[scope] || {};
      let mode = step.kind==='break' ? options.break_mode ?? step.break_mode : options.mode ?? step.kind;
      if (scope==='site' && ['minimize','restrict'].includes(mode)) mode='cover';
      return mode==='close' || step.kind!=='break' && (mode==='restrict' ||
        ['cover','minimize'].includes(mode) && (options.extension_minutes ?? b.plan.extension_minutes)>0);
    });
  };
  const box = card(
    el(
      "div",
      { class: "row spread" },
      el("h2", {}, t("Actions")),
      el('div',{class:'row'},...['restrict','break','notify','choice'].map((kind,index)=>{
        const add=button(['Restriction','Break','Warning','Opening choice'][index],()=>addAction(kind),kind==='restrict'?'primary':'');add.disabled=(b.plan?.steps.length || 0)>=20;return add;
      })),
    ),
  );
  if (b.legacy?.active) {
    const legacy = el("div", { class: "subcard stack" });
    if (b.kind === "shared") {
      legacy.append(
        check("Warning", b.legacy.warning, (v) => {
          b.legacy.warning = v;
          changed();
          redraw();
        }),
        ...(b.legacy.warning
          ? [
              number(
                "After usage (minutes)",
                b.legacy,
                "warning_seconds",
                0,
                1440,
                60,
              ),
            ]
          : []),
        check("Restriction", b.legacy.restriction, (v) => {
          b.legacy.restriction = v;
          changed();
          redraw();
        }),
        ...(b.legacy.restriction
          ? [
              number(
                "After usage (minutes)",
                b.legacy,
                "restriction_seconds",
                1,
                1440,
                60,
              ),
            ]
          : []),
      );
    } else
      legacy.append(
        check(
          "Restrict when the budget runs out",
          b.kind === "game" ? b.legacy.enforce : b.enforce,
          (v) => {
            b.legacy.enforce = v;
            b.enforce = v;
          },
        ),
      );
    box.append(legacy);
  }
  if (!b.plan) return box;
  const consent = el("div", {});
  for (const [index, s] of b.plan.steps.entries()) {
    // Earlier panels wrote a restriction-only default into unsaved break drafts.
    if (s.kind==="break") {
      for (const options of Object.values(s.targets || {})) {
        if (options.mode==="cover") delete options.mode;
      }
    }
    const type =
        s.kind === "notify"
          ? "notify"
          : s.kind === "break"
            ? "break"
            : "restrict",
      section = el("section", { class: "subcard" });
    section.append(
      el(
        "div",
        { class: "row spread" },
        s.session_choice ? el('h3', {}, t('Opening choice')) : field(
          "Actions",
          type,
          (v) => {
            const fresh = clone(ctx.state.default_step);
            fresh.id = s.id;
            if (s.time_mode) {fresh.time_mode=s.time_mode;fresh.offset=s.offset;if(s.time_mode==='clock')fresh.clock_minute=s.clock_minute;}
            fresh.kind = v === "restrict" ? "cover" : v;
            if (v === "notify") fresh.popup = true;
            if (v === "break")
              Object.assign(fresh, {
                time_mode: s.time_mode || "usage",
                offset: s.time_mode ? s.offset : 1800,
                break_mode: "cover",
                break_minutes: 5,
              });
            fresh.targets = { app: { enabled: true }, site: { enabled: true } };
            if (v === "restrict") {
              fresh.targets.app.mode = "cover";
              fresh.targets.site.mode = "cover";
            }
            b.plan.steps[index] = fresh;
            changed();
            redraw();
          },
          {
            options: [
              ["notify", "Warning"],
              ["break", "Break"],
              ["restrict", "Restriction"],
            ],
          },
        ),
        button(
          "Delete",
          () => {
            b.plan.steps.splice(index, 1);
            changed();
            redraw();
          },
          "quiet danger",
        ),
      ),
    );
    if (s.session_choice) {
      section.append(choiceFields(s,changed,redraw,scopes,{singleMember,multipleTypes}));
      box.append(section);continue;
    }
    section.append(
      grid(
        field(
          "When",
          s.time_mode || "relative",
          (v) => {
            const modes = timingDrafts.get(s) || new Map();
            modes.set(s.time_mode || 'relative',{offset:s.offset,clock:s.clock_minute,early:s.allow_early_break});
            timingDrafts.set(s,modes);
            const prior = modes.get(v);
            delete s.clock_minute;
            delete s.allow_early_break;
            if (v === 'relative') delete s.time_mode;
            else s.time_mode = v;
            s.offset = prior?.offset ?? (v === 'sessions' ? 5 : v === 'usage' ?
              (type === 'break' ? 1800 : b.seconds > 0 ? b.seconds : 3600) : 0);
            if (v === 'clock') s.clock_minute = prior?.clock ?? 1200;
            if (v === 'usage' && prior?.early) s.allow_early_break = true;
            changed();
            redraw();
          },
          {
            options:
              type === "break"
                ? [
                    ["usage", "After usage (minutes)"],
                    ["clock", "At a time of day"],
                    ["sessions", "Daily session limit"],
                  ]
                : [
                    ["usage", "After usage (minutes)"],
                    ...(b.usage || !['usage','clock','sessions'].includes(s.time_mode)
                      ? [["relative", "Relative to limit (minutes)"]] : []),
                    ["clock", "At a time of day"],
                    ["sessions", "Daily session limit"],
                  ],
          },
        ),
        s.time_mode === "clock"
          ? field(
              "Time",
              timeText(s.clock_minute),
              (v) => (s.clock_minute = minutes(v)),
              { type: "time", required: true },
            )
          : s.time_mode === "sessions" ? number("Allowed sessions",s,"offset",1,10000) : number(
              s.time_mode === "usage"
                ? "After usage (minutes)"
                : "Relative to limit (minutes)",
              s,
              "offset",
              s.time_mode === "usage"
                ? type === "break"
                  ? 1
                  : 0
                : type === "notify"
                  ? -1440
                  : 0,
              1440,
              60,
            ),
      ),
    );
    if(s.time_mode==='sessions') section.append(helpNote("The action starts on the next session after the allowed count. The count resets at the budget renewal.",
      ...(type==='break'?["After the break, the same number of new sessions is allowed before the next break."]:[])));
    const perTargetLength = type === "break" &&
      (multipleTypes || scopes.some(scope => s.targets?.[scope]?.break_minutes != null));
    if (type === "break" && !perTargetLength)
      section.append(
        number("Break length (minutes)", s, "break_minutes", 1, 1440),
      );
    if(type==='break' && s.time_mode==='usage') section.append(
      check('Allow “Break now”',!!s.allow_early_break,v=>{
        if(v)s.allow_early_break=true;else delete s.allow_early_break;changed();redraw();
      }),
      ...(s.allow_early_break?[helpNote('After the full break, a fresh usage interval begins. Unused minutes do not carry over; the daily budget is not reset.')]:[]));
    const targets = el("div", { class: "grid" });
    for (const scope of scopes) {
      const options = s.targets?.[scope] || {},
        target = card(
          multipleTypes || options.enabled === false ? check(
            scope === "app" ? "Apply to applications" : scope === "android" ? "Apply to Android apps" : "Apply to websites",
            options.enabled !== false,
            (v) => {
              s.targets ??= {};
              s.targets[scope] = { ...options, enabled: v };
              changed();
              redraw();
            },
          ) : null,
        );
      if (perTargetLength && options.enabled !== false) {
        target.append(field("Break length (minutes)",options.break_minutes ?? s.break_minutes,minutes=>{
          s.targets ??= {};
          (s.targets[scope] ??= {}).break_minutes=minutes;
          changed();
        },{type:'number',min:1,max:1440,required:true}));
      }
      if (type === 'break' && options.enabled !== false) {
        const mode=scope==='android' ? 'cover' : options.break_mode ?? s.break_mode;
        if (scope==='app' || !['redirect','close'].includes(mode)) {
          target.append(field("Save allowance (minutes)",
            options.extension_minutes ?? (mode==='close' ? b.plan.extension_minutes : 0), minutes=>{
              s.targets ??= {};
              (s.targets[scope] ??= {}).extension_minutes=minutes;
              changed();
            },{type:'number',min:0,max:60,required:true}),
            helpNote("You can request save time once per break. The full break starts afterwards."));
        }
      }
      if (scope === 'android' && options.enabled !== false) {
        if (type === 'notify') {
          target.append(check("Sound", options.sound ?? s.sound, enabled => {
            s.targets ??= {};
            Object.assign(s.targets.android ??= {},{sound:enabled,popup:true});
            changed(); redraw();
          }));
        } else if (type!=='break' && !multipleTypes && !perTargetLength) continue;
      } else if (options.enabled !== false && type !== "notify") {
        const modeKey = type === "break" ? "break_mode" : "mode",
          mode = options[modeKey] || (type === "break" ? s.break_mode : s.kind),
          values =
            scope === "app"
              ? [
                  ["cover", "Cover"],
                  ["minimize", "Minimize"],
                  ["close", "Close"],
                ]
              : [
                  ["cover", "Cover"],
                  ["redirect", "Redirect"],
                  ["close", "Close"],
                ];
        if (mode === "restrict") values.push(["restrict", "Restriction"]);
        target.append(
          field(
            "Mode",
            mode,
            (v) => {
              s.targets ??= {};
              const entry = (s.targets[scope] ??= { enabled: true });
              entry[modeKey] = v;
              if (v === "redirect") entry.redirect_url ??= "";
              else delete entry.redirect_url;
              changed();
              redraw();
            },
            { options: values },
          ),
        );
        if (mode === "redirect")
          target.append(
            field(
              "Redirect URL",
              options.redirect_url || s.redirect_url || "",
              (v) => {
                s.targets ??= {};
                (s.targets[scope] ??= {
                  enabled: true,
                  break_mode: "redirect",
                }).redirect_url = v;
              },
              { type: "url", required: true },
            ),
          );
        if (type !== "break" && ["cover","minimize"].includes(mode)) target.append(
          field(
            "Save allowance (minutes)",
            options.extension_minutes ?? b.plan.extension_minutes,
            (v) => {
              s.targets ??= {};
              (s.targets[scope] ??= { enabled: true }).extension_minutes = v;
              consent.hidden = !b.plan.steps.some(needsConsent);
            },
            { type: "number", min: 0, max: 60, required: true },
          ),
        );
      } else if (type === "notify" && options.enabled !== false)
        target.append(
          check("Sound", options.sound ?? s.sound, (v) => {
            if (options.sound === undefined && !multipleTypes) s.sound = v;
            else { s.targets ??= {}; (s.targets[scope] ??= {}).sound = v; }
            // Keep the existing backend requirement without a second set of toggles.
            if (!s.sound && !s.popup) s.popup = true;
            changed(); redraw();
          }),
          check("Popup", options.popup ?? s.popup, (v) => {
            if (options.popup === undefined && !multipleTypes) s.popup = v;
            else { s.targets ??= {}; (s.targets[scope] ??= {}).popup = v; }
            if (!s.sound && !s.popup) s.sound = true;
            changed(); redraw();
          }),
        );
      targets.append(target);
    }
    if (targets.childElementCount) section.append(targets);
    box.append(section);
  }
  consent.append(
    note("Closing may lose unsaved work."),
    check(
      "I allow closing applications and tabs for this budget.",
      b.plan.close_confirmed,
      (v) => (b.plan.close_confirmed = v),
    ),
  );
  consent.hidden = !b.plan.steps.some(needsConsent);
  box.append(consent);
  return box;
}

export function notificationEditor(ctx, source) {
  const data = clone({ key: source.key, value: source.value });
  data.value.id ||= data.key.slice(10);
  data.value.days ||= [0,1,2,3,4,5,6];
  ctx.edit(
    source.title || "Notifications",
    "notification:" + data.key,
    data,
    (body, data, redraw, changed) => {
      const n = data.value,
        first = card(
          el(
            "div",
            { class: "row spread" },
            el("span", {}, t("Title")),
            check("Enabled", n.enabled, (v) => (n.enabled = v)),
          ),
          field("", n.title, (v) => (n.title = v), {
            "aria-label": t("Title"),
            maxLength: 80,
            required: !n.template,
            placeholder: source.title || "",
          }),
          field("Message", n.text, (v) => (n.text = v), {
            type: "textarea",
            maxLength: 1000,
            required: !n.template,
            rows: 4,
            placeholder: source.message || "",
          }),
          field(
            "Show notification",
            n.trigger,
            (v) => {
              n.trigger = v;
              if (v === "active_pc") {
                n.active_minutes ??= 60;
                n.repeat ??= true;
                delete n.devices;
                if (!n.title && !n.text) {
                  n.title = t("Time to stand up");
                  n.text = t("Take a short break and stretch.");
                  if (n.icon === "preset:bell") n.icon = "preset:stretch";
                }
              } else {
                delete n.active_minutes;
                delete n.repeat;
                delete n.away;
              }
              if (v !== "time") {
                delete n.additional_minutes;
                delete n.time_batch_id;
              }
              changed();
              redraw();
            },
            { options: ctx.state.triggers.filter(v => v.id !== "active_pc" ||
                (!source.key.startsWith("builtin:") && !source.value.devices)).map((v) => [v.id, v.name]) },
          ),
        );
      first.classList.add("notification-editor");
      if (n.trigger !== "active_pc") first.append(deviceScope(ctx, n, false, changed));
      first.append(weekdays(n.days, changed));
      if (n.trigger === "time") {
        const times = [n.minute, ...(n.additional_minutes || [])];
        const storeTimes = () => {
          n.minute = times[0];
          if (times.length > 1) {
            n.additional_minutes = times.slice(1);
            n.time_batch_id ||= crypto.randomUUID().replaceAll("-", "");
          } else {
            delete n.additional_minutes;
            delete n.time_batch_id;
          }
          changed();
        };
        times.forEach((value, index) => {
          const row = el("div", {class: "row"}, field("Time", value == null ? "" : timeText(value), v => {
            times[index] = v ? minutes(v) : null;
            storeTimes();
          }, {type: "time", required: true}));
          if (times.length > 1) row.append(button("Remove time", () => {
            times.splice(index, 1); storeTimes(); redraw();
          }, "quiet"));
          first.append(row);
        });
        if (times.length < 100) first.append(button("Add time", () => {
          let next = ((times.findLast(Number.isInteger) ?? 710) + 10) % 1440;
          const used = new Set(times);
          while (used.has(next)) next = (next + 1) % 1440;
          times.push(next); storeTimes(); redraw();
        }, "quiet"));
        if (times.length > 1) first.append(note("Each time creates a separate notification."));
      }
      if (n.trigger === "active_pc") {
        first.append(
          number("Active minutes", n, "active_minutes", 1, 1440),
          check("Repeat at this interval until daily reset", n.repeat, v => { n.repeat = v; changed(); }),
          note("Active time on this PC only. The inactivity and media settings apply. A break restarts the timer."),
        );
        const awayRows = [];
        for (const [i, member] of (n.away || []).entries()) {
          const title = member.kind === "game" ?
            ctx.state.games.find(g => g.id === member.value)?.name || t("Removed game") : member.value;
          awayRows.push(el("div", {class: "item"},
            el("span", {class: "grow wrap"}, title),
            button("Remove", () => {
              n.away.splice(i, 1);
              if (!n.away.length) delete n.away;
              changed(); redraw();
            }, "quiet")));
        }
        first.append(button("Away from the PC", () => pickMember(ctx, member => {
          if (member.kind === "app") member.value = member.value.split(/[\\/]/).pop().toLowerCase();
          n.away ??= [];
          if (!n.away.some(m => m.kind === member.kind && m.value === member.value))
            n.away.push(member);
          changed(); redraw();
        }, n.away, {away:true}), "quiet"), ...awayRows);
      }
      if (n.trigger === "pomodoros")
        first.append(number("Completed rounds today", n, "count", 1, 1000));
      first.append(
        el("div", {}, t("Icon")),
        el(
          "div",
          { class: "icons" },
          ctx.state.icons.map((i) =>
            el(
              "button",
              {
                type: "button",
                class:
                  "icon-choice" +
                  (n.icon === "preset:" + i.id ? " selected" : ""),
                "aria-pressed": n.icon === "preset:" + i.id,
                onclick: () => {
                  n.icon = "preset:" + i.id;
                  changed();
                  redraw();
                },
              },
              icon(i.id),
              i.name,
            ),
          ),
        ),
        iconUpload(ctx, (result) => {
          n.icon = result.path;
          changed();
          redraw();
        }),
        el(
          "details",
          {},
          el("summary", {}, t("Custom icon path")),
          field(
            "Icon",
            n.icon.startsWith("preset:") ? "" : n.icon,
            (v) => (n.icon = v),
            { placeholder: "C:\\Pictures\\icon.png" },
          ),
        ),
      );
      body.append(first);
      const action = card(
        field(
          "Notification button",
          n.action.kind,
          (v) => {
            n.action =
              v === "pomodoro"
                ? {
                    kind: v,
                    work: 25,
                    short_break: 5,
                    long_break: 15,
                    rounds: 4,
                  }
                : v === "app"
                  ? { kind: v, path: "" }
                  : { kind: "none" };
            changed();
            redraw();
          },
          {
            options: [
              ["none", "No button"],
              ["app", "Open application"],
              ["pomodoro", "Start Pomodoro"],
            ],
          },
        ),
      );
      if (n.action.kind === "app")
        action.append(
          field("Executable path", n.action.path, (v) => (n.action.path = v), {
            required: true,
          }),
          button("Choose application", () =>
            pickApplication(ctx, (path) => {
              n.action.path = path;
              changed();
              redraw();
            }),
          ),
          check("Notify even when this application is in the foreground",
            n.action.notify_in_foreground !== false, (on) => {
              if (on) delete n.action.notify_in_foreground;
              else n.action.notify_in_foreground = false;
              changed();
            }, {class:"notify-in-foreground"}),
        );
      if (n.action.kind === "pomodoro") action.append(pomodoroFields(n.action));
      body.append(action);
      const closing =
          n.timeout === null ? "default" : n.timeout === 0 ? "manual" : "delay",
        last = card(
          field(
            "Closing",
            closing,
            (v) => {
              n.timeout = v === "default" ? null : v === "manual" ? 0 : 15;
              changed();
              redraw();
            },
            {
              options: [
                ["default", "Default duration"],
                ["delay", "After a delay"],
                ["manual", "Manual closing only"],
              ],
            },
          ),
        );
      if (closing === "delay")
        last.append(number("Seconds", n, "timeout", 1, 3600));
      last.append(
        button("Preview", async () => {
          await ctx.command("notification.preview", { value: n }, false);
          const action = clone(n.action);
          let dialog;
          dialog = modal(
            n.title || source.title || "Notifications",
            el(
              "div",
              { class: "stack" },
              el("div", { class: "badge-icon" }, icon(n.icon.slice(7))),
              el("p", {}, n.text || source.message || ""),
              action.kind === "pomodoro" ? pomodoroFields(action) : null,
              action.kind !== "none"
                ? button(
                    action.kind === "app"
                      ? "Open application"
                      : "Start Pomodoro",
                    async () => {
                      await ctx.command(
                        "notification.action",
                        { action },
                        false,
                      );
                      dialog.close();
                      if (action.kind === "pomodoro") {
                        await ctx.load();
                        ctx.go("focus");
                      }
                    },
                    "primary",
                  )
                : null,
            ),
          );
        }),
      );
      body.append(last);
    },
    "notification.save",
  );
}

function pomodoroFields(values) {
  return el(
    "div",
    { class: "stack" },
    grid(
      number("Focus minutes", values, "work", 1, 240),
      number("Short break minutes", values, "short_break", 0, 60),
      number("Long break minutes", values, "long_break", 0, 120),
      number("Rounds before long break", values, "rounds", 0, 12),
    ),
    note(
      "0-minute breaks are skipped. Zero rounds means one focus session without a break or repetition.",
    ),
  );
}
export function focusEditor(ctx) {
  const data = {};
  for (const key of ["work", "short_break", "long_break", "rounds"])
    data[key] = ctx.state.focus[key];
  ctx.edit(
    "Timer settings",
    "focus",
    data,
    (body, value) => body.append(card(pomodoroFields(value))),
    "focus.save",
  );
}

function appearanceFields(value, defaults, includeEnabled = true) {
  const model = { ...defaults, ...value },
    box = el("div", { class: "stack" }),
    rows = [];
  for (const [key, label, min, max, scale] of [
    ["overlay_font_size", "Text size", 8, 72, 1],
    ["overlay_opacity", "Opacity (%)", 25, 100, 0.01],
    ["overlay_x", "Horizontal position (%)", 0, 100, 0.01],
    ["overlay_y", "Vertical position (%)", 0, 100, 0.01],
  ])
    rows.push(
      field(
        label,
        Math.round(model[key] / scale),
        (v) => (value[key] = v * scale),
        { type: "number", min, max, required: true },
      ),
    );
  rows.push(
    field(
      "Normal color",
      model.overlay_color_normal,
      (v) => (value.overlay_color_normal = v),
      { type: "color" },
    ),
    field(
      "Warning color",
      model.overlay_color_warning,
      (v) => (value.overlay_color_warning = v),
      { type: "color" },
    ),
  );
  box.append(
    grid(rows),
    field("Monitor", model.overlay_screen, (v) => (value.overlay_screen = v), {
      placeholder: t("Automatic"),
    }),
    ...(includeEnabled
      ? [
          check(
            "Show countdown",
            model.overlay_enabled,
            (v) => (value.overlay_enabled = v),
          ),
        ]
      : []),
    check(
      "Use RTSS",
      model.overlay_rtss_auto,
      (v) => (value.overlay_rtss_auto = v),
    ),
  );
  return box;
}
export function appearanceEditor(ctx, member) {
  const key = member.kind + ":" + member.value;
  ctx.edit(
    "Countdown appearance",
    "appearance:" + key,
    { key, value: clone(ctx.state.activity_appearances[key] || {}) },
    (body, d) =>
      body.append(
        card(
          appearanceFields(d.value, ctx.state.settings),
          button(
            "Use default appearance",
            async () => {
              await ctx.command("activity.appearance", { key, value: null });
              ctx.go("activities");
            },
            "quiet",
          ),
        ),
      ),
    "activity.appearance",
  );
}

let settingsSection = "general";
export function settingsEditor(ctx, requested = settingsSection) {
  settingsSection = requested;
  ctx.edit(
    "Settings",
    "settings",
    { ...ctx.state.settings, tracking: ctx.state.focus.tracking },
    (body, s, redraw, changed, editorCommand) => {
      const pages = {};
      const navigation = el("div", { class: "segments settings-tabs" });
      function select(key) {
        settingsSection = key;
        for (const [id, node] of Object.entries(pages))
          node.hidden = id !== key;
        for (const b of navigation.children)
          b.classList.toggle("selected", b.dataset.section === key);
      }
      for (const [key, title] of [
        ["general", "General"],
        ["reminders", "Reminders"],
        ["games", "Game folders"],
        ["other", "Updates"],
      ]) {
        const b = button(title, () => select(key));
        b.dataset.section = key;
        navigation.append(b);
        pages[key] = el("div", {
          class: "settings-section",
          hidden: key !== settingsSection,
        });
      }
      body.append(navigation, ...Object.values(pages));
      pages.general.append(
        card(
          el("h2", {}, t("Day starts at")),
          helpNote(
            "One daily boundary for statistics, all budgets and daily reminders.",
          ),
          field(
            "",
            timeText(s.budget_reset_minute),
            (v) => (s.budget_reset_minute = minutes(v)),
            { type: "time", required: true, "aria-label": t("Day starts at") },
          ),
          note("Earlier statistics and already used time are kept."),
          check("Measure application and website time", s.tracking,
            (v) => (s.tracking = v)),
          check("Pause time tracking when idle", s.pause_when_idle,
            (v) => {s.pause_when_idle=v;changed();redraw();}),
          field("Pause after (minutes)",s.idle_timeout_seconds/60,
            (v) => (s.idle_timeout_seconds=Number(v)*60),
            {type:"number",min:1,max:1440,step:1,required:true,disabled:!s.pause_when_idle}),
          check("Count media playback as activity",s.media_prevents_idle,
            (v) => (s.media_prevents_idle=v),{disabled:!s.pause_when_idle}),
          helpNote("Applies to games, applications, websites and enabled background playback on this computer. Audible media can count as activity; after playback stops, the idle timeout starts. Muted or paused playback does not count. Background playback measurement is configured separately for each activity. Browser mode detects playback in that browser. Focus timers and scheduled restrictions keep running."),
        ),
      );
      const sound = card(
        el("h2", {}, t("Notification sound")),
        field(
          "",
          s.notification_sound,
          (v) => {
            s.notification_sound = v;
            changed();
            redraw();
          },
          {
            "aria-label": t("Notification sound"),
            options: [
              ["default", "Default sound"],
              ["information", "Information sound"],
              ["error", "Attention sound"],
              ["silent", "Silent"],
              ["custom", "Custom WAV file"],
            ],
          },
        ),
      );
      if (s.notification_sound === "custom")
        sound.append(
          field(
            "Sound file path",
            s.notification_sound_path,
            (v) => (s.notification_sound_path = v),
            { required: true },
          ),
        );
      const protectedToggle = check("Also show in anti-cheat games",
        ctx.state.protected_display.enabled, () => {
          const enabled = ctx.state.protected_display.enabled;
          protectedToggle.querySelector("input").checked = enabled;
          protectedDisplay({ ...ctx, command: editorCommand }, () => {
            ctx.state.protected_display.enabled = !enabled;
            redraw();
          });
        });
      pages.reminders.append(
        sound,
        card(
          check("Show over fullscreen games", s.overlay_rtss_auto,
            (v) => (s.overlay_rtss_auto = v)),
          protectedToggle,
          note("Applies to countdowns and notifications."),
          el("div", { class: "separator" }),
          check("Detailed RTSS countdown", s.overlay_rtss_details,
            (v) => (s.overlay_rtss_details = v)),
          note("Show the event name and daily budget remaining. Turn off to show only the countdown."),
        ),
        card(
          el("h2", {}, t("Reminder messages")),
          button("Notifications", () => ctx.go("notifications")),
          check(
            "Use countdown for early warning",
            s.overlay_replace_warning,
            (v) => (s.overlay_replace_warning = v),
          ),
          check(
            "Daily limit popup",
            s.limit_popup_enabled,
            (v) => (s.limit_popup_enabled = v),
          ),
        ),
        el(
          "details",
          { class: "card" },
          el("summary", {}, t("Countdown appearance")),
          appearanceFields(s, ctx.state.settings),
        ),
      );
      pages.games.append(
        card(
          el("h2", {}, t("Games folder")),
          field("", s.games_root, (v) => (s.games_root = v), {
            "aria-label": t("Games folder"),
          }),
          check(
            "Maintain game shortcuts",
            s.hub_enabled,
            (v) => (s.hub_enabled = v),
          ),
          el(
            "details",
            {},
            el("summary", {}, t("Advanced")),
            note("One folder per line"),
            ...["steam_roots", "epic_manifest_dirs", "ubisoft_roots"].map(
              (key) =>
                field(
                  {
                    steam_roots: "Steam",
                    epic_manifest_dirs: "Epic Games",
                    ubisoft_roots: "Ubisoft",
                  }[key],
                  s[key].join("\n"),
                  (v) =>
                    (s[key] = v
                      .split("\n")
                      .map((v) => v.trim())
                      .filter(Boolean)),
                  { type: "textarea" },
                ),
            ),
          ),
          button(
            "Executable exclusions and assignments",
            () => rulesPanel(ctx),
            "quiet",
          ),
        ),
      );
      pages.other.append(
        card(
          check(
            "Check for updates automatically",
            s.check_updates,
            (v) => (s.check_updates = v),
          ),
          updatesPanel(ctx),
        ),
        card(
          el("h2", {}, t("Browser connection")),
          note("Connected to the local application"),
          note(
            "The desktop application runs tracking and restrictions; keep it running in the background.",
          ),
          button(
            "Disconnect",
            async () => {
              if (await confirmAction("Disconnect", "")) {
                await chrome.storage.local.remove("pairing");
                location.reload();
              }
            },
            "quiet danger",
          ),
        ),
      );
      select(settingsSection);
    },
    "settings.save",
  );
}

function searchText(value) {
  return value.trim().normalize('NFKD').replace(/\p{M}/gu,'').toLowerCase();
}

export async function pickApplication(ctx, choose) {
  const box = el("div", { class: "stack" }),
    list = el("div", { class: "scroll-list list" });
  let query = "",
    manual = "";
  const dialog = modal("Choose application", box);
  box.append(
    el("input", {
      class: "search",
      type: "search",
      placeholder: t("Search…"),
      "aria-label": t("Search…"),
      oninput: (e) => {
        query = searchText(e.target.value);
        fill();
      },
    }),
    list,
    el(
      "details",
      {},
      el("summary", {}, t("Executable path")),
      field("Executable path", "", (v) => (manual = v), {
        placeholder: "C:\\Program Files\\App\\app.exe",
      }),
      button("Choose", () => {
        dialog.close();
        choose(manual);
      }),
    ),
  );
  let apps = [];
  try {
    apps = (await api("applications")).result;
    fill();
  } catch (e) {
    list.textContent = e.message;
  }
  function fill() {
    list.replaceChildren(
      ...apps
        .filter((a) => searchText(a.name + " " + a.path).includes(query))
        .map((a) =>
          el(
            "button",
            {
              type: "button",
              class: "item",
              title: a.path,
              onclick: () => {
                dialog.close();
                choose(a.path);
              },
            },
            activityImage({ kind: "app", value: a.path }, a.name),
            el(
              "div",
              { class: "grow" },
              el("strong", {}, a.name),
              el("div", { class: "hint wrap" }, a.path),
            ),
          ),
        ),
    );
    if (!list.childElementCount) list.append(note("No matches."));
  }
}

export function pickMember(ctx, choose, included = [], {away=false} = {}) {
  const allGames = includesAllGames(included);
  let kind = "site";
  const searches = new Map();
  const panel = el("div", {class: "stack member-picker"});
  const dialog = modal(away ? "Away from the PC" : "Add member", panel);
  if (away) panel.append(note("When any selected app or website is in front, the timer resets and waits until you switch away."));
  const list = el("div", {class: "scroll-list list"});
  const controls = el("div", {class: "stack"});
  const selector = field("Members", kind, value => {
    kind = value;
    render();
  }, {options: [["site","Websites"],["app","Applications"],["game","Games"],["category","Groups"]]
    .filter(([value]) => (!allGames || value !== "game") && (!away || value !== "category"))});
  panel.append(selector, controls, list);
  let applications, loadingApplications, refreshResults;
  function select(member) {
    dialog.close();
    choose(clone(member));
  }
  function siteKey(value) {
    const host = globalThis.SiteIdentity.key(value.trim().replace(/^\*\./,""));
    if (globalThis.SiteIdentity.local(host)) return host;
    return host && host.length <= 253 && host.split(".").every(label => /^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/.test(label)) ? host.replace(/^www\./,'') : "";
  }
  function render() {
    const search = searches.get(kind) || "";
    controls.replaceChildren();
    let add;
    const update = value => {searches.set(kind,value); filter();};
    if (kind === "site") {
      const input = field("Domain or website URL",search,update,{type:"search",placeholder:t("Search or paste a website address…")});
      add = button("Add",() => select({kind:"site",value:siteKey(searches.get(kind) || "")}),"primary");
      input.querySelector("input").addEventListener("keydown",event => {
        if(event.key==="Enter" && !event.isComposing && !add.disabled){event.preventDefault();add.click();}
      });
      controls.append(el("div",{class:"member-entry"},input,add));
    } else {
      controls.append(el("input",{type:"search",class:"search","aria-label":t("Search…"),placeholder:t("Search…"),value:search,oninput:e=>update(e.target.value)}));
      if (kind==="app") {
        controls.append(button("Choose application",()=>{
          dialog.close();
          pickApplication(ctx,path=>choose({kind:"app",value:path}));
        },"quiet"));
        if(!applications && !loadingApplications) {
          loadingApplications=api("applications",away ? {} : {budget_members:true}).then(reply=>{
            applications=reply.result;
            if(dialog.open && panel.isConnected && kind==="app") refreshResults();
          }).catch(()=>{}).finally(()=>{loadingApplications=null;});
        }
      }
    }
    function filter() {
      const query=searches.get(kind) || "";
      const host=kind==="site"?siteKey(query):"";
      if(add)add.disabled=!host;
      const needle=searchText(host || query);
      let entries;
      if(kind==="category")entries=[["games","All games"],["apps","All applications"],["sites","All websites"]].filter(([value])=>!allGames || value!=="games").map(([value,name])=>({name:t(name),member:{kind,value}}));
      else if(kind==="game")entries=ctx.state.games.map(g=>({
        name:g.installed===false || g.installed===0 ? g.name+" · "+t("Removed game") : g.name,
        detail:[g.name,g.source,g.root].filter(Boolean).join(" · "),member:{kind,value:g.id}
      }));
      else {
        entries=ctx.state.activities.filter(a=>a.member.kind===kind);
        if(kind==="app" && applications)entries=entries.concat(applications.map(a=>({name:a.name,member:a.member || {kind:"app",value:a.path}})));
        if(kind==="site")entries=entries.concat((ctx.state.focus?.block_sites || []).map(value=>({name:value,member:{kind,value}})));
      }
      const found=new Map();
      for(const entry of entries) {
        if(away && entry.member.kind==="android")continue;
        if(!searchText(entry.name+" "+(entry.detail || "")+" "+entry.member.value).includes(needle))continue;
        const key=entry.member.kind+":"+entry.member.value.toLowerCase();
        if(!found.has(key))found.set(key,entry);
      }
      if(host && !found.has("site:"+host))found.set("site:"+host,{name:host,member:{kind:"site",value:host}});
      const matches=[...found.values()].sort((a,b)=>Number(b.member.value===host)-Number(a.member.value===host) || a.name.localeCompare(b.name));
      list.replaceChildren(...matches.map(({name,member,detail})=>{
        const option=button("",()=>select(member),"quiet activity-choice");
        option.title=detail || member.value;
        option.append(activityImage(member,name),el("span",{},name));
        return option;
      }));
      if(!matches.length)list.append(note("No matches."));
    }
    refreshResults=filter;
    filter();
  }
  render();
}
