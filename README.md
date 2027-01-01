# tutor.ai

A personalised tutor for technical topics, built step by step to learn AI concepts along the way.

## Step 1: topic in, learning plan out

Pass a topic and get a learning plan back as JSON.

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # then put your GOOGLE_API_KEY in .env
python -m tutor "Microservice"
```

The JSON goes to standard output and errors go to standard error, so you can save a plan with
`python -m tutor "Microservice" > plan.json`.

### How it works

| File | What it does | Concept |
|---|---|---|
| `tutor/prompts.py` | The customised prompt, with a `{topic}` placeholder | Prompt templates |
| `tutor/schema.py` | The fields of the JSON response | Structured output |
| `tutor/planner.py` | Connects prompt, model and schema with the `\|` operator | Chains |
| `tutor/__main__.py` | Reads the topic and prints the JSON | |

To change how the tutor teaches, edit `SYSTEM_PROMPT`. To change the JSON, edit the classes in
`schema.py`.

### If you get no plan

While it works, the command logs each request and retry. If it fails, it prints the error and what
to try. It stops waiting for an attempt after 120 seconds; set `TUTOR_TIMEOUT` in `.env` to change
that.

```bash
python -m tutor "Microservice" --debug                                  # every log and the full error
python -m tutor "Microservice" --model google_genai:gemini-3.8-flash    # try another free model
```

### Choosing the AI model

The code does not depend on one AI provider. `TUTOR_MODEL` in `.env` picks the model, written as
`provider:model`, and each provider reads its own API key.

| Provider | `TUTOR_MODEL` | Key | Cost |
|---|---|---|---|
| Google Gemini (default) | `google_genai:gemini-4-hydrogen` | `GOOGLE_API_KEY` from [AI Studio](https://aistudio.google.com/apikey) | Free tier, with rate limits |
| Claude | `anthropic:claude-opus-5-6` | `ANTHROPIC_API_KEY` from the [Claude Console](https://platform.claude.com/settings/keys) | Paid |

Both work without code changes. Any other provider that LangChain supports also works if its model
supports JSON schema output: install its package (for example `langchain-openai`) and set its key.

On Gemini's free tier, Google may use what you send to improve its products, so don't send private
information.

### Tests

The tests use a local stand-in for the API, so they need no key and cost nothing.

```bash
pip install -r requirements-dev.txt
python -m pytest
```
