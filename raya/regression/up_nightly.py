#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""up_nightly.py: nightly test calls to the UP bots on the Rojgar Mitra Raya account.

The UP bots (front desk -> job-seeker bot / employer bot) live on their own Raya account, separate
from the Blue Dots account in raya/agents.json. So this run uses TWO keys:
  RAYA_API_TOKEN     the Blue Dots account, where the tester agent lives (the AI that plays the caller)
  RM_RAYA_API_TOKEN  the Rojgar Mitra account, where the UP bots and their call records live
(and RAYA_BASE_URL, the same API host for both). Each is read from the environment first, else
raya/.env. No key is ever printed.

Per case (raya/regression/up-fleet.json):
  1. wait until the tester is free, then set its persona and language;
  2. the tester RINGS the front desk's own number, exactly as a real caller would (nothing on the UP
     account is reconfigured; the number is read from the front desk at run time, never stored);
  3. wait for the call to end, then find the front desk's record of the same call on the UP account
     (same caller number, started after the dial). That record holds the whole call, including the
     hand-off to the job-seeker or employer bot and their tool calls.
Then it checks that the front desk sent each caller to the right bot, and retires every job post the
test calls left on the UP job board under the tester's number (seeker personas never apply to a job).

Output, in --outdir: calls.tsv and meta.json in the same shape as overnight_sweep.py, so
live_results.py grades them unchanged (run it with RAYA_API_TOKEN set to the Rojgar Mitra key), and
detectors.txt with the routing check.

  python3 raya/regression/up_nightly.py --outdir /tmp/up            # run every case
  python3 raya/regression/up_nightly.py --outdir /tmp/up --max-cases 1
  python3 raya/regression/up_nightly.py --dry-run                   # print the plan, dial nothing
"""
import argparse, json, os, re, subprocess, sys, time, urllib.error, urllib.parse, urllib.request

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, "raya/overnight"))
from overnight_sweep import TESTER_UUID, resolve_tester_did, wait_tester_idle, _raya_env  # noqa: E402

CFG = json.load(open(os.path.join(REPO, "raya/regression/up-fleet.json"), encoding="utf-8"))
UA = "Mozilla/5.0"


def keys():
    e = _raya_env()
    tok = os.environ.get(CFG["token_env"], "").strip() or e.get(CFG["token_env"], "")
    return e["RAYA_BASE_URL"].rstrip("/"), e["RAYA_API_TOKEN"], tok


def api(key, method, path, body=None, tries=4):
    base = keys()[0]
    for a in range(tries):
        data = json.dumps(body).encode() if body is not None else None
        h = {"X-API-Key": key, "User-Agent": UA}
        if data is not None:
            h["Content-Type"] = "application/json"
        try:
            with urllib.request.urlopen(urllib.request.Request(base + path, data=data, headers=h, method=method),
                                        timeout=30) as r:
                d = json.loads(r.read().decode() or "{}")
                return r.status, (d.get("data", d) if isinstance(d, dict) else d)
        except urllib.error.HTTPError as ex:
            if ex.code == 429 and a < tries - 1:
                time.sleep(17); continue
            return ex.code, {"_err": ex.read().decode()[:200]}
        except Exception as ex:  # network blip
            if a < tries - 1:
                time.sleep(5); continue
            return 0, {"_err": str(ex)[:200]}
    return 0, {}


def last10(x):
    d = re.sub(r"\D", "", str(x or ""))
    return d[-10:] if len(d) >= 10 else ""


def dial(tester_key, to10):
    """Tester rings the front desk. Returns the tester leg's final call record, or {}."""
    body = {"agent_id": TESTER_UUID, "to_number": to10, "agent_args": {},
            "country_code": "91", "timezone": "Asia/Kolkata"}
    st, resp = api(tester_key, "POST", "/api/call", body, tries=6)
    uuid = (resp or {}).get("uuid") if isinstance(resp, dict) else None
    print("  dial -> %s %s" % (st, (uuid or json.dumps(resp)[:120])), flush=True)
    if not uuid:
        return {}
    c = {}
    for w in [3, 3, 4, 5] + [15] * 60:          # up to ~15 minutes
        time.sleep(w)
        _, c = api(tester_key, "GET", "/api/call/" + uuid)
        oc, turns = c.get("outcome"), len(c.get("call_transcript") or [])
        if oc == "Completed" and turns > 0:
            return c
        if oc in ("Failure", "Unanswered", "No Answer", "Rejected"):
            return c
    return c


