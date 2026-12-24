"""Generate modern SaaS-style technical infographic HTML from a spec module.

Usage:
    python gen.py <specs.py> <out_dir> [--width 1600]

A spec module exposes FIGS = [dict, ...]. Each dict:
    fig      unique id, e.g. "12-1" (used as file name)
    layout   "step" | "panels" | "layers" | "flow" | "arch"
    kicker   small mono label above the title, e.g. "LCEL / ROADMAP"
    title    page title (one line)
    lead     right-aligned sub-line, may contain <br>
    rows     step:   [[no, name, en, text, icon?], ...]
    panels   panels: [{name, en, desc, icon?, theme?, items:[[no,name,text], ...] | [[name,text], ...]}]
             item with 2 fields renders without the number column
    layers   layers: [{name, en, note, icon?, theme?, tags:[...]}]
    flow     flow:   [[name, text, icon?], ...]  + flow_cols
    compare  [{left, right}]  A/B side-by-side cards, each {title, tag?, icon?, theme?, items:[html,...]}
    matrix   2x2 quadrant: axes?: {x, y}, quads: [{name, en?, desc, key?, icon?, theme?}] (tl,tr,bl,br)
    timeline milestones: [{when, name, text, icon?, theme?}]
    funnel   funnel: [{name, text?, value?, unit?, icon?, theme?}]
    hub      hub: {name, icon?, text?, theme?}, spokes: [{name, text, icon?, theme?}] (up to 4)
    stats    stats: [{value, unit?, label, text?, theme?}]
    arch     free-form architecture grid:
             cols   12 by default (grid columns, 1-based, end exclusive like CSS grid)
             blocks [{id, name, icon?, theme?, cols:[start,end], row, rowspan?,
                      text?, bullets?:[...], big?, pill?}]
             arrows [{from, to, label?, theme?, dashed?, both?}]   # auto-routed SVG arrows
    note     optional (label, text) bar at the bottom (no footer / book name)

Theme colours cycle automatically over blue / green / purple / slate when a
module does not specify "theme".
"""
import sys, os, json, importlib.util

THEMES = ["blue", "green", "purple", "slate"]

ICONS = {
    "user": '<circle cx="12" cy="8" r="3.6"/><path d="M4.5 20c.8-4 3.9-6 7.5-6s6.7 2 7.5 6"/>',
    "robot": '<rect x="4" y="8" width="16" height="11" rx="3"/><path d="M12 4v4"/><circle cx="9" cy="13.5" r="1.1" fill="currentColor"/><circle cx="15" cy="13.5" r="1.1" fill="currentColor"/><path d="M9.5 16.5h5"/>',
    "database": '<ellipse cx="12" cy="6" rx="7" ry="2.8"/><path d="M5 6v6c0 1.5 3.1 2.8 7 2.8s7-1.3 7-2.8V6"/><path d="M5 12v6c0 1.5 3.1 2.8 7 2.8s7-1.3 7-2.8v-6"/>',
    "cloud": '<path d="M7 18h10a4 4 0 0 0 .6-8A6 6 0 0 0 6.3 11 3.6 3.6 0 0 0 7 18z"/>',
    "gear": '<circle cx="12" cy="12" r="3.2"/><path d="M12 3.5v2.4M12 18.1v2.4M3.5 12h2.4M18.1 12h2.4M6 6l1.7 1.7M16.3 16.3 18 18M18 6l-1.7 1.7M7.7 16.3 6 18"/>',
    "shield": '<path d="M12 3.5 19 6v5.5c0 4.3-2.8 7.4-7 9-4.2-1.6-7-4.7-7-9V6z"/><path d="m9 11.8 2.2 2.2 4-4.3"/>',
    "doc": '<path d="M7 3.5h7l4 4V20H7z"/><path d="M14 3.5V8h4"/><path d="M9.5 12.5h5M9.5 16h5"/>',
    "chat": '<path d="M4.5 6.5h15v9.5h-8l-4.5 3.5v-3.5H4.5z"/>',
    "bolt": '<path d="M13 3 5.5 13.5H11L10 21l7.5-10.5H12z"/>',
    "check": '<circle cx="12" cy="12" r="8.5"/><path d="m8.2 12.3 2.6 2.6 5-5.4"/>',
    "search": '<circle cx="10.5" cy="10.5" r="5.5"/><path d="m15 15 4.5 4.5"/>',
    "link": '<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1"/><path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/>',
    "book": '<path d="M4.5 5.5c2.5-1 5-1 7.5.5 2.5-1.5 5-1.5 7.5-.5V19c-2.5-1-5-1-7.5.5-2.5-1.5-5-1.5-7.5-.5z"/><path d="M12 6v13.5"/>',
    "cube": '<path d="m12 3 8 4.5v9L12 21l-8-4.5v-9z"/><path d="m4 7.5 8 4.5 8-4.5M12 12v9"/>',
    "task": '<rect x="5" y="4" width="14" height="16" rx="2.5"/><path d="M9 9h6M9 13h6M9 17h4"/>',
    "flag": '<path d="M6 21V4h12l-2.5 4.5L18 13H6"/>',
    "layers": '<path d="m12 3.5 8 4.3-8 4.3-8-4.3z"/><path d="m4 12 8 4.3 8-4.3"/><path d="m4 16 8 4.3 8-4.3"/>',
    "bulb": '<path d="M9 18h6M10 21h4"/><path d="M12 3.5a6 6 0 0 0-3.5 10.9c.6.5.8 1 .8 1.6h5.4c0-.6.2-1.1.8-1.6A6 6 0 0 0 12 3.5z"/>',
}


def icon(name):
    path = ICONS.get(name or "", "")
    if not path:
        return ""
    return (f'<svg class="ic" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">{path}</svg>')


