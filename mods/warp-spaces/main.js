// Original Warp sidebar, composed from public spaces/panes APIs. No upstream mod copies.
import { View, div, svg } from "gpui-kit";
import { h_flex, v_flex, ScrollHandle } from "gpui-base";
import { spaces, panes, machines, run, openOverlay, shared, setShared, theme, checking, nextCommand } from "herdr";
import { tabLabel, manualTabName, storedArray, activeRow, presentedPanes } from "./presentation.js";
import { DETAILS, CLOSED_DETAILS, tabGroups, panelLabel, focusPanel } from "./details.js";
import { glyph, programIcon, dot, narrow, button, elapsed, stop } from "./ui.js";
import { GitInfo } from "./git-info.js";
const PINS = "warp.spaces.pinned";
export default class Spaces extends View {
  init(_props, cx) {
    this.git = new GitInfo(); this.scroll = ScrollHandle.new(); this.openTrees = new Set(storedArray(localStorage, "worktrees.open"));
    this.foldedMachines = new Set(storedArray(localStorage, "machines.folded")); this.hovered = null;
    if (checking()) return;
    const refresh = cx => { this.git.update(spaces(), panes(), cx); cx.notify(); };
    refresh(cx); cx.timer.every(1000, refresh);
    cx.spawn(async cx => { for (;;) {
      const command = await nextCommand();
      if (command.startsWith("toggle-details:")) this.toggleDetails(command.slice(15));
      if (command.startsWith("open-pane:")) { const pane = panes().find(p => p.pane === command.slice(10)); if (pane) focusPanel(pane, panes(), run); }
    }});
  }
  close() { this.git.close(); }
  pins() {
    const value = shared(PINS);
    if (Array.isArray(value)) return value;
    // One-time state migration only: no Noctua code or assets are loaded.
    const legacy = shared("noctua.spaces.pinned");
    if (Array.isArray(legacy)) { setShared(PINS, legacy); return legacy; }
    return [];
  }
  toggleDetails(id) {
    const value = shared(CLOSED_DETAILS), closed = new Set(Array.isArray(value) ? value : []);
    closed.has(id) ? closed.delete(id) : closed.add(id); setShared(CLOSED_DETAILS, [...closed]);
  }
  openDetails(id) { const value = shared(CLOSED_DETAILS); return !Array.isArray(value) || !value.includes(id); }
  groups(list, all) {
    const records = list.map((space, index) => ({ space, index, git: this.git.get(space, all) }));
    const roots = new Set(records.filter(row => row.git && !row.git.linked).map(row => row.git.common));
    const nested = row => row.git?.linked && roots.has(row.git.common);
    const groups = [], used = new Set();
    for (const row of records.filter(row => !nested(row))) {
      const owns = row.git && !row.git.linked && !used.has(row.git.common); if (owns) used.add(row.git.common);
      groups.push({ head: row, children: owns ? records.filter(item => nested(item) && item.git.common === row.git.common) : [] });
    }
    const pinned = this.pins(); return groups.sort((a, b) => Number(pinned.includes(b.head.space.id)) - Number(pinned.includes(a.head.space.id)));
  }
  details(space, group, all, t, height, last) {
    const selected = space.active && group.tab.active, join = (height - 8) / 2, ink = t.border;
    return div().relative().h(height).pl(32).pr(8).pb(8)
      .child(div().absolute().left(22).top(-4).w(1).h(last ? join : height + 4).bg(ink))
      .child(div().absolute().left(22).top(join - 4).w(10).h(4).border_l(1).border_b(1).border_color(ink).rounded_bl(4))
      .child(v_flex().id(`details-${group.tab.id}`).relative().h_full().min_w(0).px(3).py(3).rounded(4)
        .bg(selected ? t.raised : t.chrome).hover(el => el.bg(t.hover))
        .child(div().absolute().left(0).top(join - 11).w(2).h(22).rounded_full().bg(selected ? t.accent : ink))
        .on_mouse_down("left", stop).on_mouse_up("left", stop)
        .on_click(() => { const zoom = group.panes.find(pane => pane.zoomed); if (zoom) run("pane.zoom", { pane: zoom.pane }); run("tab.select", { id: group.tab.id }); })
        .on_mouse_down("right", (_e, cx) => { cx.stop_propagation(); openOverlay({ mod: "menu", kind: "popup", width: 220, props: { tab: "tab", target: { id: group.tab.id, space: space.id } } }); })
        .when(group.panes.length > 1 && manualTabName(group.tab, group.panes.find(p => p.program?.agent)?.program), el => el.child(div().h(16).px(5).text_size(10).text_color(t.muted).truncate().child(group.tab.name)))
        .children(group.panes.map(pane => h_flex().id(`detail-pane-${pane.pane}`).h(26).flex_none().px(5).gap(7).rounded(4).items_center()
          .text_size(12).text_color(pane.focused ? t.foreground : t.muted).when(selected && pane.focused, el => el.bg(t.selected)).hover(el => el.bg(t.hover))
          .tooltip([panelLabel(pane, group.tab, group.panes.length), pane.cwd].filter(Boolean).join("\n"))
          .on_mouse_down("left", stop).on_mouse_up("left", stop).on_click((_e, cx) => { cx.stop_propagation(); focusPanel(pane, all, run); })
          .child(programIcon(pane.program, 14)).child(div().flex_1().min_w(0).truncate().child(panelLabel(pane, group.tab, group.panes.length)))
          .when(pane.status && pane.status !== "idle", el => el.child(dot(t, pane.status, 7))))));
  }
  card(row, trees, t, all, child = false) {
    const { space, git } = row, tab = space.tabs.find(item => item.active) ?? space.tabs[0];
    const program = all.find(pane => pane.tab === tab?.id && pane.program?.agent)?.program;
    const timestamps = space.tabs.filter(item => item.status === space.status).map(item => space.status === "working" ? item.working_since : item.changed_at).filter(value => typeof value === "number");
    const since = timestamps.length ? (space.status === "done" ? Math.max(...timestamps) : Math.min(...timestamps)) : null;
    const stateLabel = since == null || !["working", "blocked", "done"].includes(space.status) ? "" : `${space.status === "blocked" ? "waiting" : space.status} ${elapsed(Date.now() - since)}${space.status === "done" ? " ago" : ""}`;
    const pinned = this.pins().includes(space.id), expanded = this.openDetails(space.id), detailed = shared(DETAILS) === true;
    const card = h_flex().id(`space-${space.id}`).h(44).px(8).py(8).gap(8).rounded(4).items_start().text_color(t.foreground)
      .bg(space.active ? t.selected : t.chrome).hover(el => el.bg(t.hover))
      .on_hover((over, cx) => { this.hovered = over ? space.id : null; cx.notify(); })
      .on_mouse_down("left", () => { this.pressed = space.id; })
      .on_mouse_up("left", () => {
        if (!this.pressed) return;
        if (this.pressed && this.pressed !== space.id) run("space.move", { id: this.pressed, index: row.index + 1 });
        else run("space.select", { id: space.id }); this.pressed = null;
      })
      .on_mouse_down("right", () => openOverlay({ mod: "menu", kind: "popup", width: 220, props: { tab: "space", target: { id: space.id } } }))
      .child(h_flex().size(24).flex_none().rounded_full().bg(t.raised).items_center().justify_center().text_color(t.muted)
        .child(program ? programIcon(program, 16) : svg("mods/warp-chrome/warp-terminal.svg").size(16))
        .when(space.status && space.status !== "idle", el => el.child(div().absolute().ml(16).mt(16).child(dot(t, space.status, 7)))))
      .child(v_flex().flex_1().min_w(0).gap(1)
        .child(h_flex().h(14.4).gap(4).items_center().child(div().flex_1().min_w(0).truncate().text_size(12).child(space.name))
          .when(Boolean(stateLabel), el => el.child(div().flex_none().text_size(10).text_color(t.dim).child(stateLabel))))
        .child(h_flex().h(12).gap(4).items_center().text_size(10).text_color(t.muted)
          .child(div().flex_1().min_w(0).truncate().child(tab ? tabLabel(tab, all) : "Terminal"))
          .when(Boolean(git?.branch), el => el.child(glyph("git-branch", 10)).child(div().max_w(64).truncate().child(git.branch)))
          .when(Boolean(git?.ahead || git?.behind), el => el.child(div().text_size(9).text_color(t.dim).child(`↑${git.ahead} ↓${git.behind}`)))))
      .when(pinned || this.hovered === space.id, el => el.child(button(`space-pin-${space.id}`, pinned ? "pin-off" : "pin", (_e, cx) => { cx.stop_propagation(); const pins = this.pins(); setShared(PINS, pinned ? pins.filter(id => id !== space.id) : [...pins, space.id]); }, pinned ? "Unpin space" : "Pin space", pinned, 16)))
      .when(trees.length > 0, el => el.child(button(`worktrees-${space.id}`, this.openTrees.has(git.common) ? "chevron-down" : "chevron-right", (_e, cx) => {
        cx.stop_propagation(); this.openTrees.has(git.common) ? this.openTrees.delete(git.common) : this.openTrees.add(git.common); localStorage.setItem("worktrees.open", JSON.stringify([...this.openTrees])); cx.notify();
      }, "Worktrees", false, 16)))
      .when(detailed, el => el.child(button(`fold-details-${space.id}`, expanded ? "chevron-down" : "chevron-right", (_e, cx) => { cx.stop_propagation(); this.toggleDetails(space.id); }, "Expand/collapse terminals", false, 16)));
    return div().h(48).pl(child ? 24 : 8).pr(8).pb(4).child(card);
  }
  render(cx) {
    const t = theme(), list = spaces(), all = presentedPanes(panes(), shared("warp.resume.identities")), groups = this.groups(list, all), rows = [];
    if (narrow()) return v_flex().size_full().bg(t.chrome).items_center().overflow_y_scrollbar().children(list.map(space =>
      div().id(`rail-space-${space.id}`).size(32).my(2).rounded(4).flex().items_center().justify_center().text_color(t.muted).tooltip(space.name)
        .when(space.active, el => el.bg(t.selected)).hover(el => el.bg(t.hover)).on_click(() => run("space.select", { id: space.id })).child(glyph("terminal", 16))))
      .child(button("rail-new-space", "plus", () => run("space.new"), "New space"));
    const counts = {};
    for (const space of list) { const info = this.git.get(space, all); if (info) counts[space.id] = { add: info.add, del: info.del }; }
    if (list.length && JSON.stringify(shared("warp.changes.lines")) !== JSON.stringify(counts)) setShared("warp.changes.lines", counts);
    const append = (row, trees, child) => {
      rows.push({ key: `${child ? 'tree' : 'card'}-${row.space.id}`, h: 48, node: this.card(row, trees, t, all, child) });
      if (shared(DETAILS) !== true || !this.openDetails(row.space.id)) return;
      const tabs = tabGroups(row.space, all);
      tabs.forEach((group, index) => { const named = group.panes.length > 1 && manualTabName(group.tab, group.panes.find(p => p.program?.agent)?.program);
        const height = 14 + Math.max(1, group.panes.length) * 26 + (named ? 16 : 0);
        rows.push({ key: `details-${group.tab.id}`, h: height, node: this.details(row.space, group, all, t, height, index === tabs.length - 1) });
      });
    };
    const remote = machines().filter(machine => machine.name);
    for (const machine of remote.length ? [{ name: null, layout: 'ready' }, ...remote] : [{ name: null }]) {
      const folded = this.foldedMachines.has(machine.name);
      if (remote.length) rows.push({ key: `machine-${machine.name}`, h: 30, node: h_flex().h(30).px(16).gap(7).items_center().text_size(11).text_color(t.dim)
        .on_click((_e, cx) => { folded ? this.foldedMachines.delete(machine.name) : this.foldedMachines.add(machine.name); localStorage.setItem("machines.folded", JSON.stringify([...this.foldedMachines])); cx.notify(); })
        .child(glyph(machine.name ? "server" : "monitor", 13)).child(div().flex_1().child(machine.name || "This computer")).child(glyph(folded ? "chevron-right" : "chevron-down", 11)) });
      if (folded) continue;
      for (const group of groups.filter(item => (item.head.space.machine ?? null) === machine.name)) {
        append(group.head, group.children, false);
        if (group.head.git && this.openTrees.has(group.head.git.common)) for (const row of group.children) append(row, [], true);
      }
    }
    const at = activeRow(rows, list.find(space => space.active), shared(DETAILS) === true), key = rows[at]?.key;
    if (key !== this.selected) { this.selected = key; if (at >= 0) this.scroll.scroll_to_item(at); }
    return v_flex().size_full().min_h(0).pt(6).bg(t.chrome).font_family("Roboto").font_weight(400).line_height(1.2)
      .child(v_flex().id("space-list").size_full().min_h(0).overflow_y_scrollbar().track_scroll(this.scroll)
        .on_size_change((_size, cx) => { if (at >= 0) { this.scroll.scroll_to_item(at); cx.notify(); } })
        .children(rows.map(row => div().flex_none().h(row.h).child(row.node))));
  }
}
