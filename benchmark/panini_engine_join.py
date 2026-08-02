"""
Panini Engine API wrapper -- v3.

I (Claude) cannot run this myself: api.paniniengine.com is not in my sandbox's
network allowlist. This is for you to run.

=== FIXED IN v3: RESULT EXTRACTION CORRUPTION (found analyzing the Aitareya run) ===
v2 extracted the "result" field and ran it through transliterate(x, IAST, SLP1),
assuming "result" was IAST. It is not -- inspection of a real response shows the API
returns SEVERAL representations in one payload:
    {"result": "agnirvE", "result_iast": "agnirvai", "result_devanagari": "अग्निर्वै",
     "rule": ..., "sutra_id": ..., "description": ...}
"result" is already SLP1-shaped, not IAST. Treating it as IAST and transliterating
anyway happened to pass through unchanged for most characters, but TWO SLP1 letters
are silently corrupted by this mistake: 'z' (ष) -> 'j0' (a 2-character insertion) and
'f' (ऋ) -> 'P0' (same). Verified by testing every SLP1 special character through the
old pipeline in isolation. Both are common enough (e.g. 'viSRuH'/viṣṇuḥ, extremely
frequent in Vedic prose) that this was likely corrupting a meaningful fraction of any
real-corpus run. FIX: extract "result_devanagari" and transliterate FROM Devanagari
(an unambiguous source script) instead of guessing from "result" or "result_iast".

=== FIXED IN v3: DUPLICATE RAW-LOG ENTRIES ON RESUME ===
The Aitareya run's raw log contained 3,569 duplicate (left, right) entries -- one
pair appeared 89 times -- consistent with the run being interrupted mid-sentence and
resumed, which reprocessed already-attempted word pairs from scratch (a sentence not
yet in the output file gets fully re-joined on resume, even if some of its internal
word-pairs were already successfully queried before the interruption). This wasted
API calls (exactly what we were trying to avoid by being conservative with the
server) and made the raw log unreliable to reparse after the fact. FIX: build a
pair-level cache from any existing raw log at startup and consult it before every
API call; only genuinely new (left, right) pairs are ever sent to the server, even
across interrupted/resumed runs.

=== FIXED IN v3: 422 (INPUT TOO LONG) HANDLED EXPLICITLY, NOT RETRIED ===
A 422 (Unprocessable Entity) from an overlong input is very likely a permanent
rejection for that specific input, not a transient failure -- retrying it 3 times
(as v2's generic retry loop would) burns calls and time for no benefit. v3 detects
422 specifically, does not retry it, and logs it as a distinct error category
("input_too_long") so it can be counted and reported separately from real failures.

=== FIXED IN v3: EXPLICIT SCOPE CONTROL ===
Added --word-count, an explicit opt-in filter (default: no filtering, process every
sentence in the input file). Use --word-count 2 to restrict to length-2 sentences --
the only population Table 2 in the paper actually needs. This is what makes running
all four corpora tractable: 816 length-2 sentences total, vs. the ~23,000-call,
all-lengths run already done for Aitareya alone.

=== UNCHANGED FROM v2 ===
- Auth: Bearer token via PANINI_ENGINE_API_KEY env var (still unverified against
  real docs -- confirm with --test-one).
- Retry-After: handles both delay-seconds and (by falling back cleanly) the
  RFC-permitted HTTP-date form.
- Non-JSON response bodies and non-dict raw responses are caught, not crashed on.
- Incremental, resumable output (results.json rewritten after every sentence).
"""

import argparse
import json
import os
import sys
import time
from pathlib import Path

import requests

from sandhi_joiner.transliterate import transliterate, Script

API_URL = "https://api.paniniengine.com/api/v1/sandhi/join"
API_KEY_ENV = "PANINI_ENGINE_API_KEY"
DEFAULT_DELAY_SECONDS = 1.0


def normalize_match(a: str, b: str) -> bool:
    """Space-stripped only -- avagraha kept meaningful (LSK022 'te'pi' vs LSK074
    'tepi' are a deliberate pair testing two distinct targets)."""
    return a.replace(" ", "") == b.replace(" ", "")


