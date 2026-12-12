
/* governed-ai-workflow-hub browser engine. Mirrors hub/*.py; tests/test_js_parity.py
   runs this file under Node against the same fixtures so the demo and the CLI agree. */
(function (root) {
  "use strict";
  var SCOPE_VERBS = ["led", "lead", "built", "build", "managed", "manage", "founded", "created",
    "launched", "designed", "trained", "mentored", "owned", "grew", "doubled", "launch",
    "architected", "headed", "ran"];
  var CRED = /\b(certified|certification|certificate|licen[cs]ed?|license|associate|accredited|credential|MBA|CFA|PMP|CPA|level\s+[1-3I]+)\b/i;
  var NUM = /(\$)?(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s?(%|percent|[kKmMbB]\b|million|billion|thousand)?(\+)?/g;
  var MULT = { k: 1e3, thousand: 1e3, m: 1e6, million: 1e6, b: 1e9, billion: 1e9 };
  var STOP = {};
  ("a an and are as at be by for from has have in into is it its of on or our over per than that the their " +
   "this to was were with within across about after before more most new one two all any each every")
    .split(" ").forEach(function (w) { STOP[w] = 1; });

  function extractNumbers(text) {
    var out = [], m;
    NUM.lastIndex = 0;
    while ((m = NUM.exec(text)) !== null) {
      var prev = m.index > 0 ? text.charAt(m.index - 1) : "";
      if (/[\w.]/.test(prev)) continue;
      var value = parseFloat(m[2].replace(/,/g, "")), unit = "";
      if (m[3]) {
        var s = m[3].toLowerCase();
        if (s === "%" || s === "percent") unit = "%";
        else if (MULT[s]) value *= MULT[s];
      }
      if (m[1]) unit = "$";
      out.push({ raw: m[0].trim(), key: (Math.round(value * 1e6) / 1e6) + "|" + unit });
    }
    return out;
  }
  function contentWords(text) {
    var set = {}, ws = text.toLowerCase().match(/[a-z][a-z'\-]+/g) || [];
    ws.forEach(function (w) { w = w.replace(/^['-]+|['-]+$/g, ""); if (!STOP[w] && w.length > 2) set[w] = 1; });
    return set;
  }
  function overlap(a, b) { var n = 0; for (var k in a) if (b[k]) n++; return n; }
  function scopeVerbs(text) {
    var l = text.toLowerCase();
    return SCOPE_VERBS.filter(function (v) { return new RegExp("\\b" + v + "\\b").test(l); });
  }
  function extractClaims(doc) {
    var claims = [];
    doc.split(/\r?\n/).forEach(function (line, i) {
      if (/^\s*(#|$|---|\|?\s*-{3,})/.test(line) || /@|https?:\/\/|\(\d{3}\)|\bphone\b|\bemail\b/i.test(line)) return;
      var bullet = /^\s*[-*\u2022]\s+/.test(line);
      var text = line.replace(/^\s*[-*\u2022]\s*/, "").trim();
      if (!text) return;
      var nums = extractNumbers(text), verbs = scopeVerbs(text), cred = CRED.test(text);
      if (bullet || nums.length || verbs.length || cred)
        claims.push({ line: i + 1, text: text, numbers: nums, verbs: verbs, cred: cred });
    });
    return claims;
  }
  function esc(s) { return s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"); }

  function checkDocument(doc, book) {
    var facts = book.facts.map(function (f) {
      return { id: f.id, text: f.text, words: contentWords(f.text),
               nums: extractNumbers(f.text).map(function (n) { return n.key; }) };
    });
    var findings = [];
    extractClaims(doc).forEach(function (c) {
      var out = [], lower = c.text.toLowerCase(), cw = contentWords(c.text), corrected = {};
      function fail(rule, detail, fix) { out.push({ line: c.line, claim: c.text, status: "fail", rule: rule, detail: detail, fix: fix, cites: [] }); }
      (book.never_say || []).forEach(function (r) {
        if (lower.indexOf(r.phrase.toLowerCase()) >= 0) fail("never_say", "'" + r.phrase + "' is on the never-say list.", r.fix || "Remove it.");
      });
      (book.corrections || []).forEach(function (k) {
        if (new RegExp("(?<![\\w.])" + esc(k.wrong) + "(?![\\w])").test(c.text)) {
          fail("correction", "Correction " + k.id + " (" + (k.date || "") + ") replaced '" + k.wrong + "' with '" + k.right + "'.",
               "Change '" + k.wrong + "' to '" + k.right + "'.");
          extractNumbers(k.wrong).forEach(function (n) { corrected[n.key] = 1; });
        }
      });
      var ranked = facts.map(function (f) { return [overlap(cw, f.words), f]; })
        .filter(function (s) { return s[0] > 0; })
        .sort(function (a, b) { return b[0] - a[0]; })
        .map(function (s) { return s[1]; });
      var cites = [];
      c.numbers.forEach(function (n) {
        if (corrected[n.key]) return;
        var holders = facts.filter(function (f) { return f.nums.indexOf(n.key) >= 0; });
        if (!holders.length) {
          fail("number", "'" + n.raw + "' does not appear in the source of truth.",
               "Use the sourced figure or drop the number. Closest fact: \"" + (ranked[0] ? ranked[0].text : "no related fact") + "\"");
        } else {
          var pick = ranked.filter(function (f) { return holders.indexOf(f) >= 0; })[0] || holders[0];
          if (overlap(cw, pick.words) < 2)
            fail("number", "'" + n.raw + "' appears in the source of truth only in an unrelated fact (" + pick.id + ").",
                 "Use the figure in its sourced context, or drop the number.");
          else cites.push(pick.id);
        }
      });
      c.verbs.forEach(function (v) {
        var sup = ranked.filter(function (f) { return scopeVerbs(f.text).indexOf(v) >= 0 && overlap(cw, f.words) >= 2; });
        if (sup.length) cites.push(sup[0].id);
        else fail("scope", "Scope verb '" + v + "' is not supported by any fact about this work.",
          ranked[0] ? "Use the wording the source supports: \"" + ranked[0].text + "\" (" + ranked[0].id + ")"
                    : "Drop the line or add the fact to the source of truth first.");
      });
      if (c.cred && !(book.credentials || []).some(function (k) { return lower.indexOf(k.toLowerCase()) >= 0; }))
        fail("credential", "Credential language does not match any listed credential.",
             "Name the credential exactly as listed, or remove it. Listed: " + (book.credentials || []).join("; "));
      if (!out.length) {
        if (c.cred) cites.push("credentials");
        var uniq = cites.filter(function (x, i) { return cites.indexOf(x) === i; }).sort();
        if (!uniq.length && ranked[0] && overlap(cw, ranked[0].words) >= 2) uniq = [ranked[0].id];
        if (uniq.length) out.push({ line: c.line, claim: c.text, status: "verified", rule: "ok", detail: "Supported.", fix: "", cites: uniq });
        else fail("scope", "No fact in the source of truth relates to this claim.", "Drop the line or add the fact to the source of truth first.");
      }
      findings = findings.concat(out);
    });
    if (!findings.length)
      return { verdict: "NO CLAIMS", findings: [{ line: 0, claim: "(entire document)", status: "fail", rule: "no_claims",
        detail: "The document contains no checkable claims, so there is nothing to verify.",
        fix: "Add substantive claims that the source of truth can verify.", cites: [] }] };
    return { verdict: findings.some(function (f) { return f.status === "fail"; }) ? "FAIL" : "PASS", findings: findings };
  }

  /* ---- sanitizer ---- */
  function luhn(s) {
    var d = s.replace(/\D/g, ""); if (d.length < 13 || d.length > 19) return false;
    var t = 0; for (var i = 0; i < d.length; i++) { var n = +d.charAt(d.length - 1 - i); if (i % 2) { n *= 2; if (n > 9) n -= 9; } t += n; }
    return t % 10 === 0;
  }
  var RULES = [
    ["email", /[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/g, "[EMAIL]"],
    ["ssn", /\b\d{3}-\d{2}-\d{4}\b/g, "[SSN]"],
    ["ssn", /\b(?:SSN|social security(?: number)?)[:\s#]*(?:\d{3}[-\s]\d{2}[-\s]\d{4}|\d{9})\b/gi, "[SSN]"],
    ["card", /\b(?:\d[ -]?){12,18}\d\b/g, "[CARD]", luhn],
    ["dob", /\b(?:DOB|date of birth)[:\s]*(?:\d{1,2}\/\d{1,2}\/\d{2,4}|\d{4}-\d{2}-\d{2}|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},?\s+\d{4})\b/gi, "[DOB]"],
    ["loan_or_account", /\b((?:loan|account|acct)(?:\s+(?:number|no\.?|#))?(?:\s+is)?[:\s#]*)\d{6,}\b/gi, "[LOAN NUMBER]", null, true],
    ["phone", /(?:\+1[ .-]?)?\(?\b\d{3}\)?[ .-]\d{3}[ .-]\d{4}\b/g, "[PHONE]"],
    ["street_address", /\b\d{2,6}\s+(?:[A-Z][a-z]+\s){1,3}(?:St|Street|Dr|Drive|Rd|Road|Ave|Avenue|Ln|Lane|Blvd|Ct|Court|Way|Trl|Trail|Pkwy|Cir)\b\.?(?:,?\s+[A-Z][a-z]+(?:\s[A-Z][a-z]+)?,?\s+[A-Z]{2}\s+\d{5}(?:-\d{4})?\b)?/g, "[ADDRESS]"]
  ];
  function sanitize(text, names) {
    var counts = {};
    (names || []).slice().sort(function (a, b) { return b.length - a.length; }).forEach(function (n) {
      if (!n.trim()) return;
      text = text.replace(new RegExp("\\b" + esc(n) + "\\b", "gi"), function () { counts.name = (counts.name || 0) + 1; return "[NAME]"; });
    });
    RULES.forEach(function (r) {
      text = text.replace(r[1], function (m, g1) {
        if (r[3] && !r[3](m)) return m;
        counts[r[0]] = (counts[r[0]] || 0) + 1; return (r[4] ? g1 : "") + r[2];
      });
    });
    return { text: text, counts: counts };
  }

  /* ---- scorer + ROI ---- */
  var FACTORS = [["impact", 0.30, 1], ["reach", 0.20, 1], ["data", 0.20, 1], ["effort", 0.15, -1], ["risk", 0.15, -1]];
  function scoreUseCase(v) {
    var raw = 0; FACTORS.forEach(function (f) { raw += (f[2] > 0 ? v[f[0]] : 6 - v[f[0]]) * f[1]; });
    var s = Math.round(raw / 5 * 100), verdict;
    if (v.risk === 5) verdict = "Governance first";
    else if (v.data <= 2) verdict = "Fix the data first";
    else if (s >= 70) verdict = "Pilot now";
    else if (s >= 45) verdict = "Queue for next wave";
    else verdict = "Park it";
    return { score: s, verdict: verdict };
  }
  function roi(users, hours, rate, cost) {
    var hy = users * hours * 46, value = hy * rate;
    return { hours_per_year: hy, value: value, net: value - cost, multiple: cost ? value / cost : Infinity };
  }

  var api = { extractNumbers: extractNumbers, extractClaims: extractClaims, checkDocument: checkDocument,
              sanitize: sanitize, luhn: luhn, scoreUseCase: scoreUseCase, roi: roi };
  if (typeof module !== "undefined" && module.exports) module.exports = api; else root.Hub = api;
})(this);

