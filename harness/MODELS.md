# Models and data rules

## The five models (chosen Nov 24, 2026)

| Results name | OpenRouter model ID | Price in / out (per M tokens, Nov 24) | Why it's included |
|---|---|---|---|
| `gemini-4-carbon` | `google/gemini-4-carbon` | $2 / $10 (50% off) | Google's most-used current model on OpenRouter |
| `gemini-4-argon` | `google/gemini-4-argon` | $2 / $10 (50% off) | Second current Google model: a same-company comparison |
| `muse-spark-open` | `meta/muse-spark-open` | $1.25 / $4.25 | A second company (Meta), mid-priced |
| `mimo-v2-6-pro` | `xiaomi/mimo-v2.6-pro` | $0.387 / $0.783 | Low-cost model from a third company |
| `inkling` | `thinkingmachines/inkling` | $1 / $4.05 | Open-weight model from a fourth company |

### How they were chosen

On OpenRouter's model list we kept only models that:

1. **Accept audio and image input and answer in text.** Then every model can run all five suites
   (voicemail needs audio; documents and authorization need images), and all models are compared on the same cases.
2. **Support zero data retention**, so the provider does not store our prompts.

From that list we picked models from **four companies** at a **range of prices**, and left out:

- **Routers** (Auto Router, Auto Code, Jev Router): they pass the request to an unnamed model, so we couldn't say what we tested.
- **"Latest" aliases** (Gemini Pro/Flash Latest): they can switch to a different model partway through the runs.
- **"(batch)" variants:** they need a delayed calling method the harness does not use.
- **Free endpoints** (including free Inkling): they log prompts and use them for training, which would leak the benchmark
  and our voice recordings.
- **Very new releases** (days old) that are more likely to change before we finish.
- **OpenAI GPT Audio / GPT Audio Mini:** they take audio but not images, so they would skip two suites.
- **Qwen3.8 Omni Flash:** it accepts audio and images but does not offer zero data retention.

GardenBench tested 16 models from 7 companies, calling each company directly. We use OpenRouter
for all five models; the harness records which host served each call.

## Data rules for everyone running the benchmark

Built into the harness (no action needed):

- Every OpenRouter request includes `provider.data_collection: deny` (set in `models.yaml`), so OpenRouter
  only sends it to hosts that don't store or train on prompts. If no such host is available, the call fails
  instead of going to one that logs.
- No tools and no web search are sent with any request.
- Only `prompt.txt` and the files in `inputs/` are sent; answers and references never leave the computer.

Each person who runs the benchmark must also:

1. **Use their own OpenRouter key, in `.env` only.** Never paste a key into a chat, a commit or a shared document.
2. **In their OpenRouter account's privacy settings, turn off anything that allows providers to train on or log
   prompts, and turn on zero-data-retention-only routing if it's offered.** This is set per account, so the repository
   cannot do it for you.
3. **Never use the free (`:free`) version of a model,** or paste benchmark files into a chatbot app.
4. **Not change `models.yaml` or the suites** after the benchmark is frozen (tag `v1.0`) without telling the group.

The voicemails are recordings of a team member's voice, used with her consent. This is one more reason the
no-logging rules above matter.
