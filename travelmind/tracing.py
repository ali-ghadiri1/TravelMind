"""Opt-in local evaluation records. Store only synthetic test conversations."""
import json
from copy import deepcopy
import os
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter
from uuid import uuid4


class Session:
    def __init__(self, agent, directory=None):
        self.agent = agent
        self.turn = 0
        self.path = None
        if directory is not None:
            directory = Path(directory)
            directory.mkdir(mode=0o700, parents=True, exist_ok=True)
            self.path = directory / f"{uuid4().hex}.jsonl"
            self.path.touch(mode=0o600, exist_ok=False)
            print(f"Local transcript (includes input and output): {self.path}")

    def snapshot(self):
        return deepcopy({"origin_withheld": self.agent.origin_withheld,
                         "destination": self.agent.destination_state,
                         "itinerary": self.agent.itinerary_state})

    def reply(self, text):
        if self.path is None:
            return self.agent.reply(text)
        self.turn += 1
        record = dict(session=self.path.stem, turn=self.turn, schema_version=2, version="0.15.0",
                      state_before=self.snapshot(),
                      timestamp=datetime.now(timezone.utc).isoformat(),
                      model=self.agent.client.model, user=text, answer=None, error=None)
        start = perf_counter()
        try:
            record["answer"] = self.agent.reply(text)
            return record["answer"]
        except Exception as exc:
            record["error"] = type(exc).__name__
            raise
        finally:
            record.update(duration_ms=round((perf_counter()-start)*1000),
                          state_after=self.snapshot(), model_attempts=self.agent.attempts, tools=self.agent.events,
                          destination_state=self.agent.destination_state)
            line = json.dumps(record, ensure_ascii=False)
            key = os.getenv("AVALAI_API_KEY", "").strip()
            if key:
                line = line.replace(json.dumps(key, ensure_ascii=False)[1:-1], "[REDACTED]")
            try:
                with self.path.open("a", encoding="utf-8") as stream:
                    stream.write(line + "\n")
            except OSError:
                print("Warning: trace could not be saved.")
