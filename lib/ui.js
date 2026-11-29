// Original herdr-warp presentation primitives. Runtime facts come from Herdr.
import { div, svg, image } from "gpui-kit";
import { h_flex } from "gpui-base";
import { layout, window, run, shared, setShared, theme } from "herdr";
export const ICONS = "mods/warp-chrome";
export function find(node, id) {
  if (node?.id === id) return node;
  for (const child of node?.children ?? []) { const match = find(child, id); if (match) return match; }
  return null;
}
export const narrow = () => (find(layout(), "sidebar")?.size?.px ?? 248) < 160;
export function toggleSidebar() {
  const collapsed = narrow();
  if (!collapsed) setShared("sidebar.width", find(layout(), "sidebar")?.size?.px ?? 248);
  run("layout.resize", { id: "sidebar", px: collapsed ? (shared("sidebar.width") ?? 248) : window()?.platform === "macos" ? 76 : 52 });
}
export const stop = (_e, cx) => cx.stop_propagation();
export function glyph(name, size = 14) { return svg(`${ICONS}/${name}.svg`).size(size).flex_none(); }
export function programIcon(program, size = 16) {
  return program?.icon ? program.tint ? svg(program.icon).size(size).flex_none() : image(program.icon).size(size).flex_none() : glyph("terminal", size);
}
export function dot(t, status, size = 9) {
  if (status === "working") return glyph("loader-circle", size + 2).text_color(t.working).spin(900);
  if (status === "idle") return div().size(size).flex_none().rounded_full().border(1.5).border_color(t.dim);
  return status ? div().size(size).flex_none().rounded_full().bg(t[status] ?? t.dim) : null;
}
export function button(id, name, action, tip, selected = false, size = 24) {
  const t = theme();
  return h_flex().id(id).size(size).flex_none().items_center().justify_center().rounded(4)
    .text_color(selected ? t.foreground : t.dim).when(selected, el => el.bg(t.raised))
    .hover(el => el.bg(t.hover).text_color(t.foreground)).tooltip(tip)
    .on_mouse_down("left", stop).on_click(action).child(glyph(name));
}
export const elapsed = ms => {
  const minutes = Math.floor(Math.max(0, ms) / 60000);
  return minutes < 1 ? "<1m" : minutes < 60 ? `${minutes}m` : minutes < 1440 ? `${Math.floor(minutes / 60)}h` : `${Math.floor(minutes / 1440)}d`;
};