CSS = r"""
:root{
  --ink:#22324A; --ink2:#5A6B82; --dim:#93A3B8; --line:#DDE8F4;
  --blue:#3182F6; --blue2:#5E9BFF; --blue-bg:#EAF3FF; --blue-bd:#C4D9FD;
  --green:#16A879; --green2:#3FC79A; --green-bg:#E2F6EF; --green-bd:#B0E2CD;
  --purple:#7557E6; --purple2:#967DF3; --purple-bg:#F2EDFF; --purple-bd:#D7CAFB;
  --slate:#42779F; --slate2:#6A9DC3; --slate-bg:#EAF4FC; --slate-bd:#C3DAEF;
}
*{box-sizing:border-box;margin:0;padding:0}
html{width:__W__px;background:#FFFFFF}
body{width:__W__px;background:#FFFFFF;margin:0;padding:0}
.sheet{position:relative;overflow:hidden;color:var(--ink);
  font-family:"LXGW WenKai","霞鹜文楷","Noto Sans SC","PingFang SC","Microsoft YaHei",sans-serif;
  -webkit-font-smoothing:antialiased;text-rendering:geometricPrecision;
  padding:46px 52px 36px;
  background:
    radial-gradient(820px 420px at 102% -6%, rgba(49,130,246,.15), transparent 70%),
    radial-gradient(560px 320px at 84% -2%, rgba(22,168,121,.09), transparent 72%),
    radial-gradient(640px 360px at -6% 104%, rgba(117,87,230,.07), transparent 72%),
    linear-gradient(180deg,#FFFFFF 0%,#FAFCFF 46%,#EFF5FD 100%)}
.orb{position:absolute;border-radius:50%;filter:blur(56px);opacity:.6;pointer-events:none;z-index:0}
.orb.o1{width:420px;height:260px;right:-80px;top:-110px;background:#CFE2FF}
.orb.o2{width:320px;height:220px;right:120px;top:-90px;background:#CDF2E2}
.orb.o3{width:480px;height:240px;left:-160px;bottom:-130px;background:#E2EEFB}
.sheet>*:not(.orb){position:relative;z-index:1}
.t-blue{--c:var(--blue);--c2:var(--blue2);--bg:var(--blue-bg);--bd:var(--blue-bd)}
.t-green{--c:var(--green);--c2:var(--green2);--bg:var(--green-bg);--bd:var(--green-bd)}
.t-purple{--c:var(--purple);--c2:var(--purple2);--bg:var(--purple-bg);--bd:var(--purple-bd)}
.t-slate{--c:var(--slate);--c2:var(--slate2);--bg:var(--slate-bg);--bd:var(--slate-bd)}

.ic{width:1.15em;height:1.15em;flex:0 0 auto;vertical-align:-.18em}

/* header */
.head{display:flex;align-items:flex-end;justify-content:space-between;gap:36px}
.eyebrow{display:inline-flex;align-items:center;gap:9px;font-family:"JetBrains Mono",monospace;
  font-size:12.5px;letter-spacing:3.6px;color:var(--blue);background:linear-gradient(90deg,#EAF3FF,#F6FAFF);
  border:1px solid var(--blue-bd);border-radius:999px;padding:5px 16px}
.eyebrow::before{content:"";width:7px;height:7px;border-radius:50%;background:var(--blue);
  box-shadow:0 0 0 3px rgba(49,130,246,.18)}
.head h1{font-size:50px;font-weight:700;line-height:1.22;margin-top:16px;letter-spacing:.6px;color:#1E2C40}
.head .lead{font-size:16.5px;color:var(--ink2);text-align:right;line-height:1.85;max-width:560px;flex:0 0 auto}
.head .lead b{color:var(--ink);font-weight:700}
.rule{height:3px;margin-top:22px;border-radius:3px;
  background:linear-gradient(90deg,var(--blue) 0%,#6FA8FB 18%,#C9DEFC 38%,var(--line) 60%,transparent 92%)}
b{font-weight:700;color:var(--ink)}
code{font-family:"JetBrains Mono",monospace;font-size:.84em;color:#255FA8;
  background:var(--blue-bg);border:1px solid var(--blue-bd);border-radius:6px;padding:1px 6px}

/* step */
.steps{margin-top:26px;display:flex;flex-direction:column;gap:16px}
.row{display:grid;grid-template-columns:60px 300px 1fr;gap:26px;align-items:center;
  padding:22px 28px 22px 22px;background:#fff;border:1px solid var(--bd);border-radius:18px;
  background-image:linear-gradient(100deg,var(--bg) 0%,rgba(255,255,255,0) 40%);
  box-shadow:0 1px 2px rgba(38,53,75,.04),0 14px 30px -14px color-mix(in srgb,var(--c) 30%,transparent)}
.no{width:50px;height:50px;border-radius:15px;background:linear-gradient(135deg,var(--c2),var(--c));color:#fff;
  font-family:"JetBrains Mono",monospace;font-size:15.5px;font-weight:700;letter-spacing:.5px;
  display:flex;align-items:center;justify-content:center;
  box-shadow:0 8px 16px -6px color-mix(in srgb,var(--c) 55%,transparent),inset 0 1px 0 rgba(255,255,255,.35)}
.ttl{display:flex;flex-direction:column;gap:5px}
.ttl b{display:flex;align-items:center;gap:9px;font-size:27px;line-height:1.3;letter-spacing:.5px;color:#1E2C40}
.ttl b .ic{color:var(--c)}
.ttl span{display:block;font-family:"JetBrains Mono",monospace;font-size:11px;letter-spacing:2.6px;
  color:var(--c);opacity:.8}
.desc{font-size:19px;line-height:1.75;color:var(--ink2)}

/* panels */
.grid{display:grid;gap:22px;margin-top:28px;align-items:start}
.g2{grid-template-columns:1fr 1fr}
.g3{grid-template-columns:1fr 1fr 1fr}
.g4{grid-template-columns:repeat(4,1fr)}
.panel{border:1px solid var(--bd);border-radius:20px;overflow:hidden;background:#fff;
  box-shadow:0 1px 2px rgba(38,53,75,.04),0 16px 34px -14px color-mix(in srgb,var(--c) 28%,transparent)}
.ph{display:flex;gap:14px;align-items:flex-start;padding:20px 24px 18px;
  background:linear-gradient(180deg,var(--bg) 0%,#FFFFFF 96%);border-bottom:1px solid var(--bd)}
.ph .pico{width:42px;height:42px;border-radius:13px;background:linear-gradient(160deg,#FFFFFF,var(--bg));
  border:1px solid var(--bd);color:var(--c);display:flex;align-items:center;justify-content:center;flex:0 0 auto;
  font-size:18px;box-shadow:0 6px 12px -6px color-mix(in srgb,var(--c) 40%,transparent)}
.ph .pico .ic{width:22px;height:22px}
.ph .pt{min-width:0}
.ph b{font-size:26px;letter-spacing:.5px;color:#1E2C40;line-height:1.25}
.ph em{font-style:normal;font-family:"JetBrains Mono",monospace;font-size:11px;letter-spacing:2.2px;
  color:var(--c);margin-left:10px;white-space:nowrap}
.ph p{font-size:15.5px;color:var(--ink2);line-height:1.55;margin-top:7px}
.its{padding:8px 24px 10px}
.it{display:grid;grid-template-columns:46px 196px 1fr;gap:8px;align-items:baseline;
  padding:13px 0;border-bottom:1px dashed var(--line)}
.it:last-child{border-bottom:none}
.it .n{font-family:"JetBrains Mono",monospace;font-size:12px;color:var(--c);letter-spacing:.6px;
  background:var(--bg);border:1px solid var(--bd);border-radius:999px;padding:2px 0;text-align:center}
.it b{font-size:20px;letter-spacing:.3px;line-height:1.35;color:#1E2C40}
.it span{font-size:15.5px;color:var(--ink2);line-height:1.55}
.it.narrow{grid-template-columns:36px 1fr;row-gap:3px}
.it.narrow .n{width:34px;padding:1px 0;font-size:11px}
.it.narrow b{font-size:19px}
.it.narrow span{grid-column:2;font-size:15px;line-height:1.5}
.it.bob{grid-template-columns:1fr;row-gap:3px}
.it.bob b{font-size:19.5px}
.it.bob span{font-size:15px;line-height:1.55}
.it.bob b::before{content:"";display:inline-block;width:8px;height:8px;border-radius:50%;
  background:linear-gradient(135deg,var(--c2),var(--c));margin-right:10px;vertical-align:2px}

/* layers */
.stack{margin-top:26px;display:flex;flex-direction:column;gap:16px}
.band{display:grid;grid-template-columns:270px 1fr;gap:26px;align-items:center;
  padding:22px 28px;border:1px solid var(--bd);border-radius:18px;
  background:linear-gradient(100deg,var(--bg) 0%,#FFFFFF 48%);
  box-shadow:0 1px 2px rgba(38,53,75,.04),0 14px 30px -14px color-mix(in srgb,var(--c) 28%,transparent)}
.band .bn{display:flex;gap:13px;align-items:flex-start}
.band .bn .bico{width:40px;height:40px;border-radius:13px;background:linear-gradient(160deg,#FFFFFF,var(--bg));
  border:1px solid var(--bd);color:var(--c);display:flex;align-items:center;justify-content:center;flex:0 0 auto;
  box-shadow:0 6px 12px -6px color-mix(in srgb,var(--c) 38%,transparent)}
.band .bn b{display:block;font-size:24px;letter-spacing:.4px;line-height:1.3;color:#1E2C40}
.band .bn span{display:block;font-family:"JetBrains Mono",monospace;font-size:10.5px;letter-spacing:2px;
  color:var(--c);opacity:.85;margin-top:6px}
.band .bt{font-size:17px;line-height:1.7;color:var(--ink2)}
.band .bt b{color:var(--c)}
.chips{display:flex;flex-wrap:wrap;gap:9px;margin-top:10px}
.chip{font-family:"JetBrains Mono",monospace;font-size:13px;color:var(--c);
  background:#fff;border:1px solid var(--bd);border-radius:999px;padding:4px 14px;
  box-shadow:0 2px 6px -2px color-mix(in srgb,var(--c) 22%,transparent)}

/* flow */
.flow{margin-top:28px;display:grid;gap:20px 0}
.frow{display:flex;align-items:stretch;justify-content:center;gap:0}
.node{flex:1;border:1px solid var(--bd);border-radius:18px;min-width:0;padding:20px 22px;
  background:linear-gradient(180deg,var(--bg) 0%,#FFFFFF 72%);
  box-shadow:0 1px 2px rgba(38,53,75,.04),0 14px 30px -14px color-mix(in srgb,var(--c) 28%,transparent)}
.node .nt{display:flex;align-items:center;gap:9px}
.node .nt .ic{color:var(--c);font-size:20px}
.node b{display:block;font-size:20.5px;line-height:1.35;letter-spacing:.3px;color:#1E2C40}
.node span{display:block;font-size:15px;color:var(--ink2);line-height:1.6;margin-top:7px}
.arrow{flex:0 0 50px;display:flex;align-items:center;justify-content:center;color:var(--c)}
.arrow svg{width:36px;height:20px}

/* arch */
.arch{position:relative;margin-top:28px;display:grid;gap:58px 74px;
  grid-template-columns:repeat(var(--cols,12),1fr)}
.arch .wires{position:absolute;inset:0;width:100%;height:100%;overflow:visible;z-index:3;pointer-events:none}
.blk{position:relative;z-index:1;border:1px solid var(--bd);border-radius:20px;padding:20px 24px;
  background:linear-gradient(180deg,var(--bg) 0%,#FFFFFF 52%);
  box-shadow:0 1px 2px rgba(38,53,75,.04),0 16px 34px -16px color-mix(in srgb,var(--c) 30%,transparent)}
.blk.compact{padding:16px 20px}
.blk .bh{display:flex;align-items:center;gap:11px}
.blk .bh .bico{width:38px;height:38px;border-radius:12px;background:linear-gradient(160deg,#FFFFFF,var(--bg));
  border:1px solid var(--bd);color:var(--c);display:flex;align-items:center;justify-content:center;flex:0 0 auto;
  box-shadow:0 6px 12px -6px color-mix(in srgb,var(--c) 38%,transparent)}
.blk .bh b{font-size:23px;line-height:1.3;letter-spacing:.4px;color:#1E2C40}
.blk.compact .bh b{font-size:20.5px}
.blk .big{font-size:30px;font-weight:700;color:#1E2C40;letter-spacing:.6px;line-height:1.3;
  margin-top:13px;padding-bottom:10px;border-bottom:1px solid var(--bd)}
.blk .bt{font-size:16px;line-height:1.7;color:var(--ink2);margin-top:10px}
.blk .bt b{color:var(--ink);font-weight:700}
.blk .bl{list-style:none;margin-top:11px;display:flex;flex-direction:column;gap:9px}
.blk .bl li{position:relative;padding-left:19px;font-size:15.5px;line-height:1.62;color:var(--ink2)}
.blk .bl li::before{content:"";position:absolute;left:2px;top:.6em;width:7px;height:7px;
  border-radius:50%;background:linear-gradient(135deg,var(--c2),var(--c))}
.blk .bl li b{color:var(--ink)}
.blk .bp{display:inline-flex;align-items:center;gap:8px;margin-top:13px;padding:8px 15px;border-radius:12px;
  background:var(--bg);border:1px solid var(--bd);color:var(--c);font-size:14.5px;font-weight:700}
.blk .bp .ic{width:18px;height:18px}

/* compare */
.cmp{margin-top:28px;display:grid;grid-template-columns:1fr 76px 1fr;align-items:stretch}
.cmp-card{border:1px solid var(--bd);border-radius:20px;overflow:hidden;background:#fff;
  box-shadow:0 1px 2px rgba(38,53,75,.04),0 16px 34px -14px color-mix(in srgb,var(--c) 28%,transparent)}
.cmp-hd{display:flex;align-items:center;gap:12px;padding:19px 24px;border-bottom:1px solid var(--bd);
  background:linear-gradient(180deg,var(--bg),#fff 96%)}
.cmp-hd .cico{width:40px;height:40px;border-radius:12px;background:linear-gradient(160deg,#fff,var(--bg));
  border:1px solid var(--bd);color:var(--c);display:flex;align-items:center;justify-content:center;flex:0 0 auto}
.cmp-hd b{font-size:26px;color:#1E2C40;line-height:1.25;letter-spacing:.4px}
.cmp-hd .tag{margin-left:auto;font-family:"JetBrains Mono",monospace;font-size:12px;letter-spacing:1.4px;
  color:var(--c);background:var(--bg);border:1px solid var(--bd);border-radius:999px;padding:3px 12px}
.cmp-list{list-style:none;padding:10px 24px 14px}
.cmp-list li{position:relative;padding:12px 0 12px 24px;border-bottom:1px dashed var(--line);
  font-size:16.5px;line-height:1.65;color:var(--ink2)}
.cmp-list li:last-child{border-bottom:none}
.cmp-list li::before{content:"";position:absolute;left:2px;top:1.2em;width:9px;height:9px;border-radius:50%;
  background:linear-gradient(135deg,var(--c2),var(--c))}
.cmp-list li b{color:#1E2C40;font-weight:700;margin-right:6px}
.cmp-mid{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:12px}
.cmp-mid .bar{width:2px;flex:0 0 30px;background:linear-gradient(180deg,transparent,var(--line))}
.cmp-mid .vs{width:54px;height:54px;border-radius:50%;background:#fff;border:1px solid var(--line);
  display:flex;align-items:center;justify-content:center;font-family:"JetBrains Mono",monospace;
  font-size:14px;font-weight:700;color:var(--ink2);
  box-shadow:0 10px 20px -10px rgba(38,53,75,.28),inset 0 0 0 4px #F5F9FE}

/* matrix */
.mtx-wrap{position:relative;margin-top:28px;padding-left:62px;padding-bottom:46px}
.mtx{display:grid;grid-template-columns:1fr 1fr;gap:20px}
.qcard{border:1px solid var(--bd);border-radius:20px;padding:20px 24px;
  background:linear-gradient(180deg,var(--bg),#fff 62%);
  box-shadow:0 1px 2px rgba(38,53,75,.04),0 16px 34px -14px color-mix(in srgb,var(--c) 28%,transparent)}
.qh{display:flex;align-items:center;gap:10px}
.qh .qico{width:36px;height:36px;border-radius:11px;background:#fff;border:1px solid var(--bd);
  color:var(--c);display:flex;align-items:center;justify-content:center;flex:0 0 auto}
.qh b{font-size:23px;color:#1E2C40;letter-spacing:.4px}
.qh em{font-style:normal;font-family:"JetBrains Mono",monospace;font-size:10.5px;letter-spacing:2px;
  color:var(--c);margin-left:4px}
.qcard p{font-size:16px;line-height:1.7;color:var(--ink2);margin-top:9px}
.qkey{display:inline-flex;margin-top:11px;font-size:13.5px;color:var(--c);background:#fff;
  border:1px solid var(--bd);border-radius:999px;padding:3px 13px}
.ax{position:absolute;font-family:"JetBrains Mono",monospace;font-size:12.5px;letter-spacing:2.4px;color:var(--dim)}
.ax-y{left:4px;top:50%;transform:translateY(-50%) rotate(180deg);writing-mode:vertical-rl}
.ax-x{left:calc(50% + 31px);bottom:8px;transform:translateX(-50%)}

/* timeline */
.tl{margin-top:30px;display:grid;position:relative;padding-top:6px}
.tl-line{position:absolute;top:54px;left:6%;right:6%;height:3px;border-radius:3px;
  background:linear-gradient(90deg,#3182F6,#5E9BFF 22%,#16A879 50%,#7557E6 76%,#6A9DC3)}
.tl-item{display:flex;flex-direction:column;align-items:center;text-align:center;position:relative;z-index:1}
.tl-when{font-family:"JetBrains Mono",monospace;font-size:14px;font-weight:700;letter-spacing:1.2px;
  color:var(--c);height:26px;line-height:26px}
.tl-dot{width:18px;height:18px;border-radius:50%;margin-top:11px;
  background:linear-gradient(135deg,var(--c2),var(--c));border:4px solid #fff;
  box-shadow:0 0 0 1.5px var(--bd),0 7px 14px -4px color-mix(in srgb,var(--c) 50%,transparent)}
.tl-card{margin-top:24px;width:100%;border:1px solid var(--bd);border-radius:18px;padding:18px 20px;
  background:linear-gradient(180deg,var(--bg),#fff 60%);
  box-shadow:0 1px 2px rgba(38,53,75,.04),0 14px 30px -14px color-mix(in srgb,var(--c) 28%,transparent)}
.tl-card b{display:flex;align-items:center;justify-content:center;gap:8px;font-size:21px;color:#1E2C40;
  letter-spacing:.3px;line-height:1.35}
.tl-card b .ic{color:var(--c)}
.tl-card p{font-size:15px;line-height:1.65;color:var(--ink2);margin-top:8px}

/* funnel */
.fn{margin-top:28px;display:flex;flex-direction:column;align-items:center;gap:12px}
.fn-row{display:flex;align-items:center;justify-content:space-between;gap:22px;padding:17px 26px;
  border:1px solid var(--bd);border-radius:16px;
  background:linear-gradient(90deg,var(--bg),#fff 78%);
  box-shadow:0 1px 2px rgba(38,53,75,.04),0 12px 26px -14px color-mix(in srgb,var(--c) 30%,transparent)}
.fn-l{display:flex;align-items:center;gap:11px;min-width:0}
.fn-l .ic{color:var(--c);font-size:20px}
.fn-l b{font-size:21px;color:#1E2C40;white-space:nowrap}
.fn-l span{font-size:15px;line-height:1.55;color:var(--ink2);margin-left:4px}
.fn-v{flex:0 0 auto;display:flex;align-items:baseline;gap:7px;justify-content:flex-end}
.fn-v b{font-family:"JetBrains Mono",monospace;font-size:23px;color:var(--c)}
.fn-v i{font-style:normal;font-size:13.5px;color:var(--dim)}

/* hub */
.hub-wrap{margin-top:30px;display:grid;grid-template-columns:1fr 344px 1fr;gap:18px 28px;align-items:center}
.hub-col{display:flex;flex-direction:column;gap:16px}
.hub-core{border:1.2px solid var(--bd);border-radius:22px;padding:26px 24px;text-align:center;
  background:linear-gradient(165deg,var(--bg),#fff 68%);
  box-shadow:0 1px 2px rgba(38,53,75,.04),0 22px 42px -18px color-mix(in srgb,var(--c) 38%,transparent)}
.hub-core .cico{width:58px;height:58px;margin:0 auto 13px;border-radius:18px;
  background:linear-gradient(135deg,var(--c2),var(--c));color:#fff;display:flex;align-items:center;justify-content:center;
  box-shadow:0 12px 22px -8px color-mix(in srgb,var(--c) 55%,transparent)}
.hub-core .cico .ic{width:29px;height:29px}
.hub-core b{display:block;font-size:28px;color:#1E2C40;letter-spacing:.6px;line-height:1.3}
.hub-core p{font-size:15.5px;color:var(--ink2);line-height:1.62;margin-top:9px}
.spoke{border:1px solid var(--bd);border-radius:16px;padding:15px 18px;background:#fff;
  box-shadow:0 1px 2px rgba(38,53,75,.04),0 12px 26px -16px color-mix(in srgb,var(--c) 28%,transparent)}
.spoke .sh{display:flex;align-items:center;gap:9px}
.spoke .sico{width:32px;height:32px;border-radius:10px;background:var(--bg);border:1px solid var(--bd);
  color:var(--c);display:flex;align-items:center;justify-content:center;flex:0 0 auto}
.spoke b{font-size:18.5px;color:#1E2C40;letter-spacing:.3px}
.spoke p{font-size:14.5px;line-height:1.58;color:var(--ink2);margin-top:6px}

/* stats */
.stats{display:grid;gap:20px;margin-top:30px}
.stat{border:1px solid var(--bd);border-radius:20px;padding:24px 26px 22px;
  background:linear-gradient(180deg,var(--bg),#fff 66%);
  box-shadow:0 1px 2px rgba(38,53,75,.04),0 16px 34px -14px color-mix(in srgb,var(--c) 28%,transparent)}
.stat .sv{display:flex;align-items:baseline;gap:6px}
.stat .sv b{font-family:"JetBrains Mono",monospace;font-size:50px;font-weight:700;letter-spacing:-1.5px;line-height:1.1;
  background:linear-gradient(135deg,var(--c2),var(--c));-webkit-background-clip:text;background-clip:text;color:transparent}
.stat .sv i{font-style:normal;font-family:"JetBrains Mono",monospace;font-size:20px;font-weight:700;color:var(--c)}
.stat .sl{font-size:20.5px;color:#1E2C40;font-weight:700;margin-top:10px;letter-spacing:.3px}
.stat .st{font-size:14.5px;line-height:1.62;color:var(--ink2);margin-top:6px}

/* tail */
.note{display:grid;grid-template-columns:196px 1fr;gap:18px;align-items:center;
  margin-top:26px;padding:16px 24px;background:linear-gradient(90deg,#FFF5E4 0%,#FFFBF4 55%,#FFFFFF 100%);
  border:1px solid #F3DBB2;border-radius:16px;box-shadow:0 10px 24px -14px rgba(217,138,43,.35)}
.note b{display:flex;align-items:center;gap:9px;font-size:15.5px;color:#BE7616;letter-spacing:.6px}
.note b .ic{width:20px;height:20px;color:#E0962A}
.note span{font-size:16px;color:var(--ink2);line-height:1.62}
"""

