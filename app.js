"use strict";

const MacroReceipt = (() => {
  const cutoff = 900;
  const objectiveNames = { dragon: "dragon", herald: "Rift Herald", tower: "turret", grubs: "Void Grubs" };
  const noPick = "Unrecorded pick";
  const textValue = value => typeof value === "string" && value.trim().length > 0;
  const gameClock = seconds => Math.floor(seconds / 60) + ":" + String(seconds % 60).padStart(2, "0");

  const eventTime = event => event.milliseconds ?? event.seconds * 1000;

  function validate(data) {
    if (data?.schemaVersion !== 1 || !textValue(data.source?.label) ||
        !Array.isArray(data.matches) || !data.matches.length || data.matches.length > 10000) {
      throw new Error("Expected a version 1 scouting file with a source label and 1–10,000 games.");
    }
    const objectives = data.source.objectives;
    if (!Array.isArray(objectives) || !objectives.length || new Set(objectives).size !== objectives.length ||
        objectives.some(key => !Object.hasOwn(objectiveNames, key))) {
      throw new Error("Declare the objective types covered by this source.");
    }
    const ids = new Set();
    for (const match of data.matches) {
      if (!textValue(match?.id) || ids.has(match.id) || !Array.isArray(match.teams) ||
          match.teams.length !== 2 || !match.teams.every(textValue) || match.teams[0] === match.teams[1] ||
          !Number.isInteger(match.observedUntil) || match.observedUntil < 0 || !Array.isArray(match.events)) {
        throw new Error("Each game needs a unique ID, two different teams, an observation time and an event list.");
      }
      ids.add(match.id);
      for (const event of match.events) {
        const subsecondValid = event?.milliseconds === undefined ||
          (Number.isSafeInteger(event.milliseconds) && Math.floor(event.milliseconds / 1000) === event.seconds);
        if (!subsecondValid || !objectives.includes(event?.objective) || !match.teams.includes(event.team) ||
            !Number.isInteger(event.seconds) || event.seconds < 0 || event.seconds > match.observedUntil) {
          throw new Error("An objective has an unknown type, team or timestamp.");
        }
      }
    }
    return data;
  }

  function jungle(match, team) {
    const name = match.picks?.[match.teams.indexOf(team)]?.jungle;
    return textValue(name) ? name : noPick;
  }

  function gamesFor(matches, team, side, pick) {
    return matches.filter(match => {
      const position = match.teams.indexOf(team);
      return position >= 0 && match.observedUntil >= cutoff &&
        (side === "all" || side === ["blue", "red"][position]) &&
        (pick === "all" || jungle(match, team) === pick);
    });
  }

  function summarize(matches, team, objective) {
    const rows = matches.map(match => {
      const first = match.events.filter(e => e.objective === objective && eventTime(e) <= cutoff * 1000)
        .sort((a, b) => eventTime(a) - eventTime(b))[0];
      return { match, first, outcome: first ? (first.team === team ? "secured" : "conceded") : "none" };
    });
    const won = rows.filter(row => row.outcome === "secured");
    const times = won.map(row => row.first.seconds).sort((a, b) => a - b);
    const n = times.length;
    const median = n ? Math.round((times[Math.floor((n - 1) / 2)] + times[Math.floor(n / 2)]) / 2) : null;
    return { rows, won: n, lost: rows.filter(row => row.outcome === "conceded").length,
      none: rows.filter(row => row.outcome === "none").length, total: matches.length, median,
      rate: matches.length ? Math.round(100 * n / matches.length) : null };
  }

  function mount(initial) {
    const byId = id => document.getElementById(id);
    const team = byId("team"), side = byId("side"), pick = byId("jungle");
    const insights = byId("insights"), brief = byId("brief"), receipts = byId("receipts");
    const status = byId("status");
    let data = validate(initial), selected = data.source.objectives[0], limit = 8, briefText = "";

    function el(tag, text, cls) {
      const node = document.createElement(tag);
      if (text !== undefined) node.textContent = text;
      if (cls) node.className = cls;
      return node;
    }
    function option(value, label) { return new Option(label, value); }

    function loadTeams() {
      const names = [...new Set(data.matches.flatMap(m => m.teams))].sort();
      team.replaceChildren(...names.map(name => option(name, name)));
      const initialTeam = names.find(name => /^cloud\s*9$/i.test(name)) || names[0];
      team.value = initialTeam;
      side.value = "all";
      selected = data.source.objectives[0];
      byId("source").textContent = [data.source.label, data.source.description].filter(textValue).join(" · ");
      if (textValue(data.source.url) && /^https:\/\//i.test(data.source.url)) {
        const a = el("a", "View source");
        a.href = data.source.url;
        a.target = "_blank";
        a.rel = "noopener noreferrer";
        byId("source").append(" ", a);
      }
      loadPicks();
    }

    function loadPicks() {
      const previous = pick.value;
      const options = [...new Set(gamesFor(data.matches, team.value, side.value, "all").map(m => jungle(m, team.value)))].sort();
      pick.replaceChildren(option("all", "All jungle picks"), ...options.map(name => option(name, name)));
      pick.value = options.includes(previous) ? previous : "all";
      limit = 8;
      render();
    }
    function render() {
      const games = gamesFor(data.matches, team.value, side.value, pick.value);
      const name = objectiveNames[selected], stat = summarize(games, team.value, selected);
      const scope = [team.value, side.value === "all" ? "both sides" : side.value + " side",
        pick.value === "all" ? "all jungle picks" : pick.value + " jungle"].join(" · ");
      byId("context").textContent = data.source.label + " · " + games.length + (games.length === 1 ? " game" : " games") + " through 15:00";
      insights.replaceChildren();
      for (const key of data.source.objectives) {
        const result = key === selected ? stat : summarize(games, team.value, key);
        const card = el("button", undefined, "insight");
        card.type = "button";
        card.setAttribute("aria-pressed", String(key === selected));
        card.append(el("span", "First " + objectiveNames[key], "insight-title"),
          el("strong", result.rate === null ? "—" : result.rate + "%", "insight-stat"),
          el("span", result.won + " of " + result.total + " games by 15:00", "insight-detail"));
        card.addEventListener("click", () => {
          selected = key; limit = 8; render();
          insights.querySelector('[aria-pressed="true"]').focus({preventScroll:true});
        });
        insights.append(card);
      }
      const title = team.value + " · First " + name;
      let headline, detail, action;
      if (!stat.total) {
        headline = "No games match this filter.";
        detail = "Widen the side or jungle pick, or import a file with full 15-minute coverage.";
        action = "";
      } else {
        headline = team.value + " secured the first " + name + " by 15:00 in " + stat.won + " of " + stat.total + " games.";
        detail = stat.lost + " went to the opponent; " + stat.none + " had no recorded take by 15:00.";
        if (stat.median !== null) detail += " Median take when secured: " + gameClock(stat.median) + ".";
        if (stat.total < 5) action = "Prep question: this filter has fewer than five games. Broaden the sample before drawing up a plan.";
        else if (stat.won > stat.total / 2) action = "Prep question: which lane had priority before their first " + name + "? Compare a secured game with an exception.";
        else if (stat.lost > stat.total / 2) action = "Prep question: when they conceded first " + name + ", what did they take elsewhere? Check a replay before rehearsing the trade.";
        else action = "Prep question: what separates games where they contested first " + name + " from games where they waited? Review both openings.";
      }
      let comparison = "";
      if (pick.value !== "all" && stat.total) {
        const reference = summarize(gamesFor(data.matches, team.value, side.value, "all"), team.value, selected);
        comparison = "All jungle picks on the same side filter: " + reference.won + "/" +
          reference.total + " (" + reference.rate + "%).";
      }
      brief.replaceChildren(el("h3", title), el("p", headline), el("p", detail));
      if (comparison) brief.append(el("p", comparison));
      if (action) brief.append(el("p", action));
      const examples = ["conceded", "none", "secured"].map(outcome => stat.rows.find(row => row.outcome === outcome))
        .filter(Boolean).map(row => row.match.id + " · " + (row.first
          ? gameClock(row.first.seconds) + " " + row.first.team + " took first " + name
          : "no recorded take by 15:00"));
      briefText = [data.source.label, scope, headline, detail, comparison, action, ...examples].filter(Boolean).join("\n");
      byId("copy").disabled = !stat.total;
      renderRows(stat.rows, name);
    }

    function renderRows(rows, objective) {
      const rank = { conceded: 0, none: 1, secured: 2 };
      const ordered = [...rows].sort((a, b) => rank[a.outcome] - rank[b.outcome] || a.match.id.localeCompare(b.match.id));
      receipts.replaceChildren();
      if (!ordered.length) { receipts.append(el("p", "No eligible games for these filters.")); return; }
      receipts.append(el("p", "Exceptions appear first. Showing " + Math.min(limit, rows.length) + " of " + rows.length + " games.", "section-help"));
      for (const { match, first, outcome } of ordered.slice(0, limit)) {
        const i = match.teams.indexOf(team.value);
        const article = el("article", undefined, "receipt");
        const badge = {secured:"Secured",conceded:"Conceded",none:"No take by 15:00"}[outcome];
        const info = [i === 0 ? "Blue side" : "Red side", jungle(match, team.value), match.id].join(" · ");
        article.append(el("h3", team.value + " vs " + match.teams[1-i], "receipt-title"),
          el("span", badge, "receipt-mark " + outcome), el("div", info, "receipt-meta"),
          el("p", first ? gameClock(first.seconds) + " · " + first.team + " took first " + objective + "." :
            "Both teams observed through 15:00 without a recorded " + objective + " take.", "receipt-detail"));
        receipts.append(article);
      }
      if (ordered.length > limit) {
        const more = el("button", "Show more games");
        more.type = "button";
        more.addEventListener("click", () => { const previous = limit; limit += 8; renderRows(rows, objective);
          const next = receipts.querySelectorAll("article")[previous]; if (next) { next.tabIndex = -1; next.focus(); } });
        receipts.append(more);
      }
    }

    team.addEventListener("change", () => { pick.value = "all"; loadPicks(); });
    side.addEventListener("change", loadPicks);
    pick.addEventListener("change", () => { limit = 8; render(); });
    byId("copy").addEventListener("click", async () => {
      try { await navigator.clipboard.writeText(briefText); status.textContent = "Prep brief copied."; }
      catch { const copy = el("textarea"); copy.value = briefText; copy.setAttribute("aria-label","Copy this prep brief");
        status.replaceChildren("Select and copy this brief. ", copy); copy.focus(); copy.select(); }
    });
    byId("import").addEventListener("change", async event => {
      const file = event.target.files[0]; if (!file) return;
      try {
        if (file.size > 16 * 1024 * 1024) throw new Error("Choose a JSON file smaller than 16 MB.");
        const candidate = validate(JSON.parse(await file.text()));
        data = candidate; pick.value = "all"; loadTeams();
        status.textContent = "Loaded " + data.matches.length + " games locally from " + file.name + ".";
      } catch (error) { status.textContent = "Import failed. " + error.message; }
      finally { event.target.value = ""; }
    });
    loadTeams();
  }
  return { validate, gamesFor, summarize, mount, gameClock };
})();
if (typeof module !== "undefined" && module.exports) module.exports = MacroReceipt;
if (typeof document !== "undefined") MacroReceipt.mount(window.MACRO_DATA);
