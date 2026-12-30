// Map editor. It edits data in the browser; Python does all reading and checking.
type Space = { name: string; kind: string; coasts: string[]; noconvoy: boolean };
type Link = [from: string, to: string, mark: string, bridge: boolean];

let spaces: Space[] = [];
let links: Link[] = [];
const places: Record<string, { x: number; y: number }> = {}; // dot positions (not saved)
const $ = <T extends Element = HTMLInputElement>(id: string) => document.getElementById(id) as unknown as T;
const base = (end: string) => end.split("/")[0];

// Turn the data back into .map text.
function toText(): string {
  const s = spaces.map(p => [p.name, p.kind, p.coasts.length ? "coasts=" + p.coasts.join(",") : "",
    p.noconvoy ? "noconvoy" : ""].join(" ").trim());
  const ends = [...new Set(links.map(l => l[0]))];
  const c = ends.map(e => e + ": " + links.filter(l => l[0] === e)
    .map(l => `${l[1]}(${l[2]}${l[3] ? ",bridge" : ""})`).join(" "));
  return ["[spaces]", ...s, "", "[connections]", ...c, ""].join("\n");
}

const ask = async (text: string) => (await fetch("/check", { method: "POST", body: text })).json();

// Redraw the menus, neighbor list, graph and error messages.
async function refresh() {
  const ends = spaces.flatMap(p => [p.name, ...p.coasts.map(c => `${p.name}/${c}`)]);
  for (const id of ["from", "to"]) {
    const menu = $<HTMLSelectElement>(id), old = menu.value;
    menu.replaceChildren(...ends.map(e => new Option(e)));
    if (ends.includes(old)) menu.value = old;
  }
  drawList();
  drawGraph();
  const r = await ask(toText());
  $("messages").textContent = [...r.errors.map((e: string) => "ERROR: " + e.replace(/^line \d+: /, "")),
    ...r.warnings].join("\n") || "No errors (drawability not checked yet)";
}

function drawList() {
  const from = $<HTMLSelectElement>("from").value;
  $<HTMLDivElement>("list").replaceChildren(...links.filter(l => l[0] === from).map(link => {
    const button = document.createElement("button");
    button.textContent = `✕ ${link[1]} (${link[2]}${link[3] ? ", bridge" : ""})`;
    button.onclick = () => { links = links.filter(l => l !== link); refresh(); };
    return button;
  }));
}

function shape(tag: string, attributes: Record<string, string | number>) {
  const e = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(attributes)) e.setAttribute(k, String(v));
  $<SVGSVGElement>("graph").append(e);
  return e;
}

// A diagram of the connections. Red = only listed from one end. Dashed = bridge.
function drawGraph() {
  $<SVGSVGElement>("graph").replaceChildren();
  spaces.forEach((p, i) => places[p.name] ??= {
    x: 300 + 240 * Math.cos(i * 2.4), y: 300 + 240 * Math.sin(i * 2.4) });
  for (const [a, b, mark, bridge] of links) {
    const p = places[base(a)], q = places[base(b)];
    if (!p || !q) continue;
    const both = links.some(l => l[0] === b && l[1] === a && l[2] === mark && l[3] === bridge);
    shape("line", { x1: p.x, y1: p.y, x2: q.x, y2: q.y, "stroke-width": 2,
      stroke: !both ? "red" : mark === "water" ? "steelblue" : mark === "coast" ? "seagreen" : "sienna",
      "stroke-dasharray": bridge ? "6" : "none" });
  }
  for (const s of spaces) {
    const p = places[s.name];
    const dot = shape("circle", { cx: p.x, cy: p.y, r: 20, stroke: "black",
      fill: s.kind === "sea" ? "lightblue" : s.kind === "island" ? "khaki" : "wheat" }) as SVGElement;
    shape("text", { x: p.x, y: p.y + 4, "text-anchor": "middle", "pointer-events": "none" }).textContent = s.name;
    dot.onpointerdown = () => {
      const svg = $<SVGSVGElement>("graph");
      svg.onpointermove = e => {
        const at = new DOMPoint(e.clientX, e.clientY).matrixTransform(svg.getScreenCTM()!.inverse());
        places[s.name] = { x: at.x, y: at.y };
        drawGraph();
      };
      window.onpointerup = () => { svg.onpointermove = null; };
      $<HTMLSelectElement>("from").value = s.name;
      $("name").value = s.name; $("kind").value = s.kind;
      $("coasts").value = s.coasts.join(","); $("noconvoy").checked = s.noconvoy;
      drawList();
    };
  }
}

$("addSpace").onclick = () => {
  const name = $("name").value.trim().toUpperCase();
  if (!/^[A-Z0-9_]+$/.test(name)) return alert("Use letters, digits and _ only.");
  const space = { name, kind: $("kind").value, noconvoy: $("noconvoy").checked,
    coasts: $("coasts").value.toLowerCase().split(",").map(c => c.trim()).filter(Boolean) };
  const i = spaces.findIndex(s => s.name === name);
  if (i < 0) spaces.push(space); else spaces[i] = space;
  refresh();
};
$("delSpace").onclick = () => {
  const name = $("name").value.trim().toUpperCase();
  if (!confirm(`Delete ${name} and its connections?`)) return;
  spaces = spaces.filter(s => s.name !== name);
  links = links.filter(l => base(l[0]) !== name && base(l[1]) !== name);
  refresh();
};
$("addLink").onclick = () => {
  const from = $("from").value, to = $("to").value;
  if (!from || !to) return;
  links = links.filter(l => !(l[0] === from && l[1] === to)); // re-adding replaces
  links.push([from, to, $("mark").value, $("bridge").checked]);
  refresh();
};
$("from").onchange = drawList;
$("open").onchange = async () => {
  const file = $("open").files?.[0];
  if (!file) return;
  const r = await ask(await file.text());
  // Refuse files with unreadable lines, so saving cannot silently drop them.
  const unread = [...r.errors, ...r.warnings].filter((m: string) => m.startsWith("line "));
  if (unread.length) return alert("Fix these in a text editor first:\n" + unread.join("\n"));
  spaces = r.spaces; links = r.links;
  refresh();
};
$("save").onclick = () => {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([toText()], { type: "text/plain" }));
  a.download = "mymap.map";
  a.click();
};
refresh();
