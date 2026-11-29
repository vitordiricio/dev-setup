// Original, bounded sidebar metadata reader. File browsing/diffs belong to native mods.
import { exec, watchFolder, window } from "herdr";
export const locationKey = (space, panes) => {
  const ids = new Set((space.tabs ?? []).map(tab => tab.id));
  return JSON.stringify([space.machine ?? null, panes.find(pane => ids.has(pane.tab) && pane.cwd)?.cwd || space.folder]);
};
const trimLine = text => text.replace(/\n$/, "");
export class GitInfo {
  constructor() { this.records = new Map(); this.pending = new Set(); this.watches = new Map(); this.running = false; }
  get(space, panes) { return this.records.get(locationKey(space, panes))?.value; }
  update(spaces, panes, cx) {
    const keys = new Set(spaces.map(space => locationKey(space, panes)));
    for (const key of this.records.keys()) if (!keys.has(key)) this.records.delete(key);
    const repos = new Set([...this.records.values()].map(record => record.value?.common).filter(Boolean));
    for (const [repo, pending] of this.watches) if (!repos.has(JSON.stringify([null, repo]))) { pending.cancel(); this.watches.delete(repo); }
    if (window()?.active === false || this.running) return;
    for (const key of keys) if (JSON.parse(key)[1] && (this.records.get(key)?.pollAt ?? 0) <= Date.now()) this.pending.add(key);
    if (!this.pending.size) return;
    this.running = true;
    cx.spawn(async cx => {
      try {
        const queue = [...this.pending].filter(key => keys.has(key)); this.pending.clear(); let index = 0;
        await Promise.all(Array.from({ length: Math.min(3, queue.length) }, async () => {
          while (index < queue.length && window()?.active !== false) await this.read(queue[index++], cx);
        }));
      } finally { this.running = false; cx.notify(); }
    });
  }
  async read(key, cx) {
    const [on, cwd] = JSON.parse(key), previous = this.records.get(key), began = Date.now();
    this.records.set(key, { value: previous?.value, pollAt: began + 60000 });
    const git = args => exec("git", ["--no-optional-locks", "-c", "core.fsmonitor=false", "-c", "diff.autoRefreshIndex=false", ...args], { cwd, on, timeout: 10000 });
    try {
      const [top, common] = await Promise.all([git(["rev-parse", "--path-format=absolute", "--show-toplevel"]), git(["rev-parse", "--path-format=absolute", "--git-common-dir"])]);
      if (top.code || common.code) { if (/not a git repository/i.test(top.stderr + common.stderr)) this.records.set(key, { value: null, pollAt: Date.now() + 60000 }); return; }
      const root = trimLine(top.stdout), directory = trimLine(common.stdout);
      const [branch, counts] = await Promise.all([git(["symbolic-ref", "--quiet", "--short", "HEAD"]), git(["rev-list", "--left-right", "--count", "HEAD...@{upstream}"])]);
      const [ahead, behind] = counts.code ? [0, 0] : counts.stdout.trim().split(/\s+/).map(Number);
      const value = { common: JSON.stringify([on, directory]), linked: directory !== `${root}/.git`, branch: branch.code ? "(detached)" : branch.stdout.trim(), ahead, behind, add: 0, del: 0 };
      this.records.set(key, { value, pollAt: Date.now() + 60000 }); cx.notify();
      if (!on) this.watch(directory, value.common, cx);
      let diffs = [await git(["diff", "HEAD", "--numstat", "-z", "--no-renames"])];
      if (diffs[0].code) diffs = await Promise.all([git(["diff", "--cached", "--numstat", "-z", "--no-renames"]), git(["diff", "--numstat", "-z", "--no-renames"])]);
      for (const diff of diffs) if (!diff.code) for (const row of diff.stdout.split("\0")) { const [a, d] = row.split("\t"); value.add += Number(a) || 0; value.del += Number(d) || 0; }
      const duration = Date.now() - began;
      this.records.set(key, { value, pollAt: Date.now() + Math.max(10000, Math.min(60000, duration * 5)) });
    } catch { /* Keep the last confirmed metadata; retry on the next bounded poll. */ }
  }
  watch(directory, common, cx) {
    if (this.watches.has(directory)) return;
    let pending = watchFolder(directory); this.watches.set(directory, pending);
    cx.spawn(async cx => {
      try {
        while (this.watches.get(directory) === pending) {
          const changes = await pending;
          if (this.watches.get(directory) !== pending) return;
          if (changes.length) for (const record of this.records.values()) if (record.value?.common === common) record.pollAt = Math.min(record.pollAt, Date.now() + 500);
          pending = watchFolder(directory); this.watches.set(directory, pending);
        }
      } catch { this.watches.delete(directory); }
    });
  }
  close() { for (const pending of this.watches.values()) pending.cancel(); this.watches.clear(); }
}
