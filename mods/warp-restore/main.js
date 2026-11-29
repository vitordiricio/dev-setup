// Small, always-visible service strip; capture only. Recovery runs in root Bash startup.
import { View, div } from "gpui-kit";
import { h_flex, v_flex } from "gpui-base";
import { checking, appHome, exec, terminals, panes, theme, shared, setShared, nextCommand, props, openOverlay, closeOverlay } from "herdr";
import { button } from "./ui.js";
export default class Restore extends View {
  init(properties, cx) {
    if (properties?.dialog || checking()) return;
    const refresh = cx => {
      if (this.busy) return; this.busy = true;
      cx.spawn(async cx => {
        try {
          const visible = new Set(panes().map(pane => pane.terminal));
          const snapshot = terminals().filter(item => visible.has(item.address) && !item.address.includes("/"))
            .map(item => ({ address: item.address }));
          const result = await exec("python3", [appHome()+"/integrations/resume.py", "--home", appHome(), "sync", JSON.stringify(snapshot)], { timeout: 10000 });
          if (result.code === 0) setShared("warp.resume.status", JSON.parse(result.stdout));
          else setShared("warp.resume.status", { error: "Session metadata helper failed", records: [] });
        } catch (error) { setShared("warp.resume.status", { error: String(error), records: [] }); }
        finally { this.busy = false; cx.notify(); }
      });
    };
    refresh(cx); cx.timer.every(5000, refresh);
    cx.spawn(async cx => { for (;;) {
      const command = await nextCommand();
      if (command === "open") openOverlay({ mod: "warp-restore", kind: "dialog", width: 560, props: { dialog: true } });
      if (command === "refresh") refresh(cx);
    }});
  }
  render() {
    const t = theme();
    if (!props()?.dialog) return div().h(1).w_full().bg(t.canvas);
    const status = shared("warp.resume.status") ?? { records: [] };
    return v_flex().w_full().p(16).gap(12).bg(t.popover).font_family("Roboto").text_size(12).text_color(t.foreground)
      .child(h_flex().items_center().child(div().flex_1().font_medium().child("Retomada de sessões"))
        .child(button("resume-close", "x", () => closeOverlay(props().overlay), "Close")))
      .child(div().text_color(t.muted).child(status.error || (status.enabled ? "Ativa: novos shells recuperados após reiniciar retomam as conversas registradas." : "Desativada. Instale a integração com --resume.")))
      .children((status.records ?? []).map(record => v_flex().py(4).gap(2)
        .child(div().child(`${record.agent} · ${record.cwd?.split('/').pop() || '~'}`))
        .child(div().text_color(t.muted).child(record.active ? "Conversa registrada para retomada" : `Encerrada · ${record.status}`))))
      .child(div().text_size(11).text_color(t.dim).child("Metadados locais, sem transcrições. Retomada não reenvia prompts nem ativa flags de permissão."));
  }
}