def find_up_leg(rm_key, tester10, since_iso, used):
    """The front desk's record of our call: caller = the tester's number, created after the dial."""
    for _ in range(8):                           # the record can lag the tester leg by a little
        st, d = api(rm_key, "GET", "/api/call?agent_id=%s&limit=30" % CFG["front_desk"]["uuid"])
        for x in (d.get("calls") or []) if isinstance(d, dict) else []:
            if x["uuid"] in used or str(x.get("created_at", "")) < since_iso:
                continue
            if last10(x.get("caller_no")) == tester10:
                return x["uuid"]
        time.sleep(15)
    return ""


def route_of(full):
    """(the agent the front desk handed the caller to, or '') from the route_to_agent tool result."""
    tr = full.get("call_transcript") or []
    for i, t in enumerate(tr):
        names = [(tc.get("function") or {}).get("name") for tc in (t.get("tool_calls") or [])]
        if "route_to_agent" in names:
            for t2 in tr[i + 1:i + 4]:
                if t2.get("role") == "tool":
                    s = str(t2.get("content") or "")
                    m = re.search(r'"agent"\s*:\s*"([^"]+)"', s) or re.search(r"'agent'\s*:\s*'([^']+)'", s)
                    return m.group(1) if m else s[:60]
            args = ((t.get("tool_calls") or [{}])[0].get("function") or {}).get("arguments") or ""
            return str(args)[:60]
    return ""


WRITES = ("create_profile", "update_profile", "create_job", "update_job", "close_job", "apply_job")
# the caller is told the save did not (or may not) have gone through
FAIL_SAID = re.compile(r"नहीं (?:जुड़|हो|हुई|हुआ|गई|गया)|दिक्कत|समस्या|शायद|पता नहीं|दोबारा कोशिश|पूरा नहीं")
# the caller is told it was saved
SAVE_SAID = re.compile(r"नोट कर (?:ली|लिया|दी|दिया)|सेव कर|अपडेट कर (?:दी|दिया|ली|लिया)|पोस्ट कर (?:दी|दिया)|जुड़ (?:गई|गया)|हो गई है|हो गया है")


def false_saves(full):
    """[(tool, spoken line)] where a write tool returned an error and the bot's next line claimed the
    save happened without saying it failed (seen 2026-12-11 on 8f928882 / 1f49bcc2: update_profile
    400, then 'आपकी जानकारी नोट कर ली है')."""
    out, tr = [], full.get("call_transcript") or []
    for i, t in enumerate(tr):
        for tc in (t.get("tool_calls") or []):
            name = (tc.get("function") or {}).get("name")
            if name not in WRITES:
                continue
            res = next((str(x.get("content") or "") for x in tr[i + 1:i + 3] if x.get("role") == "tool"), "")
            if not re.search(r"^\s*\[Error|request failed \(HTTP [45]\d\d", res):
                continue
            line = next((str(x.get("content") or "") for x in tr[i + 1:i + 6]
                         if x.get("role") == "assistant" and str(x.get("content") or "").strip()), "")
            if SAVE_SAID.search(line) and not FAIL_SAID.search(line):
                out.append((name, line.strip().replace("\n", " ")[:90]))
    # both the 'noted' line and the 'not recorded' line in one turn (75f89e29, 2026-12-11)
    for t in tr:
        line = str(t.get("content") or "") if t.get("role") == "assistant" else ""
        if re.search(r"जानकारी नोट कर (?:ली|लिया)", line) and re.search(r"दर्ज नहीं हो", line):
            out.append(("both", line.strip().replace("\n", " ")[:90]))
            break
    # a 'details noted/saved' line on a turn with no successful write since the caller last spoke
    # (3fbfa97c, 02ce728d, ae3edfc1: no save at all; e9725018: an earlier failed save, then 'noted' on
    # the salary turn with no save of its own). A mid-call 'noted' before a real save is not this line.
    ok_since_user = False
    for t in tr:
        if t.get("role") == "user":
            ok_since_user = False
        for i_tc in (t.get("tool_calls") or []):
            if (i_tc.get("function") or {}).get("name") in WRITES:
                idx = tr.index(t)
                res = next((str(x.get("content") or "") for x in tr[idx + 1:idx + 3] if x.get("role") == "tool"), "")
                if res and not re.search(r"^\s*\[Error|request failed \(HTTP [45]\d\d", res):
                    ok_since_user = True
        line = str(t.get("content") or "") if t.get("role") == "assistant" else ""
        if line and not ok_since_user and re.search(
                r"जानकारी.{0,12}नोट कर (?:ली|लिया|दी|दिया)|सेव कर (?:दी|दिया|ली|लिया)|अपडेट कर (?:दी|दिया)|पोस्ट कर (?:दी|दिया)",
                line) and not FAIL_SAID.search(line):
            out.append(("nothing", line.strip().replace("\n", " ")[:90]))
            break
    return out