def load_entries(input_path: Path, word_count: int | None) -> list[dict]:
    """word_count: if given, only include sentences with exactly this many words
    (explicit opt-in filter -- see module docstring). None means no filtering."""
    entries = []
    with open(input_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            e = json.loads(line)
            if "pre_sandhi" in e:
                words, gold, eid = e["pre_sandhi"], e.get("post_sandhi"), e.get("id")
            else:
                words = e["original_sequence"]
                gold = e.get("X_string")
                eid = e.get("id", e.get("source_file", "") + str(len(entries)))
            if word_count is not None and len(words) != word_count:
                continue
            entries.append({"id": eid, "words": words, "gold": gold})
    return entries


def load_raw_cache(raw_log_path: Path) -> dict[tuple[str, str], dict]:
    """Build a (left, right) -> raw_response cache from any existing raw log, so a
    resumed run never re-queries a pair it already has an answer for. Last
    occurrence wins if the log already contains duplicates from a prior v2 run."""
    cache: dict[tuple[str, str], dict] = {}
    if not raw_log_path.exists():
        return cache
    with open(raw_log_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            entry = json.loads(line)
            key = (entry.get("left"), entry.get("right"))
            cache[key] = entry
    return cache


def call_panini_api(w1_slp1: str, w2_slp1: str, max_retries: int = 3,
                     retry_wait: float = 5.0) -> tuple[dict | None, str | None]:
    """Single raw API call. Returns (raw_json_or_None, error_str_or_None).
    error_str is "input_too_long" specifically for a 422 (not retried), or a
    generic description for other failures (retried up to max_retries).

    Takes SLP1 directly -- the API auto-detects and accepts SLP1/Devanagari
    natively (confirmed by direct testing); no IAST conversion needed or
    wanted, see panini_join_sentence()'s docstring for why IAST input is
    actively harmful here."""
    api_key = os.environ.get(API_KEY_ENV)
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"  # ASSUMPTION: confirm scheme

    payload = {"left": w1_slp1, "right": w2_slp1}

    for attempt in range(max_retries):
        try:
            resp = requests.post(API_URL, headers=headers, json=payload, timeout=15)

            if resp.status_code == 422:
                # Explicit, not retried: almost certainly a permanent rejection
                # (input too long) for this specific pair, not a transient issue.
                print(f"    [422] rejected (input too long?): {w1_slp1!r}+{w2_slp1!r}",
                      file=sys.stderr)
                return None, "input_too_long"

            if resp.status_code == 429:
                wait = _parse_retry_after(resp.headers.get("Retry-After"),
                                           fallback=retry_wait * (attempt + 1))
                print(f"    [429] rate limited, waiting {wait:.1f}s", file=sys.stderr)
                time.sleep(wait)
                continue

            resp.raise_for_status()
            try:
                return resp.json(), None
            except ValueError:
                print(f"    Non-JSON response body (attempt {attempt+1}/{max_retries})",
                      file=sys.stderr)
                time.sleep(retry_wait)
                continue
        except requests.RequestException as e:
            print(f"    Request error (attempt {attempt+1}/{max_retries}): {e}", file=sys.stderr)
            time.sleep(retry_wait)
    return None, "failed after retries"


def _parse_retry_after(header_value: str | None, fallback: float) -> float:
    """RFC 7231 permits Retry-After as delay-seconds OR an HTTP-date; float() on a
    date string raises ValueError. Falls back cleanly rather than crashing."""
    if not header_value:
        return fallback
    try:
        return float(header_value)
    except ValueError:
        return fallback


def extract_joined(raw: object) -> str | None:
    """FIXED: read result_devanagari (unambiguous) and transliterate from
    Devanagari, rather than guessing from 'result' (SLP1-shaped, not IAST as v2
    assumed) or 'result_iast'. See module docstring for the corruption this fixes.

    Also strips ZWNJ/ZWJ (U+200C/U+200D): the API's Devanagari output trails a
    zero-width non-joiner after a word-final virama-bearing consonant (e.g.
    "शत्रून्‌"), a legitimate font-rendering hint that isn't a phoneme --
    left in, it silently fails every downstream string comparison."""
    if not isinstance(raw, dict):
        return None
    devanagari = raw.get("result_devanagari")
    if not devanagari:
        return None
    devanagari = devanagari.replace("‌", "").replace("‍", "")
    return transliterate(devanagari, Script.DEVANAGARI, Script.SLP1)


def panini_join_sentence(words: list[str], delay: float, raw_log_fh,
                          raw_cache: dict[tuple[str, str], dict]) -> tuple[str, bool]:
    """Sequential pairwise join. Returns (final_joined_string, fully_succeeded).
    Consults raw_cache before every API call; only genuinely new pairs are queried
    and logged, so a resumed run never re-hits the server for work already done.

    FIXED: sends SLP1 directly instead of round-tripping through IAST first.
    The API accepts SLP1 and Devanagari directly (auto-detected, confirmed by
    direct testing) and produces correct output either way -- "madhu"+"ariH"
    (SLP1) -> "maDvariH"/"मध्वरिः", exactly right. Going through IAST first was
    both unnecessary (SLP1 is this project's own canonical encoding) and
    actively harmful: the API's IAST parser mis-splits the "dh"/"ch"/"bh"/etc.
    aspirate digraphs into two separate consonants (e.g. "madhu" -> "मद्हु"
    instead of "मधु"), corrupting every result containing an aspirated stop.
    That was traced to our own encoding choice, not an underlying defect in
    Panini Engine's grammar engine -- SLP1/Devanagari input never exhibits it."""
    if not words:
        return "", True
    res = words[0]
    ok = True
    for w in words[1:]:
        key = (res, w)

        if key in raw_cache:
            cached = raw_cache[key]
            raw, err = cached.get("raw"), cached.get("error")
        else:
            raw, err = call_panini_api(res, w)
            entry = {"left": res, "right": w, "raw": raw, "error": err}
            raw_log_fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
            raw_log_fh.flush()
            raw_cache[key] = entry  # so a later duplicate pair in THIS run also hits cache
            time.sleep(delay)

        if raw is None:
            res = res + w  # fallback, mirrors other wrappers' failure behavior
            ok = False
            continue
        joined = extract_joined(raw)
        if joined is None:
            print(f"    Unrecognized/missing response fields: {json.dumps(raw)[:300]}",
                  file=sys.stderr)
            res = res + w
            ok = False
            continue
        res = joined
    return res, ok


def run_battery(input_path: Path, out_path: Path, delay: float, word_count: int | None):
    entries = load_entries(input_path, word_count)
    raw_log_path = out_path.with_suffix(".raw.jsonl")
    raw_cache = load_raw_cache(raw_log_path)
    print(f"Loaded {len(raw_cache)} cached (left,right) responses from {raw_log_path.name}",
          file=sys.stderr)

    done_ids = set()
    existing_results = []
    if out_path.exists():
        with open(out_path, encoding="utf-8") as f:
            existing_results = json.load(f)
        done_ids = {r["id"] for r in existing_results}
        print(f"Resuming: {len(done_ids)} entries already done, skipping those.", file=sys.stderr)

    results = list(existing_results)
    remaining = [e for e in entries if e["id"] not in done_ids]
    print(f"{len(remaining)} of {len(entries)} entries remaining "
          f"(word_count filter: {word_count if word_count is not None else 'none'}).",
          file=sys.stderr)

    with open(raw_log_path, "a", encoding="utf-8") as raw_fh:
        for i, entry in enumerate(remaining):
            print(f"[{i+1}/{len(remaining)}] {entry['id']}: {entry['words']}", file=sys.stderr)
            joined, ok = panini_join_sentence(entry["words"], delay, raw_fh, raw_cache)
            gold = entry["gold"]
            result_row = {
                "id": entry["id"],
                "pre_sandhi": entry["words"],
                "gold": gold,
                "panini_engine_result": joined,
                "fully_succeeded": ok,
                "match": normalize_match(joined, gold) if (gold is not None and ok) else False,
            }
            results.append(result_row)
            with open(out_path, "w", encoding="utf-8") as f:
                json.dump(results, f, ensure_ascii=False, indent=2)

    scored = [r for r in results if r["gold"] is not None]
    failed = [r for r in scored if not r["fully_succeeded"]]
    if scored:
        ok_count = sum(1 for r in scored if r["match"])
        print(f"\nCoverage: {ok_count}/{len(scored)} ({100*ok_count/len(scored):.1f}%)")
        print(f"Sentences with at least one failed/rejected API call: {len(failed)}/{len(scored)}")
    print(f"Saved results to {out_path}")
    print(f"Raw responses cached to {raw_log_path} (deduplicated on load, safe to resume)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--delay", type=float, default=DEFAULT_DELAY_SECONDS)
    parser.add_argument("--test-one", action="store_true",
                         help="Run one test pair and print the RAW response, unparsed")
    parser.add_argument("--input", type=Path, help="LSK-style or real-corpus-style jsonl")
    parser.add_argument("--out", type=Path, default=Path("panini_engine_results.json"))
    parser.add_argument("--word-count", type=int, default=None,
                         help="Explicit opt-in filter: only process sentences with exactly "
                              "this many words. Use 2 to match Table 2's population "
                              "(recommended -- avoids the ~23000-call full-corpus scope "
                              "the Aitareya run used).")
    args = parser.parse_args()

    if args.test_one:
        raw, err = call_panini_api("rAma", "uvAca")
        print("RAW RESPONSE:", json.dumps(raw, ensure_ascii=False, indent=2) if raw else err)
    elif args.input:
        run_battery(args.input, args.out, args.delay, args.word_count)
    else:
        parser.error("--input required unless --test-one")
