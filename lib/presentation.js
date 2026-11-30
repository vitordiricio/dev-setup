// Presentation rules owned by herdr-warp. No terminal execution or Git access.
// Name/status/wheel rules adapt Herdr's Apache-2.0 components (0.1.18).
export function storedObject(storage, key) {
  try {
    const value = JSON.parse(storage.getItem(key) ?? "{}");
    return value && typeof value === "object" && !Array.isArray(value) ? value : {};
  } catch { return {}; }
}

export function storedArray(storage, key) {
  try {
    const value = JSON.parse(storage.getItem(key) ?? "[]");
    return Array.isArray(value) ? value.filter(item => typeof item === "string") : [];
  } catch { return []; }
}

export const cleanTitle = value => (value ?? "").replace(
  /^(?:\[ [!.] \] |[✋⏳]\uFE0F?(?=\s)|(?!(?:\p{Emoji}\uFE0F|[#*]\u20E3))[^\p{L}\p{N}\p{Ps}\p{Pi}\p{Emoji_Presentation}])+/u, "").trim();

export function manualTabName(tab, program) {
  return Boolean(tab?.named && tab.name?.trim() && tab.name !== program?.name);
}

export function sessionName(tab, session) {
  const program = session?.program;
  const paneName = session?.pane_name || (session?.pane ? session.name : null);
  if (paneName?.trim()) return paneName;
  if (manualTabName(tab, program)) return tab.name;
  if (program?.shell && !program.agent) return "";
  const raw = (session?.title ?? "").trim();
  if (/^[~/]|^[A-Za-z]:\\/.test(raw.replace(/^[^\p{L}\p{N}~/]+/u, ""))) return "";
  const live = cleanTitle(raw), lower = live.toLowerCase();
  if (!live || live === session?.terminal || live === session?.address
      || /^t[0-9a-f]+$/i.test(live) || /^\d+$/.test(live)
      || lower === program?.name?.toLowerCase() || lower === program?.key?.toLowerCase()
      || live.includes("@")) return "";
  return live;
}

export function tabLabel(tab, panes) {
  const mine = panes.filter(pane => pane.tab === tab.id);
  const lead = mine.find(pane => pane.program?.agent)
    ?? mine.find(pane => pane.focused) ?? mine[0];
  if (manualTabName(tab, lead?.program)) return tab.name;
  return sessionName(null, lead) || lead?.program?.name || lead?.title || "Terminal";
}

export function wheelCommand(state, event, now) {
  if (event.delta_lines) {
    return event.delta_lines.y ? (event.delta_lines.y > 0 ? "tab.prev" : "tab.next") : null;
  }
  const delta = event.delta?.y ?? 0;
  if (!delta) return null;
  if (event.touch_phase === "started" || now - state.at > 250 || delta * state.acc < 0) {
    Object.assign(state, { acc: 0, steps: 0 });
  }
  state.at = now;
  state.acc += delta;
  const threshold = state.steps ? 60 : 20;
  if (Math.abs(state.acc) < threshold || now - state.last < 100) return null;
  state.acc -= Math.sign(state.acc) * threshold;
  state.steps++;
  state.last = now;
  return delta > 0 ? "tab.prev" : "tab.next";
}

export function activeRow(rows, space, detailed) {
  const tab = space?.tabs?.find(item => item.active);
  const candidates = [detailed && `details-${tab?.id}`, `card-${space?.id}`, `tree-${space?.id}`];
  for (const key of candidates) {
    const index = rows.findIndex(row => row.key === key);
    if (index >= 0) return index;
  }
  return -1;
}

export function childStatus(child, listed) {
  if (listed.has(child.address)) return listed.get(child.address);
  return child.status === "error" ? "blocked" : child.status === "done" ? "idle" : child.status;
}

export function visibleAgents(list, terminals, collapsed) {
  if (collapsed) return list;
  const children = new Map();
  for (const terminal of terminals) {
    if (terminal.state !== "live" || !terminal.parent) continue;
    const siblings = children.get(terminal.parent) ?? [];
    siblings.push(terminal.address);
    children.set(terminal.parent, siblings);
  }
  const nested = new Set();
  const walk = address => {
    for (const child of children.get(address) ?? []) {
      if (nested.has(child)) continue;
      nested.add(child);
      walk(child);
    }
  };
  for (const agent of list) walk(agent.address);
  return list.filter(agent => agent.pinned || !nested.has(agent.address));
}

// Live, exact-process compatibility for sessions started by the pre-job-control helper.
// Native process detection always wins; never infer an agent from a retained OSC title.
export function presentedPanes(panes, identities, now = Date.now()) {
  return panes.map(pane => {
    const identity = pane.terminal && !pane.terminal.includes("/") ? identities?.[pane.terminal] : null;
    if (!pane.program?.shell || !identity?.program?.agent || !(identity.expires > now)) return pane;
    return { ...pane, program: identity.program };
  });
}