ARROW_SVG = ('<svg viewBox="0 0 34 20" fill="none" stroke="currentColor" stroke-width="2.4" '
             'stroke-linecap="round" stroke-linejoin="round">'
             '<path d="M2 10h27"/><path d="m22 4 7 6-7 6"/></svg>')

ARCH_JS = r"""
(function(){
  var wrap=document.querySelector('.arch'); if(!wrap) return;
  var svg=wrap.querySelector('.wires'); if(!svg) return;
  var W=wrap.clientWidth, H=wrap.clientHeight;
  svg.setAttribute('viewBox','0 0 '+W+' '+H);
  svg.setAttribute('width',W); svg.setAttribute('height',H);
  var wb=wrap.getBoundingClientRect();
  var COLORS={blue:'#3182F6',green:'#16A879',purple:'#7557E6',slate:'#42779F'};
  var NS='http://www.w3.org/2000/svg';
  function el(t,a){var e=document.createElementNS(NS,t);for(var k in a)e.setAttribute(k,a[k]);return e;}
  var specs=JSON.parse(wrap.getAttribute('data-arrows')||'[]');
  specs.forEach(function(a,idx){
    var s=document.getElementById('b-'+a.from), t=document.getElementById('b-'+a.to);
    if(!s||!t) return;
    var r1=s.getBoundingClientRect(), r2=t.getBoundingClientRect();
    r1={l:r1.left-wb.left,t:r1.top-wb.top,r:r1.right-wb.left,b:r1.bottom-wb.top};
    r2={l:r2.left-wb.left,t:r2.top-wb.top,r:r2.right-wb.left,b:r2.bottom-wb.top};
    var c1x=(r1.l+r1.r)/2,c1y=(r1.t+r1.b)/2,c2x=(r2.l+r2.r)/2,c2y=(r2.t+r2.b)/2;
    var ovx=Math.min(r1.r,r2.r)-Math.max(r1.l,r2.l);
    var ovy=Math.min(r1.b,r2.b)-Math.max(r1.t,r2.t);
    var pts, lx, ly;
    if(a.dir==='v' || (a.dir!=='h' && ovx>18)){
      var down=c2y>c1y;
      var x1=Math.min(Math.max(c2x,r1.l+24),r1.r-24), x2=Math.min(Math.max(c1x,r2.l+24),r2.r-24);
      if(down){ pts=[[x1,r1.b],[x1,(r1.b+r2.t)/2],[x2,(r1.b+r2.t)/2],[x2,r2.t]]; }
      else { pts=[[x1,r1.t],[x1,(r1.t+r2.b)/2],[x2,(r1.t+r2.b)/2],[x2,r2.b]]; }
      lx=x2+10; ly=(down?(r1.b+r2.t):(r1.t+r2.b))/2-8;
    } else if(a.dir==='h' || ovy>18){
      var right=c2x>c1x;
      var y1=Math.min(Math.max(c2y,r1.t+20),r1.b-20), y2=Math.min(Math.max(c1y,r2.t+20),r2.b-20);
      if(right){ pts=[[r1.r,y1],[(r1.r+r2.l)/2,y1],[(r1.r+r2.l)/2,y2],[r2.l,y2]]; }
      else { pts=[[r1.l,y1],[(r1.l+r2.r)/2,y1],[(r1.l+r2.r)/2,y2],[r2.r,y2]]; }
      lx=(right?r1.r+r2.l:r1.l+r2.r)/2; ly=y1-12;
    } else {
      if(c2y>c1y){
        var my=(r1.b+r2.t)/2;
        pts=[[c1x,r1.b],[c1x,my],[c2x,my],[c2x,r2.t]];
        lx=c2x+10; ly=my-8;
      } else {
        var my2=(r1.t+r2.b)/2;
        pts=[[c1x,r1.t],[c1x,my2],[c2x,my2],[c2x,r2.b]];
        lx=c2x+10; ly=my2-8;
      }
    }
    if(a.label_at==='start'){ lx=pts[0][0]+12; ly=pts[0][1]-12; }
    var d='M'+pts[0][0]+' '+pts[0][1];
    for(var i=1;i<pts.length;i++){
      if(i<pts.length-1){
        var p=pts[i-1],q=pts[i],n=pts[i+1],R=12;
        var v1=[q[0]-p[0],q[1]-p[1]], v2=[n[0]-q[0],n[1]-q[1]];
        var l1=Math.hypot(v1[0],v1[1]), l2=Math.hypot(v2[0],v2[1]);
        var rr=Math.min(R,l1/2,l2/2);
        var b1=[q[0]-v1[0]/l1*rr, q[1]-v1[1]/l1*rr];
        var a2=[q[0]+v2[0]/l2*rr, q[1]+v2[1]/l2*rr];
        d+=' L'+b1[0]+' '+b1[1]+' Q'+q[0]+' '+q[1]+' '+a2[0]+' '+a2[1];
      } else { d+=' L'+pts[i][0]+' '+pts[i][1]; }
    }
    var color=COLORS[a.theme||'blue'];
    var mid='ah'+idx;
    var mk=el('marker',{id:mid,viewBox:'0 0 10 10',refX:'8',refY:'5',markerWidth:'6.5',markerHeight:'6.5',orient:'auto-start-reverse'});
    mk.appendChild(el('path',{d:'M0 0 L10 5 L0 10 z',fill:color}));
    svg.appendChild(mk);
    var path=el('path',{d:d,fill:'none',stroke:color,'stroke-width':a.dashed?'2.4':'2.6','stroke-linecap':'round','stroke-linejoin':'round',
      'marker-end':'url(#'+mid+')'});
    if(a.dashed) path.setAttribute('stroke-dasharray','7 7');
    if(a.both) path.setAttribute('marker-start','url(#'+mid+')');
    svg.appendChild(path);
    if(a.label){
      var fs=14.5, txt=String(a.label), wdt=0;
      for(var ci=0;ci<txt.length;ci++){ wdt += txt.charCodeAt(ci)>255 ? fs : fs*0.58; }
      var mid_h=(a.dir==='h' || (a.dir!=='v' && ovx<=18 && ovy>18));
      var anc=mid_h?'middle':'start';
      var cy=(mid_h?ly-2:ly+2);
      var tx=el('text',{x:lx,y:cy,fill:color,'font-size':fs,'font-weight':'700','text-anchor':anc,
        'paint-order':'stroke',stroke:'#FFFFFF','stroke-width':'5.5','stroke-linejoin':'round'});
      tx.textContent=a.label; svg.appendChild(tx);
    }
  });
})();
"""


