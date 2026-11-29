// Original Warp-style chrome. No copied workspace implementation.
import { View, div, image } from "gpui-kit";
import { h_flex, v_flex } from "gpui-base";
import { checking, theme, props, window, run, spaces, shared, setShared, layout, updates, keys, nextCommand } from "herdr";
import { button, glyph, find, narrow, toggleSidebar, stop } from "./ui.js";
const DETAILS = "warp.sidebar.detailed";
export default class Chrome extends View {
  init(properties, cx) {
    if (properties?.footer || checking()) return;
    cx.spawn(async cx => { for (;;) {
      const command = await nextCommand();
      if (command === "toggle-details") setShared(DETAILS, shared(DETAILS) !== true);
      else if (command === "detailed-on") setShared(DETAILS, true);
      else if (command === "detailed-off") setShared(DETAILS, false);
    }});
  }
  render() {
    const t = theme(), collapsed = narrow(), mac = window()?.platform === "macos";
    const search = () => run("mod.open", { name: "picker" });
    if (props()?.footer) {
      const visible = !find(layout(), "agents")?.hidden;
      return h_flex().size_full().bg(t.chrome).border_t(1).border_color(t.border)
        .when(!collapsed, el => el.px(6).gap(4).items_center()
          .child(button("settings", "settings", () => run("app.settings"), updates()?.app?.ready ? "Settings — update ready" : "Settings"))
          .child(button("machines", "monitor", () => run("mod.open", { name: "machine-add" }), "Machines"))
          .child(button("agents-toggle", "agents-toggle", () => run("layout.toggle", { id: "agents" }), visible ? "Hide Agents and Idle" : "Show Agents and Idle", visible))
          .child(div().flex_1()).child(div().pr(10).min_w(0).truncate().text_size(10).text_color(t.muted).child(spaces().find(s => s.active)?.machine ?? "This computer")));
    }
    if (collapsed) return v_flex().size_full().bg(t.chrome)
      .child(h_flex().h(36).items_center().justify_center().when(!mac, el => el.child(button("sidebar-open", "panel-left", toggleSidebar, "Show sidebar"))))
      .child(h_flex().h(32).items_center().justify_center().child(button("search", "search", search, "Search")));
    const detailed = shared(DETAILS) === true;
    const shortcut = keys().find(item => item.action === "mod.open:picker")?.keys;
    return v_flex().size_full().font_family("Roboto").font_weight(400).line_height(1.2).bg(t.chrome).border_b(1).border_color(t.border)
      .child(h_flex().h(36).flex_none().pl(mac ? 76 : 12).pr(8).gap(8).items_center()
        .child(image("frame/welcome/herdr.png").size(16).rounded(4))
        .child(div().flex_1().text_size(12).font_weight(500).text_color(t.foreground).child("Herdr"))
        .child(button("detailed-toggle", "detailed-view", () => setShared(DETAILS, !detailed), detailed ? "Compact view" : "Detailed view", detailed))
        .child(button("sidebar-toggle", "panel-left", toggleSidebar, "Hide sidebar")))
      .child(h_flex().h(32).flex_none().px(8).py(4).gap(4).items_center()
        .child(h_flex().id("search-field").flex_1().min_w(0).h(24).px(6).gap(6).rounded(4).items_center().text_size(12).text_color(t.dim)
          .hover(el => el.bg(t.hover).text_color(t.foreground)).tooltip(shortcut ? `Search (${shortcut})` : "Search")
          .on_mouse_down("left", stop).on_click(search).child(glyph("search", 12)).child("Search"))
        .child(button("filter", "list-filter", search, "Find a space"))
        .child(button("space-new", "plus", () => run("space.new"), "New space")));
  }
}