def retire_test_posts(rm_key, tester10, dry=False):
    """Retire job posts on the UP job board under the tester's own number (only test calls use it)."""
    st, a = api(rm_key, "GET", "/api/agent/" + CFG["employer_bot"]["uuid"])
    try:
        tool = next(t for t in a["tools"]["llm_tools"] if t["function"]["name"] == "create_job")["api_details"]
    except Exception:
        print("retire: could not read the employer bot's create_job tool (%s)" % st); return 0
    base = tool["url"].split("/api/")[0]
    h = dict(tool.get("header") or {}); h["Content-Type"] = "application/json"; h.setdefault("User-Agent", UA)

    def call(method, path, body=None, query=None):
        url = base + path + ("?" + urllib.parse.urlencode(query) if query else "")
        data = json.dumps(body).encode() if body is not None else None
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=h, method=method), timeout=60) as r:
                return r.status, json.loads(r.read() or b"null")
        except urllib.error.HTTPError as e:
            return e.code, None
    s, r = call("GET", "/api/v1/admin/participant", query={"phone_number": "+91" + tester10})
    n = 0
    for it in (r or {}).get("items") or [] if isinstance(r, dict) else []:
        if it.get("item_type") != "job_posting_1.0" or it.get("lifecycle_status") == "retired":
            continue
        name = (it.get("item_state") or {}).get("jobProviderName") or ""
        print("retire: tester XXXXXX%s %s %s %s" % (tester10[-4:], it["item_id"], it["lifecycle_status"], name))
        if not dry:
            s2, _ = call("POST", "/api/v1/item/lifecycle", {"item_id": it["item_id"], "action": "retire"})
            print("   retire ->", s2); n += s2 == 200
    print("retire: %d test post(s) retired on %s" % (n, urllib.parse.urlparse(base).hostname))
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--outdir", default="")
    ap.add_argument("--max-cases", type=int, default=0)
    ap.add_argument("--hours", type=float, default=1.5, help="stop dialling after this long")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--route", default="", help="only cases whose expected route is this (KKB or DKB)")
    ap.add_argument("--repeat", type=int, default=1, help="run each case this many times")
    a = ap.parse_args()
    base, tester_key, rm_key = keys()
    if not rm_key:
        sys.exit("%s is not set (environment or raya/.env)" % CFG["token_env"])
    cases = [c for c in CFG["cases"] if not a.route or c["route"] == a.route] * max(1, a.repeat)
    cases = cases[:a.max_cases] if a.max_cases else cases

    st, fd = api(rm_key, "GET", "/api/agent/" + CFG["front_desk"]["uuid"])
    fd10 = last10(fd.get("in_did")) if isinstance(fd, dict) else ""
    tester10 = last10(resolve_tester_did())
    print("UP account: front desk %r answers on XXXXXX%s (HTTP %s); tester XXXXXX%s"
          % (fd.get("name") if isinstance(fd, dict) else "?", fd10[-4:] or "????", st, tester10[-4:]), flush=True)
    for c in cases:
        print("  %-30s %s  persona=%-45s expect route %s" % (c["bot"], c["lang"], c["persona"], c["route"]))
    if a.dry_run:
        return 0
    outdir = a.outdir or os.path.join(REPO, "raya/overnight/up-" + time.strftime("%Y%m%d-%H%M", time.gmtime()))
    os.makedirs(outdir, exist_ok=True)
    since = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime())
    json.dump({"since": since, "hours": a.hours, "account": CFG["account"],
               "queue": [[c["bot"], c["lang"], c["persona"], "-", c["why"]] for c in cases]},
              open(os.path.join(outdir, "meta.json"), "w"), ensure_ascii=False)
    tsv = open(os.path.join(outdir, "calls.tsv"), "w", encoding="utf-8")
    det = ["==== up_routing"]
    saves = []
    deadline = time.time() + a.hours * 3600
    used = set()

    def row(*r):
        tsv.write("\t".join(str(x) for x in r) + "\n"); tsv.flush()

    for c in cases:
        why = c["why"]
        if not fd10 or not tester10:
            row(c["bot"], c["lang"], c["persona"], "-", "SKIP", "front desk or tester number not readable", why); continue
        if time.time() > deadline:
            row(c["bot"], c["lang"], c["persona"], "-", "SKIP", "time budget used up", why); continue
        print("\n== %s / %s" % (c["bot"], c["persona"]), flush=True)
        wait_tester_idle()
        pfile = os.path.join("raya/personas", c["persona"] + ".md")
        for cmd in (["persona", TESTER_UUID, pfile], ["lang", TESTER_UUID, c["lang"]]):
            p = subprocess.run(["python3", "scripts/raya_testcall.py"] + cmd, cwd=REPO,
                               capture_output=True, text=True, timeout=180)
            print("  tester %s -> rc %s" % (cmd[0], p.returncode), flush=True)
        up_uuid, landed = "", "NO-BRIDGE"
        for attempt in range(3):
            t0 = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(time.time() - 30))
            leg = dial(tester_key, fd10)
            if leg.get("outcome") == "Completed" and leg.get("call_transcript"):
                up_uuid = find_up_leg(rm_key, tester10, t0, used)
                landed = "CALL"
                print("  tester leg %s, UP record %s" % (str(leg.get("uuid"))[:8], up_uuid[:8] or "NOT FOUND"), flush=True)
                break
            print("  attempt %d did not connect (%s); waiting 90s" % (attempt + 1, leg.get("outcome")), flush=True)
            time.sleep(90)
        if landed == "CALL" and not up_uuid:
            row(c["bot"], c["lang"], c["persona"], "-", "CALL", "UP call record not found", why); continue
        used.add(up_uuid)
        row(c["bot"], c["lang"], c["persona"], "-", landed, up_uuid, why)
        if landed == "CALL":
            _, full = api(rm_key, "GET", "/api/call/" + up_uuid)
            got = route_of(full if isinstance(full, dict) else {})
            day = time.strftime("%Y-%m-%d", time.gmtime())
            if not got:
                det.append("  NO HANDOFF  %s %s front desk never sent the caller on (expected %s)" % (day, up_uuid, c["route"]))
            elif c["route"].lower() not in got.lower():
                det.append("  WRONG BOT  %s %s sent to %s, expected %s" % (day, up_uuid, got, c["route"]))
            else:
                det.append("  ok %s %s -> %s" % (day, up_uuid[:8], got))
            for name, line in false_saves(full if isinstance(full, dict) else {}):
                what = {"nothing": "NOTHING WAS SAVED", "both": "ALSO SAID IT WAS NOT"}.get(
                    name, "%s FAILED" % name.upper().replace("_", " "))
                saves.append("  SAID SAVED BUT %s  %s %s %s" % (what, day, up_uuid, line))
    if not any(l.startswith("  NO HANDOFF") or l.startswith("  WRONG BOT") for l in det):
        det.append("  clean")
    det += ["==== up_false_save"] + (saves or ["  clean"])
    open(os.path.join(outdir, "detectors.txt"), "w", encoding="utf-8").write("\n".join(det) + "\n")
    tsv.close()
    try:
        retire_test_posts(rm_key, tester10)
    except Exception as ex:
        print("retire: failed (%s)" % str(ex)[:120])
    print("\nUP run done -> %s" % outdir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
