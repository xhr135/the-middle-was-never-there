# Provider documentation check — input limits, context windows, free-tier restrictions

**Purpose.** Reviewers of Paper 1 asked whether the ~90.8K-token silent input
truncation observed on the TeleAI Xing4.1-Preview API (free-credit calls,
2026-12-07) is (a) documented anywhere, (b) possibly a free-tier/gift-pack
limit rather than a property of the endpoint, and (c) what the dots provider
documents about input limits for dots3-note-prev.

**Access date:** 2026-12-07 (EST, late evening) / 2026-12-08 (UTC).
**Method:** web search (English and Chinese) + direct reads of official pages
(Hugging Face model cards, vendor platform pages, Alibaba Bailian Model Studio
listing, Tianyi Cloud / ctyun.cn API reference). Short exact quotes are given
below; longer paraphrases are marked as such. Nothing here is invented — where
a page could not be reached, that is recorded.

---

## 1. TeleAI (天翼AI) — Xing4.1-Preview

Endpoint used in Paper 1: `POST https://api-maas.teleai.com.cn/v1/responses`,
model `Xing4.1-Preview`, gift-pack (free) credit. No `truncation` parameter was
passed in any Paper 1 call.

### 1.1 Advertised context window — VERIFIED from the vendor's own model card

Official Hugging Face model card, vendor-published (XingChen-AGI /
`Xing4.1-Preview`, read in full 2026-12-08):

> "285B total parameters / 17B activated parameters per token, built for
> agentic coding and long-horizon complex agent tasks, with native 1M context."

> "MLA + DSA attention with native 1M context: Combines compressed Key-Value
> representations with long-context sparse attention, natively supporting a **1M**
> context length."

> "- **Context window:** Supports a native 1M-token context window;"

The model card's Quick Start points at the TeleAI Open Platform
(`https://api-maas.teleai.com.cn/v1`, OpenAI-compatible) and states the model
"supports a native context length of up to 1M tokens, subject to available GPU
memory and deployment configuration" (self-hosting context).

**Figure verified: native context window 1M tokens (1,048,576).**

### 1.2 Per-request input cap — CORROBORATED, not directly read from TeleAI's own docs

The TeleAI Open Platform's own API documentation (published 2026-11-19, per
secondary reporting) lives behind the platform console login; the public
homepage (`https://www.teleai.com.cn/`) is marketing copy only and contains no
API limits. I could **not** directly read the TeleAI console docs.

Two independent sources state the documented per-request cap, and they agree
exactly:

- Multiple secondary summaries of the TeleAI platform docs, all reporting the
  same figures, e.g. ModelBrief: "The TeleAI API caps a single request at
  896K input / 128K output — 1,024K in total, fitting exactly inside the 1M
  window." And: "TeleAI documents a hard combined budget of `input + output
  <= 1M` tokens. The service recommends keeping input at or below 896K tokens
  and output, including reasoning, at or below 128K tokens."
- Alibaba Cloud Bailian Model Studio listing for `Xing/Xing4.1-Preview`
  (inference service provided by Xingchen itself), read directly
  (`https://docs.bailian.console.aliyun.com/en/model-studio/xing-4-1-preview-by-xing`):

  > "It natively supports a 1M ultra-long context window"

  > "## Context Limits
  > | Max Input Length | 917504 | Max Output Length | 131072 |
  > | Context Window | 1048576 | Max Input Length (Thinking Mode) | 917504 |"

  917,504 = 896 × 1024; 131,072 = 128 × 1024; 1,048,576 = 1024 × 1024.
  The same page lists pricing (Input ¥1.5 / Output ¥6 per 1M tokens) and rate
  limits (300 RPM, 1,000,000 TPM).

**Figures corroborated: max input 896K tokens (917,504) per request, max output
128K tokens (131,072), combined budget 1M tokens.** Caveat for the paper: the
primary TeleAI console docs were not directly readable (login-gated); cite the
Bailian listing and the model card, and describe the 896K figure as
"documented by the provider" with that sourcing note, or verify it from the
console before submission.

### 1.3 The `truncation` parameter — documented behaviour CONTRADICTS what was observed

The vendor's own API reference for the Responses API (Tianyi Cloud /
ctyun.cn, 星辰TokenHub API reference, read via search snippet,
`https://www.ctyun.cn/document/11061839/11101268`) documents a `truncation`
parameter:

> "| truncation | string | 否 | 上下文截断策略。auto：输入超出上下文窗口时从最早条目开始丢弃；disabled（默认）：超出时直接返回 400 错误 |"

Translation: "Context truncation strategy. auto: when input exceeds the
context window, discard from the earliest entries; disabled (default): return
a 400 error directly when exceeded."

