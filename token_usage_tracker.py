from collections import defaultdict
from dataclasses import dataclass
from typing import Any, Dict

from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.outputs import LLMResult

@dataclass
class StageUsage:
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cache_creation_tokens: int = 0
    total_tokens: int = 0
    calls: int = 0

    def to_dict(self) -> dict:
        return {
            "calls": self.calls,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "cache_read_tokens": self.cache_read_tokens,
            "cache_creation_tokens": self.cache_creation_tokens,
            "total_tokens": self.total_tokens,
        }

    def copy(self) -> "StageUsage":
        return StageUsage(
            input_tokens=self.input_tokens,
            output_tokens=self.output_tokens,
            cache_read_tokens=self.cache_read_tokens,
            cache_creation_tokens=self.cache_creation_tokens,
            total_tokens=self.total_tokens,
            calls=self.calls,
        )

def _diff(after: StageUsage, before: StageUsage) -> dict:
    return {
        "calls": after.calls - before.calls,
        "input_tokens": after.input_tokens - before.input_tokens,
        "output_tokens": after.output_tokens - before.output_tokens,
        "cache_read_tokens": after.cache_read_tokens - before.cache_read_tokens,
        "cache_creation_tokens": after.cache_creation_tokens - before.cache_creation_tokens,
        "total_tokens": after.total_tokens - before.total_tokens,
    }

def _add_averages(usage_dict: dict, num_qpairs: int) -> dict:
    out = dict(usage_dict)
    out["num_qpairs"] = num_qpairs
    if num_qpairs > 0:
        for key in ("input_tokens", "output_tokens", "cache_read_tokens",
                     "cache_creation_tokens", "total_tokens", "calls"):
            out[f"avg_{key}"] = round(usage_dict[key] / num_qpairs, 2)
    return out

class StageTokenTracker(BaseCallbackHandler):
    def __init__(self) -> None:
        self._current_stage: str = "unknown"
        self._current_qpair_id: Any = None
        self.by_stage: Dict[str, StageUsage] = defaultdict(StageUsage)
        self.by_stage_qpair: Dict[tuple, StageUsage] = defaultdict(StageUsage)
        self._grand: StageUsage = StageUsage()

    def set_stage(self, stage: str) -> None:
        self._current_stage = stage

    def set_qpair_id(self, qpair_id: Any) -> None:
        self._current_qpair_id = qpair_id

    def snapshot(self) -> StageUsage:
        return self._grand.copy()

    def delta_since(self, snap: StageUsage) -> dict:
        return _diff(self._grand, snap)

    def on_llm_end(self, response: LLMResult, **kwargs: Any) -> None:
        toks = self._extract(response)
        input_tok, output_tok, cache_read, cache_create, total = toks

        su = self.by_stage[self._current_stage]
        su.input_tokens += input_tok
        su.output_tokens += output_tok
        su.cache_read_tokens += cache_read
        su.cache_creation_tokens += cache_create
        su.total_tokens += total
        su.calls += 1

        key = (self._current_stage, self._current_qpair_id)
        sq = self.by_stage_qpair[key]
        sq.input_tokens += input_tok
        sq.output_tokens += output_tok
        sq.cache_read_tokens += cache_read
        sq.cache_creation_tokens += cache_create
        sq.total_tokens += total
        sq.calls += 1

        self._grand.input_tokens += input_tok
        self._grand.output_tokens += output_tok
        self._grand.cache_read_tokens += cache_read
        self._grand.cache_creation_tokens += cache_create
        self._grand.total_tokens += total
        self._grand.calls += 1

    @staticmethod
    def _extract(response: LLMResult) -> tuple[int, int, int, int, int]:
        llm_output = response.llm_output or {}

        usage: dict = (
            llm_output.get("token_usage")
            or llm_output.get("usage")
            or llm_output.get("usage_metadata")
            or {}
        )

        input_tok = int(
            usage.get("prompt_tokens", 0)
            or usage.get("input_tokens", 0)
        )
        output_tok = int(
            usage.get("completion_tokens", 0)
            or usage.get("output_tokens", 0)
        )
        prompt_details = usage.get("prompt_tokens_details") or {}
        cache_read = int(
            prompt_details.get("cached_tokens", 0)
            or usage.get("cache_read_input_tokens", 0)
        )
        cache_create = int(
            usage.get("cache_creation_input_tokens", 0)
        )

        total = int(usage.get("total_tokens", 0)) or (input_tok + output_tok)
        return input_tok, output_tok, cache_read, cache_create, total

    def get_qpair_usage(self, stage: str, qpair_id: Any) -> dict:
        key = (stage, qpair_id)
        if key in self.by_stage_qpair:
            return self.by_stage_qpair[key].to_dict()
        return StageUsage().to_dict()

    def _unique_qpairs_for_stage(self, stage: str) -> int:
        return sum(1 for (s, _) in self.by_stage_qpair if s == stage)

    def _total_unique_qpairs(self) -> int:
        return len({qid for (_, qid) in self.by_stage_qpair})

    def stage_summary(self) -> Dict[str, dict]:
        return {
            stage: _add_averages(u.to_dict(), self._unique_qpairs_for_stage(stage))
            for stage, u in self.by_stage.items()
        }

    def total_summary(self) -> dict:
        return _add_averages(self._grand.to_dict(), self._total_unique_qpairs())