def theme(i, given=None):
    return given or THEMES[i % len(THEMES)]


def head(s):
    lead = f'<div class="lead">{s["lead"]}</div>' if s.get("lead") else ""
    return (f'<div class="head"><div><div class="eyebrow">{s.get("kicker","")}</div>'
            f'<h1>{s["title"]}</h1></div>{lead}</div><div class="rule"></div>')


def step(s):
    out = ['<div class="steps">']
    for i, row in enumerate(s["rows"]):
        no, name, en, text = row[:4]
        ic = icon(row[4] if len(row) > 4 else None)
        en_html = f"<span>{en}</span>" if en else ""
        out.append(f'<div class="row t-{theme(i)}"><div class="no">{no}</div>'
                   f'<div class="ttl"><b>{ic}{name}</b>{en_html}</div>'
                   f'<div class="desc">{text}</div></div>')
    out.append("</div>")
    return "\n".join(out)


def panels(s):
    n = len(s["panels"])
    cls = "g2" if n == 2 else ("g4" if n == 4 else "g3")
    narrow = " narrow" if n >= 3 else ""
    out = [f'<div class="grid {cls}">']
    for i, p in enumerate(s["panels"]):
        en = f"<em>{p['en']}</em>" if p.get("en") else ""
        desc = f"<p>{p['desc']}</p>" if p.get("desc") else ""
        pico = f'<div class="pico">{icon(p.get("icon"))}</div>' if p.get("icon") else ""
        items = []
        for it in p["items"]:
            if len(it) == 3:
                no, name, text = it
                items.append(f'<div class="it{narrow}"><div class="n">{no}</div><b>{name}</b><span>{text}</span></div>')
            else:
                name, text = it
                items.append(f'<div class="it bob"><b>{name}</b><span>{text}</span></div>')
        out.append(f'<div class="panel t-{theme(i, p.get("theme"))}"><div class="ph">{pico}'
                   f'<div class="pt"><b>{p["name"]}</b>{en}{desc}</div></div>'
                   f'<div class="its">{"".join(items)}</div></div>')
    out.append("</div>")
    return "\n".join(out)


