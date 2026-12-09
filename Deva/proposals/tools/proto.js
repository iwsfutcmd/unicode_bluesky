// JavaScript port of proto.py's conversion (Unicode → proposal units → Unicode).
// Inlined into the options page by build_viz.py; checked against proto.py by
// `node proto.js --check < corpus` (see the Makefile).
const P = (() => {
  const REPH = "\u{F0D00}", RAKAR = "\u{F0D01}", EYELASH = "\u{F0D02}", VIRAMA = "\u{F0D03}", CONJOINER = "\u{F0D04}", HALFREQ = "\u{F0D05}";
  const NAMES = {[REPH]: "REPH", [RAKAR]: "RAKAR", [EYELASH]: "EYELASH", [VIRAMA]: "VIRAMA", [CONJOINER]: "CONJOINER", [HALFREQ]: "HALFREQ"};
  const RA = "\u0930", RRA = "\u0931", NUKTA = "\u093C", VIR = "\u094D", ZWJ = "\u200D", ZWNJ = "\u200C";
  const VOCALIC_R = "\u090B\u0960";
  const isCons = c => !!c && ((c >= "\u0915" && c <= "\u0939") || (c >= "\u0958" && c <= "\u095F") || (c >= "\u0978" && c <= "\u097F"));

  // Returns the units; with spans=true, [{u, src}] where src is the input text each unit came from.
  function toModel(text, spans = false) {
    const s = [...text.normalize("NFC")];
    const out = [], src = [];
    const push = (u, k) => { out.push(u); src.push(s.slice(i, i + k).join("")); i += k; };
    let i = 0, inCluster = false;
    while (i < s.length) {
      const c = s[i], nxt = s[i + 1] || "", nxt2 = s[i + 2] || "";
      const prevJoin = out[out.length - 1] === CONJOINER;
      if (c === RRA && nxt === VIR && !prevJoin) { push(EYELASH, 2); inCluster = true; continue; }  // ऱ् is eyelash ra
      if (c === RA && nxt === ZWJ && nxt2 === VIR && !prevJoin) { push(EYELASH, 3); inCluster = true; continue; }  // so is र‍्
      if (c === RA && nxt === VIR && !prevJoin) {
        if (nxt2 === ZWJ) { push(EYELASH, 3); inCluster = true; continue; }
        if (isCons(nxt2) || (nxt2 && VOCALIC_R.includes(nxt2))) { push(REPH, 2); inCluster = false; continue; }
      }
      if (c === VIR) {
        if (nxt === RA && inCluster) { push(RAKAR, 2); continue; }
        if (nxt === ZWNJ) { push(VIRAMA, 2); inCluster = false; continue; }
        if (nxt === ZWJ) {  // क्‍ष: half form requested; before a full ra the ZWJ is absorbed
          push(CONJOINER, 1);
          if (nxt2 === RA) { src[src.length - 1] += ZWJ; i += 1; } else push(HALFREQ, 1);
          continue;
        }
        if (isCons(nxt)) { push(CONJOINER, 1); continue; }
        push(VIRAMA, 1); inCluster = false; continue;
      }
      if (c === ZWJ || c === ZWNJ) { if (src.length) src[src.length - 1] += c; i += 1; continue; }  // requested nothing: dropped
      push(c, 1);
      inCluster = isCons(c) || (c === NUKTA && inCluster) || c === EYELASH;
    }
    return spans ? out.map((u, k) => ({u, src: src[k]})) : out;
  }

  function toUnicode(units) {
    let out = "";
    units.forEach((c, j) => {
      const nxt = units[j + 1] || "";
      if (c === REPH) out += RA + VIR;
      else if (c === RAKAR) out += VIR + RA;
      else if (c === EYELASH) out += RA + VIR + ZWJ;
      else if (c === VIRAMA) out += VIR + (isCons(nxt) || nxt === RA ? ZWNJ : "");
      else if (c === HALFREQ) out += ZWJ;
      else if (c === CONJOINER) out += VIR + (nxt === RA ? ZWJ : "");
      else out += c;
    });
    return out.normalize("NFC");
  }

  return {REPH, RAKAR, EYELASH, VIRAMA, CONJOINER, HALFREQ, NAMES, RA, VIR, ZWJ, ZWNJ, NUKTA, isCons, toModel, toUnicode,
          show: u => u.map(c => NAMES[c] || c).join(" ")};
})();

if (typeof module !== "undefined" && require.main === module) {
  // --check: read lines "text\tpython units" and compare
  const lines = require("fs").readFileSync(0, "utf8").split("\n").filter(Boolean);
  let bad = 0;
  for (const l of lines) {
    const [t, want] = l.split("\t");
    const got = P.show(P.toModel(t));
    if (got !== want) { bad++; if (bad < 10) console.log("MISMATCH", JSON.stringify(t), got, "|", want); }
  }
  console.log(`${lines.length - bad}/${lines.length} agree with proto.py`);
  process.exit(bad ? 1 : 0);
}