A docs mirror (apihelp.chinarouter.net, Responses API reference) lists the
same parameter, more tersely:

> "| `truncation` | string | No | Truncation strategy when the context exceeds the limit. |"

**What this means:** the vendor's documented contract is that over-window
input either (a) errors with HTTP 400 (the default, `disabled`), or (b) with
`truncation=auto`, discards from the *earliest* entries (head truncation).
Paper 1 observed neither: inputs far above ~90.8K tokens (but far below the
documented 896K input cap) were silently truncated head+tail — middle dropped,
no error, no `truncation` parameter passed, and `usage.input_tokens` reported
only the ~90.8K tokens processed.

**Caveat (important for the paper):** the ctyun.cn TokenHub reference documents
the sibling endpoint host (`https://ai.ctaigw.cn/v1/responses`), not the
`api-maas.teleai.com.cn` host used in Paper 1. The two are the same vendor's
Responses API family, but the paper must not claim the quoted `truncation`
semantics apply verbatim to the api-maas host. The correct, defensible
statement is: "the vendor's published Responses API reference states the
default over-window behaviour is a 400 error; the endpoint we used instead
silently truncated at ~90.8K tokens."

### 1.4 The free gift pack — terms document rate limits only, NO input-length restriction

Paper 1's Xing calls were paid for with the 1-billion-token gift pack
(10亿 Tokens 资源包券, Xing4.1-Preview only). The pack's terms, as displayed
in the official TeleAI console and quoted verbatim in a 2026-12-02
walkthrough of the live console pages (secondary reporting of primary console
text — the console itself requires login, so this is the closest available
record):

> "| 1000 百万 Tokens（即 10 亿） | ¥999 | 30 天 | 100RPM，2000000TPM |"

i.e. 1,000M tokens, ¥999 list price (¥0.00 after the coupon), 30-day validity,
rate limits **100 RPM / 2,000,000 TPM**.