def layers(s):
    out = ['<div class="stack">']
    for i, b in enumerate(s["layers"]):
        en = f"<span>{b['en']}</span>" if b.get("en") else ""
        ico = f'<div class="bico">{icon(b.get("icon"))}</div>' if b.get("icon") else ""
        chips = ""
        if b.get("tags"):
            chips = '<div class="chips">' + "".join(f'<span class="chip">{t}</span>' for t in b["tags"]) + "</div>"
        out.append(f'<div class="band t-{theme(i, b.get("theme"))}"><div class="bn">{ico}'
                   f'<div><b>{b["name"]}</b>{en}</div></div>'
                   f'<div class="bt">{b.get("note","")}{chips}</div></div>')
    out.append("</div>")
    return "\n".join(out)


def flow(s):
    cols = s.get("flow_cols", min(len(s["flow"]), 3))
    rows = [s["flow"][i:i + cols] for i in range(0, len(s["flow"]), cols)]
    out = ['<div class="flow">']
    k = 0
    for r in rows:
        cells = []
        for i, node in enumerate(r):
            name, text = node[:2]
            ic = icon(node[2] if len(node) > 2 else None)
            if i:
                cells.append(f'<div class="arrow t-{THEMES[(k - 1) % len(THEMES)]}">{ARROW_SVG}</div>')
            cells.append(f'<div class="node t-{theme(k)}"><div class="nt">{ic}<b>{name}</b></div>'
                         f'<span>{text}</span></div>')
            k += 1
        out.append('<div class="frow">' + "".join(cells) + "</div>")
    out.append("</div>")
    return "\n".join(out)


