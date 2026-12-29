"""Small local chat demo. Only serializable conversation data lives in Gradio state."""
import os
import sqlite3
from contextlib import closing
from pathlib import Path

from dotenv import load_dotenv
from travelmind.agent import Agent
from travelmind.avalai import AvalAI, DEFAULT_MODEL
from travelmind.providers.open_meteo import OpenMeteoProvider
from travelmind.storage import build


def respond(text, state, client, weather=OpenMeteoProvider):
    state = state or {}
    text = text.strip()
    if not text:
        return state
    with closing(sqlite3.connect(":memory:")) as db:
        build(db)
        agent = Agent(db, client, weather(db))
        agent.turns = state.get("turns", [])
        agent.destination_state = state.get("destination", {})
        agent.itinerary_state = state.get("itinerary", {})
        agent.origin_withheld = state.get("origin_withheld", False)
        answer = agent.reply(text)
        messages = state.get("messages", []) + [
            {"role": "user", "content": text}, {"role": "assistant", "content": answer}]
        return dict(messages=messages[-40:], turns=agent.turns, destination=agent.destination_state,
                    itinerary=agent.itinerary_state, origin_withheld=agent.origin_withheld)


def build_ui(client):
    os.environ.setdefault("GRADIO_ANALYTICS_ENABLED", "False")
    import gradio as gr

    def send(text, state):
        if not text.strip() or len(text) > 3000:
            raise gr.Error("Enter a message of 1–3000 characters.")
        try:
            updated = respond(text, state, client)
        except (ValueError, RuntimeError, sqlite3.Error):
            raise gr.Error("TravelMind could not complete that turn. Check the provider settings.") from None
        return "", updated["messages"], updated

    with gr.Blocks(title="TravelMind") as app:
        gr.Markdown("# TravelMind\nPlan a trip in Iran. Estimates are illustrative. No bookings.  "
                    "\nMessages and tool results go to AvalAI. Up to four paid requests per turn.")
        session = gr.State({})
        chat = gr.Chatbot(label="Travel advisor", height=440, render_markdown=False)
        text = gr.Textbox(label="Your message", placeholder="Plan two days in Shiraz for two travelers.")
        with gr.Row():
            submit = gr.Button("Send", variant="primary")
            clear = gr.Button("New trip")
        gr.on([submit.click, text.submit], send, inputs=[text, session],
              outputs=[text, chat, session], concurrency_id="travel", concurrency_limit=1)
        clear.click(lambda: ("", [], {}), outputs=[text, chat, session],
                    concurrency_id="travel", concurrency_limit=1)
    return app


if __name__ == "__main__":
    load_dotenv(Path(__file__).with_name(".env"), override=False, interpolate=False)
    key = os.getenv("AVALAI_API_KEY", "").strip()
    if not key:
        raise SystemExit("Set AVALAI_API_KEY in .env.")
    provider = AvalAI(key, os.getenv("AVALAI_MODEL") or DEFAULT_MODEL)
    build_ui(provider).launch(server_name="127.0.0.1", server_port=7860, share=False,
                              blocked_paths=[str(Path(__file__).resolve().parent)])
