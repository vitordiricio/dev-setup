// Original grouped agent presentation, using native pins and status facts.
import { View, div } from "gpui-kit";
import { h_flex, v_flex, Scrollbar } from "gpui-base";
import { agents, terminals, spaces, checking, theme, run, shared, setShared, focused, nextCommand, setAgentOrder } from "herdr";
import { storedArray, storedObject, sessionName, childStatus, visibleAgents } from "./presentation.js";
import { button, programIcon, dot, glyph, narrow, elapsed, stop } from "./ui.js";
const RANK = { blocked: 4, done: 3, working: 2, idle: 1 };
export default class Agents extends View {
  init(_props, cx) {
    this.folded = new Set(); this.pendingPins = storedArray(localStorage, "pins"); this.migrating = new Set();
    this.changed = storedObject(localStorage, "changed");
    this.idleOpen = localStorage.getItem("idle.open") === "true";
    if (!checking()) cx.timer.every(30000, cx => cx.notify());
  }
  migrate(all) {
    const previous = this.pendingPins.length;
    this.pendingPins = this.pendingPins.filter(address => {
      const terminal = all.find(item => item.address === address && item.state === "live");
      if (!terminal) return true;
      if (terminal.labels?.["herdr.pinned"]) return false;
      if (!this.migrating.has(address)) { this.migrating.add(address); run("terminal.pin", { terminal: address, pinned: true }); }
      return true;
    });
    if (previous === this.pendingPins.length) return;
    if (this.pendingPins.length) localStorage.setItem("pins", JSON.stringify(this.pendingPins));
    else localStorage.removeItem("pins");
  }
  row(agent, all, listed, t, depth = 0) {
    const kids = all.filter(item => item.parent === agent.address && item.state === "live");
    const open = !this.folded.has(agent.address), name = sessionName(null, agent);
    const child = depth > 0, state = child ? childStatus(agent, listed) : agent.status;
    const label = child ? (name || agent.name || agent.template || agent.program?.name || agent.address) : (agent.space_name || "Space");
    const on = Boolean(agent.focused) || focused()?.shown === agent.address;
    return v_flex().flex_none()
      .child(h_flex().id(`agent-${agent.address}-${depth}`).h(!child && name ? 44 : 36).px(8 + depth * 12).gap(8).items_center().rounded(4)
        .text_color(t.foreground).when(on, el => el.bg(t.selected)).hover(el => el.bg(t.hover))
        .on_hover((over, cx) => { this.hovered = over ? agent.address : null; cx.notify(); })
        .on_click(() => run(child ? "terminal.peek" : "agent.focus", { terminal: agent.address }))
        .child(h_flex().id(`fold-${agent.address}-${depth}`).size(24).flex_none().rounded_full().bg(t.raised).items_center().justify_center()
          .on_click((_e, cx) => { if (!kids.length) return; cx.stop_propagation(); open ? this.folded.add(agent.address) : this.folded.delete(agent.address); cx.notify(); })
          .child(kids.length ? glyph(open ? "chevron-down" : "chevron-right", 12) : programIcon(agent.program, 16)))
        .child(v_flex().flex_1().min_w(0).gap(1).child(div().truncate().text_size(12).child(label))
          .when(!child && Boolean(name), el => el.child(div().truncate().text_size(10).text_color(t.muted).child(name))))
        .when(!child, el => el.child(div().text_size(10).text_color(t.dim).child(elapsed(Date.now() - (this.changed[agent.address]?.at ?? Date.now())))))
        .when(agent.pinned || this.hovered === agent.address, el => el.child(button(`pin-${agent.address}-${depth}`, agent.pinned ? "pin-off" : "pin", (_e, cx) => { cx.stop_propagation(); run("terminal.pin", { terminal: agent.address, pinned: !agent.pinned }); }, agent.pinned ? "Unpin" : "Pin to the top", agent.pinned, 18)))
        .child(dot(t, state)))
      .when(open, el => el.children(kids.map(item => this.row({ ...item, status: childStatus(item, listed) }, all, listed, t, depth + 1))));
  }
  render() {
    const t = theme(), all = terminals(), original = agents(), listed = new Map(original.map(a => [a.address, a.status]));
    this.migrate(all);
    let changed = false;
    for (const agent of original) {
      const state = agent.status === "done" ? "idle" : agent.status;
      if (this.changed[agent.address]?.s !== state) { this.changed[agent.address] = { s: state, at: Date.now() }; changed = true; }
    }
    if (changed) localStorage.setItem("changed", JSON.stringify(this.changed));
    const list = visibleAgents(original, all, narrow());
    const urgency = agent => Math.max(RANK[agent.status] ?? 0, ...all.filter(item => item.parent === agent.address && item.state === "live").map(item => {
      const status = childStatus(item, listed); return status === "done" ? 1 : RANK[status] ?? 0;
    }));
    list.sort((a, b) => Number(Boolean(b.pinned)) - Number(Boolean(a.pinned)) || urgency(b) - urgency(a) || b.seq - a.seq);
    // Same command navigation order as the visible presentation, with native agent.select support.
    setAgentOrderSafe(list);
    if (narrow()) return v_flex().size_full().bg(t.chrome).items_center().children(list.map(agent =>
      div().id(`rail-${agent.address}`).size(32).my(2).flex().items_center().justify_center().rounded(4).text_color(t.muted)
        .when(agent.focused, el => el.bg(t.selected)).hover(el => el.bg(t.hover)).tooltip([agent.space_name, sessionName(null, agent)].filter(Boolean).join(" · "))
        .on_click(() => run("agent.focus", { terminal: agent.address })).child(programIcon(agent.program))));
    const grouped = shared("agents.sort") === "grouped";
    const groups = grouped ? spaces().map(space => ({ title: space.name, members: list.filter(a => a.space === space.id) }))
      : [ ["Needs you", "blocked"], ["Done", "done"], ["Working", "working"] ].map(([title, status]) => ({ title, status, members: list.filter(a => a.status === status) }));
    const idle = grouped ? [] : list.filter(a => a.status === "idle");
    return v_flex().size_full().min_h(0).bg(t.chrome).border_t(1).border_color(t.border).font_family("Roboto").font_weight(400).line_height(1.2)
      .child(h_flex().h(32).flex_none().px(16).items_center().text_size(11).text_color(t.dim).child(div().flex_1().child("Agents"))
        .child(button("agents-sort", grouped ? "layers" : "clock", () => setShared("agents.sort", grouped ? "priority" : "grouped"), grouped ? "Sort by priority" : "Group by space")))
      .child(v_flex().id("agent-list").flex_1().min_h(0).overflow_y_scrollbar().px(8).children(groups.filter(g => g.members.length).map(group =>
        v_flex().flex_none().child(div().h(30).pt(9).px(8).text_size(11).text_color(t[group.status] ?? t.dim).child(`${group.title}  ${group.members.length}`))
          .children(group.members.map(agent => this.row(agent, all, listed, t))))))
      .when(idle.length > 0, el => el.child(v_flex().flex_none().px(8).border_t(1).border_color(t.border)
        .child(h_flex().id("idle-toggle").h(32).px(8).gap(6).items_center().text_size(11).text_color(t.dim).hover(el => el.text_color(t.foreground))
          .on_click((_e, cx) => { this.idleOpen = !this.idleOpen; localStorage.setItem("idle.open", String(this.idleOpen)); cx.notify(); })
          .child(div().flex_1().child(`Idle  ${idle.length}`)).child(glyph(this.idleOpen ? "chevron-up" : "chevron-down", 11)))
        .child(v_flex().max_h(150).overflow_y_scrollbar().children((this.idleOpen ? idle : idle.filter(a => a.focused)).map(agent => this.row(agent, all, listed, t))))));
  }
}
const setAgentOrderSafe = list => setAgentOrder(list.map(agent => agent.address));