def arch(s):
    cols = s.get("cols", 12)
    out = [f'<div class="arch" data-arrows=\'{json.dumps(s.get("arrows", []), ensure_ascii=False)}\' style="--cols:{cols}">',
           '<svg class="wires"></svg>']
    for i, b in enumerate(s.get("blocks", [])):
        cols_s, cols_e = b.get("cols", [1, cols + 1])
        rs = b.get("row", 1)
        rspan = b.get("rowspan", 1)
        compact = " compact" if b.get("compact") else ""
        ic = icon(b.get("icon"))
        head_html = (f'<div class="bh">{("<span class=\"bico\">" + ic + "</span>") if ic else ""}'
                     f'<b>{b["name"]}</b></div>')
        body = ""
        if b.get("big"):
            body += f'<div class="big">{b["big"]}</div>'
        if b.get("text"):
            body += f'<div class="bt">{b["text"]}</div>'
        if b.get("bullets"):
            body += '<ul class="bl">' + "".join(f"<li>{x}</li>" for x in b["bullets"]) + "</ul>"
        if b.get("pill"):
            body += f'<div class="bp">{icon(b.get("pill_icon") or "check")}{b["pill"]}</div>'
        out.append(f'<div class="blk t-{theme(i, b.get("theme"))}{compact}" id="b-{b["id"]}" '
                   f'style="grid-column:{cols_s}/{cols_e};grid-row:{rs}/{rs + rspan}">'
                   f'{head_html}{body}</div>')
    out.append("</div>")
    return "\n".join(out)



