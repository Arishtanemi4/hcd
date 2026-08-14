"""Turns a typed prompt into a validated ChartSpec and its resolved chart
data, enforcing every guard AI_SPEC.md describes: the 500-char cap, the
lazy not-configured check, the retry-once policy with close-match
suggestions, and a clean failure message when the model still can't answer."""
import difflib
import json
import re
from datetime import datetime, timezone

from pydantic import ValidationError

from backend.chart_spec import ChartSpec
from backend.config import DATA_DIR
from backend.services.ai.insights_cache import get_entry, write_entry
from backend.services.ai.prompt_builder import build_system_prompt

_INSIGHTS_SYSTEM_PROMPT = """You summarize a team's aggregated survey numbers for a manager.

Return ONLY one JSON object: {"bullets": [array of 3 to 5 short strings]}. No markdown, no prose outside the JSON.

Each bullet is one plain-English observation about what the numbers show -- a level, a
trend, or a gap between teams. Never diagnose an individual, never name or imply a
specific person, and never recommend a personnel action (no "let go", "put on a plan",
"discipline"). You are describing patterns in numbers, not evaluating people."""


class AiService:
    def __init__(self, schema, nim_client, charts_service, digest_builder=None):
        self.schema = schema
        self.nim = nim_client
        self.charts = charts_service  # customize() resolves through here after validation
        self.digest = digest_builder  # insights()/refresh_insights() build the digest through here

    def customize(self, scope, prompt, survey_id, page):
        if len(prompt) > 500:
            return {"ok": False, "error": "Prompt is too long (max 500 characters)"}
        if not self.nim.is_configured():
            return {"error": "AI is not configured", "configured": False}

        system = build_system_prompt(self.schema, survey_id)
        spec, raw, err = self._ask(system, prompt, survey_id)
        self._log_debug(prompt, raw, err)

        if err:
            # Retry exactly once, feeding back the error plus any close-match
            # suggestions -- a model that fails twice with the error in front
            # of it won't succeed on a third try, so we stop here.
            hint = self._close_match_hint(err, survey_id)
            spec, raw, err = self._ask(system, prompt, survey_id, retry_error=err, retry_hint=hint)
            self._log_debug(prompt, raw, err)
            if err:
                return {"ok": False, "error": "Could not build a chart from that request", "detail": err}

        # The scope mask is applied here, after validation -- the AI's
        # filters are a preference, never a security boundary.
        resolved = self.charts.resolve(scope, spec)
        return {"ok": True, "chart_spec": spec.model_dump(), "chart_id": None, "resolved": resolved}

    def _ask(self, system, prompt, survey_id, retry_error=None, retry_hint=None):
        # One call to the model, then every check needed to trust its
        # answer: valid JSON, not a declined-request escape hatch, fits
        # ChartSpec's arity rules, and every metric key actually exists.
        user = prompt
        if retry_error:
            user = (f"{prompt}\n\nYour previous answer was invalid: {retry_error}. "
                    f"{retry_hint}Return a corrected JSON object only.")
        try:
            raw = self.nim.chat(system, user)
        except Exception as e:
            # Covers a hung request past the 20s timeout, 401/429/5xx, or any
            # other transport failure -- the dashboard must not blow up.
            return None, None, f"the model request failed ({e})"

        parsed, parse_err = self._parse_json(raw)
        if parse_err:
            return None, raw, parse_err
        if "error" in parsed:
            return None, raw, f"model declined: {parsed['error']}"
        try:
            spec = ChartSpec.model_validate(parsed)
        except ValidationError as e:
            return None, raw, str(e)

        keys = {i["key"] for i in self.schema["surveys"][survey_id]["items"]}
        unknown = [m for m in spec.metrics if m not in keys]
        if unknown:
            return None, raw, f"unknown metric key(s): {unknown}"
        return spec, raw, None

    def _parse_json(self, raw):
        # response_format=json_object should prevent fences, but fall back to
        # extracting the first balanced {...} in case one slips through.
        try:
            return json.loads(raw), None
        except json.JSONDecodeError:
            pass
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if not match:
            return None, "Model response was not valid JSON"
        try:
            return json.loads(match.group()), None
        except json.JSONDecodeError:
            return None, "Model response was not valid JSON"

    def _close_match_hint(self, err, survey_id):
        # A suggestion corrects the model far more reliably than a raw
        # validation error -- pull anything shaped like a metric key out of
        # the error text and fuzzy-match it against the real catalog.
        keys = [i["key"] for i in self.schema["surveys"][survey_id]["items"]]
        bad_keys = re.findall(r"[a-z0-9_]+\.[a-z0-9_]+", err)
        matches = {k: difflib.get_close_matches(k, keys, n=3) for k in bad_keys}
        matches = {k: v for k, v in matches.items() if v}
        return f"Close matches: {matches}. " if matches else ""

    def insights(self, scope, survey_id, team_id, round_param):
        # Cache-only -- a page load must never block on a model call.
        entry = get_entry(self._cache_key(survey_id, team_id, round_param))
        if entry is None:
            if not self.nim.is_configured():
                return {"error": "AI is not configured", "configured": False}
            return {"bullets": [], "generated_at": None, "cached": False}
        return {**entry, "cached": True}

    def refresh_insights(self, scope, survey_id, team_id, round_param):
        if not self.nim.is_configured():
            return {"error": "AI is not configured", "configured": False}

        digest = self.digest.build(scope, survey_id, team_id, round_param)
        if digest is None:
            return {"error": "Not enough data to summarize yet"}

        try:
            raw = self.nim.chat(_INSIGHTS_SYSTEM_PROMPT, digest)
        except Exception as e:
            return {"error": f"the model request failed ({e})"}

        parsed, parse_err = self._parse_json(raw)
        bullets = parsed.get("bullets", []) if not parse_err else []
        self._log_debug(digest, raw, parse_err)

        write_entry(self._cache_key(survey_id, team_id, round_param), bullets)
        return {"bullets": bullets, "generated_at": datetime.now(timezone.utc).isoformat(), "cached": False}

    def _cache_key(self, survey_id, team_id, round_param):
        return f"{survey_id}:{team_id or ''}:{round_param or 'latest'}"

    def _log_debug(self, prompt, raw, error):
        # Every raw model response, with its prompt and any validation
        # error -- the only thing that explains a prompt that "doesn't work."
        entry = {"ts": datetime.now(timezone.utc).isoformat(), "prompt": prompt, "raw_response": raw, "error": error}
        with open(DATA_DIR / "ai_debug.log", "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