> "每个账号仅可领取一次，重复领取不再发放。仅主账号可领取，子账号不能领取。"
> ("Each account may claim once only; repeat claims will not be issued. Only
> the main account may claim; sub-accounts cannot.")

> "本券为 Xing4.1-Preview 10亿Tokens资源包核销券，领取后发放至平台账号，需在 10 日内完成核销，逾期失效。"
> ("This coupon is a redemption coupon for the Xing4.1-Preview 1-billion-token
> resource pack; after claiming it is issued to the platform account and must
> be redeemed within 10 days, after which it expires.")

> "活动时间：2026.11.27 00:00 — 2026.12.15 23:59。"
> ("Campaign period: 2026-11-27 00:00 — 2026-12-15 23:59.")

Corroborated by the official TeleAI WeChat public-account announcement of
2026-11-28 (as quoted in a second independent summary): "即日起至 12 月 15 日，
登录天翼AI开放平台，即可领取10亿Token，尝鲜体验星辰大模型最新成员
Xing4.1-Preview。" ("From now until Dec 15, log in to the Tianyi AI Open
Platform to claim 1 billion tokens and try the Xing family's newest member,
Xing4.1-Preview.")

**No input-length restriction appears anywhere in the gift-pack terms.** The
pack's documented limits are: token quantity (1B), validity (30 days),
one-per-account, redeem-within-10-days, campaign window, and rate limits
(100 RPM / 2M TPM). Note the rate limits differ from the pay-as-you-go
Bailian listing (300 RPM / 1M TPM) — different channel/product, same model.

### 1.5 The ~90.8K silent truncation — NOT documented anywhere found

After searching in English and Chinese across the vendor model card, the
TeleAI platform pages, the TokenHub API reference, the Bailian listing, and
general web search, **no document states a ~90.8K (or ~100K) input limit, a
middle-out truncation policy, or any silent truncation behaviour** for
Xing4.1-Preview on any channel. The only documented input caps are the
896K/request figures in §1.2, and the only documented over-window behaviour
is HTTP 400 (default) or discard-from-earliest (`truncation=auto`) in §1.3.

Pages searched for this (see §4 for the full list): HF model card (full read),
teleai.com.cn homepage, ctyun.cn TokenHub Responses API reference, Bailian
model page (full read), plus web searches for the TeleAI API docs, the gift
pack terms, and any mention of input limits/truncation for Xing4.1-Preview.

---

## 2. dots (Xiaohongshu dots studio) — dots3-note-prev

Hosted API used in Paper 1: `https://note3-prev-api.askdiandian.com`
(OpenAI-compatible Chat Completions, `api-key` header, model
`dots3-note-prev`), free trial access at the time of the calls.

### 2.1 Advertised context window — VERIFIED from the vendor's own model card

Official Hugging Face README, vendor-published (dots-studio /
`dots3-note-prev`, read in full 2026-12-08):

> "dots3-note preview is the first open-weight model in the dots3 family. It is
> a Mixture-of-Experts model with 280B total parameters, 16B activated
> parameters, and support for a context length of up to 512K tokens."

> "| Context Length | 512K |"

Deployment examples in the same README use `--context-length 524288`
(SGLang) and `--max-model-len 262144` (vLLM example); the 512K figure is the
model's configured context (524,288 tokens).

**Figure verified: context length 512K tokens (524,288).**

### 2.2 Hosted API documentation — NOT publicly accessible; no input-limit statement found

- The official API platform is `https://dots.ai/platform/`. Its landing page
  is a phone-number login wall; it advertises a "查看 API 开发文档" ("View API
  development documentation") link that is only reachable after login. The
  dots.ai homepage itself is also a login wall ("加载中… 可用小红书或点点扫码",
  phone login). **The dots platform API docs could not be read.**
- The README's "Try dots3-note Preview for free" link points to the OpenRouter
  free endpoint (`dots-studio/dots-3-note-preview:free`), a **different
  channel** from the askdiandian-hosted API used in Paper 1. The OpenRouter
  free variant is documented (secondary sources) as AtlasCloud-hosted, FP8,
  text+image input only, "expires 2026-12-31", "free-tier rate limits apply".
  None of that necessarily describes the askdiandian endpoint.
- Web searches for the askdiandian API documentation, rate limits, and free
  trial terms returned no usable results — the name "dots" collides with many
  unrelated products (DigitalOcean "DoTs", Dots Tech HR software, dotsy,
  usedots payments), and no official dots-platform docs page surfaced.

**No public document was found stating a per-request input limit, a
truncation policy, or free-trial restrictions for the askdiandian-hosted
dots API.** What Paper 1 observed is consistent with honest behaviour:
prompts up to 384,564 tokens completed normally, and ~475K-token prompts
were rejected with an explicit HTTP 400 (`Invalid provider request` /
`provider.client_bad_request`) — an explicit error, not silent truncation.

### 2.3 Free-trial status

Secondary reporting (AlphaSignal, 2026) states: "The Dots API offered free
access at the time of release", with published (future) pricing of $0.14 /
$0.28 per 1M input/output tokens. The Paper 1 calls were made on free trial
access. No official free-trial terms page for the askdiandian endpoint was
found; the free-trial characterisation rests on the observed $0 billing and
the secondary report, and should be worded cautiously in the paper.

---

## 3. Verification table — advertised figures

| Figure | Claimed in paper | Status | Source |
|---|---|---|---|
| Xing4.1-Preview native context 1M tokens (1,048,576) | 1024K context | **Verified** | Vendor HF model card (XingChen-AGI), read in full |
| Xing4.1-Preview max input 896K tokens (917,504) per request | 896K max input | **Corroborated** | Bailian Model Studio listing (inference by Xingchen), read directly; multiple secondary summaries of TeleAI platform docs agree. TeleAI console docs themselves not directly readable (login-gated) |
| Xing4.1-Preview max output 128K tokens (131,072) | 128K max output | **Corroborated** | Same as above |
| Xing4.1-Preview silent truncation at ~90.8K tokens | observed, not advertised | **Not documented anywhere found** | Searches listed in §4; only documented over-window behaviour is HTTP 400 (default) or discard-from-earliest (`truncation=auto`), per vendor TokenHub API reference |
| Xing gift pack: 1B tokens, 30-day validity, 100 RPM / 2M TPM | 1000M-token gift pack, 30 days | **Verified as documented** | Official console terms, quoted verbatim in 2026-12-02 walkthrough; announcement corroborated by second summary |
| Gift pack imposes an input-length limit | — (reviewer hypothesis) | **Not supported**: no input-length restriction in the pack terms; only quantity, validity, one-per-account, redeem window, and rate limits | Same as above |
| dots3-note-prev context 512K tokens (524,288) | 512K | **Verified** | Vendor HF README (dots-studio), read in full |
| dots hosted API input limit / truncation policy | observed explicit HTTP 400 above ~475K | **Not found in public docs** | dots.ai/platform docs behind login; no public statement located |
| dots hosted API free-trial terms | free trial at time of calls | **Not verifiable from official docs** | Secondary report only ("free access at the time of release"); observed $0 billing |

---

## 4. Pages searched / attempted (diligence record)

**Read in full:**
- `https://huggingface.co/XingChen-AGI/Xing4.1-Preview` (vendor model card)
- `https://huggingface.co/dots-studio/dots3-note-prev/blob/main/README.md` (vendor README)
- `https://docs.bailian.console.aliyun.com/en/model-studio/xing-4-1-preview-by-xing` (Alibaba Bailian listing)
- `https://www.teleai.com.cn/` (TeleAI homepage — marketing only, no API limits)

**Read via search snippet (full page not directly opened):**
- `https://www.ctyun.cn/document/11061839/11101268` (Tianyi Cloud TokenHub Responses API reference — `truncation` parameter quote)
- `https://www.python4office.cn/ads/dianxin/261202-电信送10亿Token-页面写999元，我实付0元/` (Dec 2, 2026 console walkthrough quoting gift-pack terms verbatim)
- `https://www.tgjai.cn/article/free-ai-quota-20261130.html` (second summary corroborating the gift-pack announcement)

**Attempted but not reachable / login-gated:**
- TeleAI Open Platform console docs (api-maas.teleai.com.cn documentation; login required — not directly readable)
- `https://dots.ai/platform/` (phone-login wall; "查看 API 开发文档" link behind login)
- `https://dots.ai/` (login wall; fetch also returned an upstream error on one attempt — recorded as unreachable here, not as evidence of absence)

**Search queries run (EN + ZH):** TeleAI Xing4.1-Preview context window / max input tokens; 天翼AI 星辰大模型 Xing4.1-Preview 上下文长度 最大输入 token; 天翼AI开放平台 模型列表 Xing4.1-Preview 文档 API; 天翼AI 免费体验包 赠送 token Xing4.1 1000M 有效期 30天; 天翼AI 星辰MaaS 模型服务平台 接口文档 模型调用 最大输入长度; 天翼AI开放平台 开发者文档 API参考; "api-maas.teleai.com.cn" documentation Responses API truncation; dots3-note-prev dots.ai API documentation context window 512K; dots.ai API documentation free trial rate limits input token limit; dots.ai 官方文档 API dots3-note-prev 免费试用 askdiandian; 点点 dots 开放平台 API 文档 限流 免费额度 note3-prev-api; "dots.ai" OR "askdiandian" API developer documentation platform docs.

---

## 5. What this means for the paper

1. **"Undisclosed" still holds — with one refinement.** No public document
   states a ~90.8K input limit or a middle-out truncation policy for
   Xing4.1-Preview. The documented caps are 896K input / 1M combined, i.e.
   roughly 10× the observed truncation point. The paper should keep the
   "undisclosed / silent" framing, phrased precisely: "no public documentation
   we could access states this limit; the vendor's published API reference
   states the default over-window behaviour is an HTTP 400 error."
2. **The free-tier confound is NOT supported by the documentation.** The gift
   pack's documented restrictions are quantity (1B tokens), 30-day validity,
   one-per-account, a 10-day redemption window, and rate limits (100 RPM /
   2M TPM). Nothing in the pack terms restricts input length. The paper should
   say this explicitly — it pre-empts the most obvious reviewer objection —
   while conceding the residual limitation honestly: the calls were made on
   gift-pack credit, and a paid-tier replication would be needed to rule out a
   tier-dependent serving path with complete certainty. That replication is
   cheap (a few probe calls) and is the right follow-up if the reviewers press
   the point.
3. **The documented default actually strengthens the paper.** The vendor's own
   Responses API reference says over-window input returns HTTP 400 by default.
   Paper 1's calls were far *below* the documented 896K input cap, passed no
   `truncation` parameter, and were still silently truncated at ~90.8K. The
   observed behaviour contradicts the vendor's own documented contract on two
   counts (no error; wrong truncation shape). One caveat to state in the
   paper: the quoted `truncation` semantics come from the vendor's sibling
   TokenHub reference (ctyun.cn, host ai.ctaigw.cn), not the api-maas host
   used — the TeleAI console docs for the exact endpoint are login-gated and
   were not directly readable.
4. **dots stands as the clean comparison.** Its 512K context is verified from
   the vendor README; its hosted API docs are not publicly readable, but its
   observed behaviour (full processing up to ~384K tokens, explicit HTTP 400
   above ~475K) is the honest failure mode the paper contrasts with Xing's
   silent one. The paper should note the dots docs gap as a limitation rather
   than over-claiming about the dots endpoint's documented behaviour.
5. **Figures to use in the paper:** Xing — 1M native context (verified),
   896K max input / 128K max output per request (corroborated; cite Bailian
   listing + model card, note console docs login-gated); dots — 512K context
   (verified). The ~90.8K truncation figure remains an *observed* value, not
   a documented one, and should be labelled as such throughout.