def compare(s):
    def card(p, i):
        ic = icon(p.get("icon"))
        pico = f'<div class="cico">{ic}</div>' if ic else ""
        tag = f'<span class="tag">{p["tag"]}</span>' if p.get("tag") else ""
        lis = "".join(f"<li>{x}</li>" for x in p.get("items", []))
        return (f'<div class="cmp-card t-{theme(i, p.get("theme"))}">'
                f'<div class="cmp-hd">{pico}<b>{p["title"]}</b>{tag}</div>'
                f'<ul class="cmp-list">{lis}</ul></div>')
    return (f'<div class="cmp">{card(s["left"], 0)}'
            f'<div class="cmp-mid"><div class="bar"></div><div class="vs">{s.get("vs","VS")}</div><div class="bar"></div></div>'
            f'{card(s["right"], 1)}</div>')


def matrix(s):
    out = ['<div class="mtx-wrap">']
    ax = s.get("axes") or {}
    if ax.get("y"):
        out.append(f'<div class="ax ax-y">{ax["y"]}</div>')
    if ax.get("x"):
        out.append(f'<div class="ax ax-x">{ax["x"]}</div>')
    out.append('<div class="mtx">')
    for i, q in enumerate(s["quads"][:4]):
        ic = icon(q.get("icon"))
        qico = f'<div class="qico">{ic}</div>' if ic else ""
        en = f'<em>{q["en"]}</em>' if q.get("en") else ""
        key = f'<span class="qkey">{q["key"]}</span>' if q.get("key") else ""
        out.append(f'<div class="qcard t-{theme(i, q.get("theme"))}"><div class="qh">{qico}<b>{q["name"]}</b>{en}</div>'
                   f'<p>{q.get("desc","")}</p>{key}</div>')
    out.append("</div></div>")
    return "\n".join(out)


def timeline(s):
    ms = s["milestones"]
    n = len(ms)
    out = [f'<div class="tl" style="grid-template-columns:repeat({n},1fr);gap:18px"><div class="tl-line"></div>']
    for i, m in enumerate(ms):
        ic = icon(m.get("icon"))
        out.append(f'<div class="tl-item t-{theme(i, m.get("theme"))}">'
                   f'<div class="tl-when">{m.get("when","")}</div>'
                   f'<div class="tl-dot"></div>'
                   f'<div class="tl-card"><b>{ic}{m["name"]}</b><p>{m.get("text","")}</p></div></div>')
    out.append("</div>")
    return "\n".join(out)


def funnel(s):
    st = s["funnel"]
    n = len(st)
    out = ['<div class="fn">']
    for i, f in enumerate(st):
        pct = 100 if n == 1 else 100 - i * (56 / (n - 1))
        ic = icon(f.get("icon"))
        val = ""
        if f.get("value"):
            unit = f'<i>{f["unit"]}</i>' if f.get("unit") else ""
            val = f'<div class="fn-v"><b>{f["value"]}</b>{unit}</div>'
        txt = f'<span>{f["text"]}</span>' if f.get("text") else ""
        out.append(f'<div class="fn-row t-{theme(i, f.get("theme"))}" style="width:{pct:.1f}%">'
                   f'<div class="fn-l">{ic}<b>{f["name"]}</b>{txt}</div>{val}</div>')
    out.append("</div>")
    return "\n".join(out)


def hub(s):
    h = s["hub"]
    sp = s.get("spokes", [])

    def spk(p, i):
        ic = icon(p.get("icon"))
        sico = f'<div class="sico">{ic}</div>' if ic else ""
        return (f'<div class="spoke t-{theme(i, p.get("theme"))}"><div class="sh">{sico}<b>{p["name"]}</b></div>'
                f'<p>{p.get("text","")}</p></div>')

    left = "".join(spk(p, i) for i, p in enumerate(sp[:2]))
    right = "".join(spk(p, i + 2) for i, p in enumerate(sp[2:4]))
    cico = f'<div class="cico">{icon(h.get("icon"))}</div>' if h.get("icon") else ""
    return (f'<div class="hub-wrap"><div class="hub-col">{left}</div>'
            f'<div class="hub-core t-{theme(0, h.get("theme"))}">{cico}<b>{h["name"]}</b><p>{h.get("text","")}</p></div>'
            f'<div class="hub-col">{right}</div></div>')


def stats(s):
    st = s["stats"]
    out = [f'<div class="stats" style="grid-template-columns:repeat({len(st)},1fr)">']
    for i, x in enumerate(st):
        unit = f'<i>{x["unit"]}</i>' if x.get("unit") else ""
        out.append(f'<div class="stat t-{theme(i, x.get("theme"))}"><div class="sv"><b>{x["value"]}</b>{unit}</div>'
                   f'<div class="sl">{x["label"]}</div><div class="st">{x.get("text","")}</div></div>')
    out.append("</div>")
    return "\n".join(out)


def page(s, width):
    body = {"step": step, "panels": panels, "layers": layers, "flow": flow, "arch": arch,
            "compare": compare, "matrix": matrix, "timeline": timeline, "funnel": funnel,
            "hub": hub, "stats": stats}[s["layout"]](s)
    tail = ""
    if s.get("note"):
        tail += (f'<div class="note"><b>{icon("bulb")}{s["note"][0]}</b>'
                 f'<span>{s["note"][1]}</span></div>')

    script = f"<script>{ARCH_JS}</script>" if s["layout"] == "arch" else ""
    css = CSS.replace("__W__", str(width))
    orbs = '<div class="orb o1"></div><div class="orb o2"></div><div class="orb o3"></div>'
    return (f'<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><style>{css}</style></head>\n'
            f'<body><div class="sheet">{orbs}{head(s)}\n{body}\n{tail}</div>{script}</body></html>')


def estimate(s):
    lay = s["layout"]
    if lay == "step":
        h = 230 + 126 * len(s["rows"])
    elif lay == "panels":
        inner = max(len(p["items"]) for p in s["panels"]) * 60 + 132
        h = 250 + inner * (1 if len(s["panels"]) <= 2 else 2)
    elif lay == "layers":
        h = 250 + 128 * len(s["layers"])
    elif lay == "flow":
        cols = s.get("flow_cols", min(len(s["flow"]), 3))
        h = 270 + 200 * ((len(s["flow"]) + cols - 1) // cols)
    elif lay == "compare":
        items = max(len(s["left"].get("items", [])), len(s["right"].get("items", [])))
        h = 330 + 70 * items
    elif lay == "matrix":
        h = 620
    elif lay == "timeline":
        h = 580
    elif lay == "funnel":
        h = 250 + 96 * len(s["funnel"])
    elif lay == "hub":
        sp = len(s.get("spokes", []))
        h = 320 + 190 * max(1, (sp + 1) // 2)
    elif lay == "stats":
        h = 520
    else:
        rows = 1
        for b in s.get("blocks", []):
            rows = max(rows, b.get("row", 1) + b.get("rowspan", 1) - 1)
        h = 280 + 250 * rows
    return int(h * 1.42)


def main():
    spec_path, out_dir = sys.argv[1], sys.argv[2]
    width = int(sys.argv[sys.argv.index("--width") + 1]) if "--width" in sys.argv else 1600
    name = os.path.splitext(os.path.basename(spec_path))[0]
    sp = importlib.util.spec_from_file_location(name, spec_path)
    mod = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(mod)
    os.makedirs(out_dir, exist_ok=True)
    hp = os.path.join(out_dir, "_heights.json")
    heights = json.load(open(hp, encoding="utf-8")) if os.path.exists(hp) else {}
    for s in mod.FIGS:
        open(os.path.join(out_dir, s["fig"] + ".html"), "w", encoding="utf-8").write(page(s, width))
        heights[s["fig"]] = estimate(s)
    json.dump(heights, open(hp, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(f"html: {len(mod.FIGS)} -> {out_dir}")


if __name__ == "__main__":
    main()